# Kestrel Code Labs: follow-up agent (Task 3, afternoon batch)

The agent reads lead chats and decides, for one run date and time, what to do with each lead:
`SEND` (and write the message), `WAIT`, `STOP` or `HUMAN` (for Karan). It follows
`data/batch-afternoon/followup_rules.md`. It sends nothing for real: messages go to an outbox file.

Python 3.10+ with the **standard library only**. There is no LLM, no API key and no internet
access. Messages come from templates.

## Run it

From this folder, in order:

```powershell
python followup.py --run 1
```
```powershell
python followup.py --run 2
```
```powershell
python followup.py --run 3
```

Each run reads its date, time and input files from `data/batch-afternoon/run_dates.json`
(run 1 reads only `chats.json`; runs 2 and 3 also read `new_messages.json`).

| Option | Default | Use |
|---|---|---|
| `--run N` | (required) | Which run in `run_dates.json` |
| `--at 2026-02-12T11:00:00+05:30` | the run's time | Run at any other date and time (rule 2 of the handout) |
| `--data-dir` | `data/batch-afternoon` | Input folder |
| `--out-dir` | `out` | Output folder |
| `--state` | `state/sent.json` | Sent-state record |
| `--history-log` | `logs/followup.log` | Append-only log with clock times |

**Start from zero.** The committed `state/sent.json` already holds runs 1–3, so running them
again is a re-run: nothing new is sent and the files come out byte-identical. To redo
everything from scratch, delete the state and outputs first, then run 1, 2, 3 again:

```powershell
Remove-Item -Recurse -Force state, out
```

**Exit codes:** `0` ok. `1` an input file is missing or can't be parsed. `2` the run is out of
order (e.g. run 2 before run 1), the run number is unknown, or `--at` is invalid. `3` a re-run
would change a run that later runs already depend on (the inputs changed), so nothing is overwritten.

## Tests

```powershell
python -m pytest -v
```

(or `python -m unittest -v`). The 68 tests use only the local data and temp folders.

| File | What it checks |
|---|---|
| `tests/test_dates.py` | Working days, hours, next sendable date, come-back date (Part D1 cases) |
| `tests/test_loader.py` | Loading and validation, with bad data on one lead only (bad date, missing `messages`, …) |
| `tests/test_decide.py` | **Every lead in runs 1, 2 and 3** against the expected table, plus edge cases |
| `tests/test_messages.py` | Every message: language, signature, length, content per step, no promises |
| `tests/test_runner.py` | Re-run safety (Part D4), run order, conflicts, a broken file |

## Output

`out/run-<n>/`:
- `decisions.csv`: `lead_id, action, followup_no, next_due, reason, message`, one row per lead, sorted by `lead_id`.
- `outbox.jsonl`: one line per message sent in that run: `run, lead_id, followup_no, ts, language, text`.
- `run.log`: every decision and every data problem. It is **rewritten** each run and has no clock times, so a re-run gives the same file.

`state/sent.json` holds every message sent, keyed by run. `logs/followup.log` (git-ignored)
is the append-only history, with clock times and "first run" / "re-run" lines.

| Run | When | SEND | WAIT | STOP | HUMAN |
|---|---|---|---|---|---|
| 1 | Thu 12 Feb 2026 11:00 | 6 | 4 | 5 | 2 |
| 2 | Mon 16 Feb 2026 11:00 | 6 | 3 | 6 | 3 |
| 3 | Mon 2 Mar 2026 10:30 | 8 | 0 | 7 | 3 |

Every decision is traced by hand in [DECISION-CHECK.md](DECISION-CHECK.md).

## How it works

```
followup.py → agent/runner.py
  loader.py    read the run's files, check every lead, flag bad data per lead
  state.py     add our sends from earlier runs into each chat (dated at their run's time)
  decide.py    rules 8 → 13 in priority order, then the schedule (4–7) and working hours (2)
  messages.py  English / Hinglish templates + a guard against promises
  state.py     record this run's sends; outputs are rebuilt from the record
```

`agent/dates.py` is the date engine. `agent/classify.py` reads what a message means
(stop, paid, next month, unclear, language, price).

## Choices I made (where the rules leave room)

1. **L-507, "not now, leave it for now" → HUMAN** (rule 11). It isn't clearly a stop, and it isn't "next month" (no month is given), so Karan decides.
2. **Working hours are 10:00 ≤ t < 19:00.** 19:00 itself is not sendable.
3. **Only a confirmed payment is "paid".** The lead's text is checked sentence by sentence. A question ("When does the remaining balance need to be paid?"), a future payment ("will be paid") or a negation ("not paid yet") does not count. "I have paid the advance", "Advance paid ₹3,000" and our "Payment received" do. L-502 ("how do I pay the advance?") goes to HUMAN in runs 2 and 3 (rule 12). This was tightened after a user correction (see AGENT-NOTES.md).
4. **Stops and payments are checked across the whole chat**, not just the last message. A stop is forever, even if we wrote after it (L-515) or the lead's stop came after our follow-up (L-503).
5. **"Unclear" and "next month" read the lead's last message.** A newer, clear message from the lead replaces an older one.
6. **No new lead messages between run 2 and run 3.** `new_messages.json` stops at 16 Feb 11:00, so run 3 knows only our own run 2 sends.
7. **The late rule applies at every step:** next due = max(rule-5 date, 1 working day after the actual send). When several dates have passed, only the next number goes out (one per run, never skipping).
8. **The start message** is our latest non-follow-up message after the lead's last message. A reply from the lead sets the count back to 0, so L-512 starts again from our 16 Feb reply.
9. **Come-back (rule 13):** due on the first working day of the next month (Mon 2 Mar, since 1 Mar is a Sunday). If no run falls on that day, it goes at the first run after. It is saved with tag `comeback` and becomes the new start message, so FU1 is due 1 working day later.
10. **Paid → STOP**, even if the lead's last message is unanswered (rule 10 is above rule 12). It doesn't happen in this data.
11. **Language** comes from the lead's own words (a Hinglish word list, at least 2 hits). If the lead's words show only 1 hit, our replies decide. Nikita (L-516) → Hinglish.
12. **"Our last message" for the FU1 price** is the start message. Ritu (L-509) had no price, so she gets a plain check-in.
13. **Messages** are short (≤ 300 characters, actually 111–197), start "Hi {first name},", end "- Karan, Kestrel Code Labs", and never repeat a text we already sent to that lead (a second wording is used). A guard blocks profit, guarantee, accuracy, "N days", deliver and similar words. A blocked message makes that lead HUMAN.
14. **Bad data:** a lead with a broken message (L-510, `2026-02-32`) or no `messages` key goes to HUMAN with the problem in `run.log`. The rest of the file is still processed. A file that can't be parsed at all stops the run with a clear error and exit code 1.
15. **Messages dated after the run time are ignored** and logged.
16. **Re-runs:** run N decides from the chat files plus the sends of runs < N only. So run 2 again after run 3 gives identical output, and deleting `out/` but keeping `state/` regenerates byte-identical files.

## Keys and secrets

None are needed. `.env` is git-ignored anyway, in case an LLM is added later; it would be
read from the environment, never from code.

## Files

| Path | What |
|---|---|
| `PLAN.md` | The plan written before building, with the expected decisions and the open questions |
| `DECISION-CHECK.md` | A hand check of every lead in every run against the CSVs |
| `AGENT-NOTES.md` | Where the coding agent's output was read, a problem found and corrected |
| `agent-log/` | The prompt log and the exported chat |
