# PLAN: Kestrel Code Labs follow-up agent

Written before any code. Batch: `data/batch-afternoon/`.
Sections 1–9 are your plan, each followed by **Review** notes on what was wrong or missing.
Section 10 holds the expected decisions, section 11 the open questions.

Calendar used below (checked against Jan 1 2026 = Thursday):
Feb 1, 8, 15, 22 and Mar 1 are Sundays. Run 1 = Thu 12 Feb 11:00, run 2 = Mon 16 Feb 11:00, run 3 = Mon 2 Mar 10:30. All three runs are inside working hours.

---

## 1. Language and approach

Python 3, standard library only. Messages come from templates; no LLM, so no API key is needed.

**Review:** Fine. With no LLM there are no secrets at all, but the README should still say so and `.env` stays in `.gitignore`.

## 2. Date engine

Working days Mon–Sat, hours 10:00–19:00 IST. "N working days after" uses dates only and skips Sundays. Plus a "next sendable date" function. Unit tests from the rule examples (Sat + 1 working day = Mon).

**Review — add:**
- `first_working_day_of_next_month(date)` for rule 13. Mar 1 2026 is a Sunday, so the come-back date is **Mon 2 Mar**, which is exactly run 3. This needs a test.
- `is_sendable(datetime)`: Sunday, or before 10:00 or after 19:00, means not sendable. If a follow-up is due then, the action is WAIT and `next_due` is the next sendable date (rule 2).
- All datetimes are timezone-aware (+05:30). Due dates compare as dates; "is it inside working hours" uses the run's datetime.
- More tests: Sunday start (Sun + 1 = Mon), a span that crosses two Sundays (Sat 14 Feb + 7 = Mon 23 Feb), and the hour boundaries 09:59, 10:00, 19:00, 19:01.

## 3. Loading and validation

Load `chats.json`, and from run 2 also `new_messages.json`, including new leads. Bad data (for example an impossible date) goes to HUMAN with a log entry. The run never crashes.

**Review — add:**
- **Read the files listed in `run_dates.json` (`read`)**, not a hard-coded list per run number.
- **Merge our own outbox sends back into the history.** `new_messages.json` does **not** contain the follow-ups we send in runs 1 and 2. Example: Kunal (L-512) gets follow-up 2 in run 1 at 12 Feb 11:00. That message must sit in his history before his 14 Feb reply. Each one is added as `from: us, tag: followup`, with `ts` set to that run's time.
- **Ignore messages dated after the run time**, and log them (a lead cannot be judged on a future message).
- Sort each lead's messages by `ts` after merging.
- Per-lead checks: a `messages` key that is a list (missing or wrong type → HUMAN + log, and the rest of the file is still processed; Part D4); valid ISO `ts` with an offset; `from` is `lead` or `us`; `text` present; `lead_id` present and unique. A `new_messages` entry for an unknown `lead_id` that is not in `new_leads` gets logged and sent to HUMAN.
- Validation is per lead. One bad message makes only **that lead** HUMAN (rule 8), never the whole file. If the whole file cannot be parsed, log it and exit with a clear error and a non-zero code. That is still not a traceback.
- Every caught exception is logged with lead id and reason. No bare `except: pass`.

## 4. Decision engine

Priority order: broken data (8) > stop (9) > paid (10) > unclear (11) > lead's last message unanswered (12) > come back next month (13), then the schedule (4–7): 1/3/7 working days after the start message, the late-send rule, max 3, reset on reply.

**Review — the order is right. What's missing:**
- **Map each rule to an action:** 8 → HUMAN, 9 → STOP, 10 → STOP (the handout says STOP for paid), 11 → HUMAN, 12 → HUMAN, 13 → WAIT `C` or SEND `C`, all 3 sent with no reply → STOP.
- **Rules 9 and 10 look at the whole history, not just the last message.** A stop is "forever". Shruti (L-515) and Ajay (L-503) stopped, and then a message from us or another message came after the stop.
- **Stop detection must not overreach.** Sunil (L-507) said "not now, leave it for now". That is not clearly a stop and not clearly "later", so it is rule 11 → HUMAN. Stop phrases (English + Hinglish) we need to match: "please don't message me again", "no more msgs pls", "msg mat karo", "band karo ye messages". Anything that only half-matches goes to HUMAN.
- **Paid detection must not overreach either.** Mohit (L-502) asks "how do I pay the advance?". A plain `pay` keyword would wrongly STOP him. Only count a payment as paid when it's stated: "advance paid", "paid ₹…", or our own "payment received".
- **Start message (rule 4):** the latest `us` message without `tag: followup` that comes after the lead's last message. Polite closers like "Sure, no worries" (L-507) or "Understood…" (L-515) are technically "our last message", so the higher rules must catch those leads first. That order is why the priority list matters.
- **Rule 13 overrides rule 4 for that reply.** Pankaj (L-514) got "Agle mahine message karta hoon", which is not a start message. The come-back message we send is the new start message, so follow-up 1 is due 1 working day after it.
- **Count follow-ups since the start message**, including ones from earlier runs (taken from state). Next number = count + 1. Due date = max(normal date from rule 5, 1 working day after the previous follow-up's actual send date) (rule 6). If the date is overdue, send now, but **only the next number** and only one per run.
- **Rule 2 check last:** if a SEND is due but the run time is not sendable, change it to WAIT with the next sendable date.
- **Fill `followup_no` and `next_due` exactly as the handout says:**
  - WAIT: the number due next and its due date.
  - SEND 1 or 2: the date the next follow-up is due, already using the late rule with today as the send date.
  - SEND 3: `next_due` blank.
  - SEND C: `next_due` = follow-up 1's due date.
  - STOP and HUMAN: both blank.

## 5. State file `state/sent.json`

Records what was sent in each run, so a re-run sends nothing twice and later runs know the history. Each message counts as sent at its run's time.

**Review — needs a clear re-run model:**
- State is keyed by run number: `{"1": [{lead_id, followup_no, ts, text}], "2": [...]}`.
- Run N decides using **chat files + state from runs < N only**, so re-running run N gives the same result even after run N+1 has run.
- If state already has run N, recompute and compare. If it's identical, rewrite the same outputs and log "re-run, nothing new sent". If it differs, which only happens if the data files changed, log a warning and do **not** overwrite later runs silently.
- Refuse to run N if run N-1 is not in state (runs go in order, rule 2 of the handout). Run 1 needs nothing.
- Rule 6 "never two follow-ups to one lead on the same date" also blocks a second run on the same day (e.g. `--at` twice). The check reads the send dates in state.
- Outputs are rebuilt from state + data only, so **deleting `out/` but keeping `state/` and re-running gives identical files**. This gets a test (Part D4), as does "run 1 → 2 → 3, then run 2 again → unchanged".
- Write the state file atomically (write to a temp file, then rename), so a crash mid-write can't corrupt it.

## 6. Messages

English or Hinglish to match the lead, short, signed "Karan, Kestrel Code Labs", never promising profit, accuracy or a delivery date. Follow-up 1 mentions the price if our last message had one.

**Review — add:**
- **"Our last message" for the price check means the start message.** Take the price from it with a ₹ regex. Ritu (L-509) has no price (samples only), so her follow-up 1 is a plain check-in. Isha had a price range, which needs handling, though she's STOP anyway.
- **Every follow-up 1 with a price also offers a short call with Karan** (rule 14). Follow-up 2 = one useful point (how we work, or a sample) + a call (rule 15). Follow-up 3 = a polite close + "message any time" (rule 16). Come-back = "you asked us to come back this month, is now a good time?" (rule 17).
- **Language detection** from the lead's own messages, using a Hinglish word list (`hai, ka, kitna, chahiye, bhai, karo, nahi, kya, bas, aur, theek, mahine, …`). Nikita (L-516) mixes ("Rate kya hai?", "Bas itna") → Hinglish.
- A test checks that every generated message is short (e.g. ≤ 300 characters), ends with the signature, and contains none of these banned words: profit, guarantee, accurate/accuracy, "X days", deliver, by <date>.
- Use the lead's first name. Don't repeat the exact text of an earlier follow-up in the chat.

## 7. Command and outputs

`python followup.py --run 1` (and 2, 3). Outputs `out/run-<n>/decisions.csv`, `outbox.jsonl` and a log file. Re-running gives identical output and no new outbox lines.

**Review — add:**
- The handout says the agent "takes the run date and time as input". Add `--at 2026-02-12T11:00:00+05:30` as well. `--run N` looks the time up in `run_dates.json`.
- `outbox.jsonl` is **rewritten** from state each run, never appended, so a re-run cannot add lines. One line per SEND: `lead_id, run, ts, followup_no, language, text`.
- `decisions.csv`: rows sorted by `lead_id`, fixed column order, UTF-8 (for ₹), `csv` module quoting. No wall-clock time anywhere in it.
- The log is `out/run-<n>/run.log`, with one line per decision and one per data problem. It says whether this was a first run or a re-run.
- Also build `--data-dir`, defaulting to `data/batch-afternoon`.

## 8. Expected actions

The full table is in section 10 below, for run 1 plus a draft for runs 2 and 3.

## 9. Unclear rules

The questions are in section 11 below.

## Missing from the plan (deliverables from the handout)

- `README.md`: how to run each run, plus every choice made on the questions in section 11.
- Tests (`tests/`, `unittest`): the date engine, the decision engine for every lead against the table in section 10, a re-run test (run twice → same CSV, same outbox), and a bad-data test (L-510 → HUMAN, run completes).
- `AGENT-NOTES.md`: at least one place where you caught and corrected my output.
- Before the last commit: export this chat into `agent-log/`.

---

## 10. Expected decisions

### Run 1 — Thu 12 Feb 2026 11:00 (17 leads)

| Lead | Action | No | next_due | Why |
|---|---|---|---|---|
| L-501 Divya | SEND | 1 | 2026-02-14 | Start = our price msg Wed 11 Feb. FU1 due 12 Feb. Price ₹7,000 → ask + offer call. English. Next: FU2 = 3 wd after 11 Feb = Sat 14 Feb. |
| L-502 Mohit | SEND | 1 | 2026-02-14 | Start Wed 11 Feb 17:10 (₹6,000). FU1 due today. English. |
| L-503 Ajay | STOP | | | "msg mat karo yaar, mujhe nahi chahiye": stop in Hinglish (rule 9). |
| L-504 Amit | WAIT | 3 | 2026-02-13 | Start Thu 5 Feb. FU1 6 Feb and FU2 9 Feb were on time. FU3 = 7 wd after 5 Feb = Fri 13 Feb. |
| L-505 Swati | STOP | | | 3 follow-ups sent (2, 4, 9 Feb) after start 31 Jan, no reply (rule 7). |
| L-506 Yash | STOP | | | "Advance paid ₹3,000" + our "Payment received" → paid (rule 10). |
| L-507 Sunil | HUMAN | | | "not now, leave it for now" could be a stop or a "later" → unclear (rule 11). See Q1. |
| L-509 Ritu | WAIT | 1 | 2026-02-13 | Start today 10:05. FU1 due tomorrow. |
| L-510 Hemant | HUMAN | | | Our message has `ts` 2026-02-32, an impossible date → broken data (rule 8), logged. |
| L-511 Isha | STOP | | | "no more msgs pls. thx" (rule 9). |
| L-512 Kunal | SEND | 2 | 2026-02-17 | Start Mon 9 Feb, FU1 10 Feb. FU2 = 3 wd = 12 Feb (today). Hinglish. FU3 = 7 wd after 9 Feb = Tue 17 Feb. |
| L-513 Varun | SEND | 2 | 2026-02-17 | Start Mon 9 Feb, FU1 10 Feb, FU2 due today. English. FU3 = 17 Feb. |
| L-514 Pankaj | WAIT | C | 2026-03-02 | "Agle mahine karte hain" sent 7 Feb → first working day of March = Mon 2 Mar (1 Mar is a Sunday). |
| L-515 Shruti | STOP | | | "Please don't message me again" (rule 9). Our later "Understood" doesn't change it. |
| L-516 Nikita | SEND | 1 | 2026-02-14 | Start Wed 11 Feb (₹6,500). FU1 due today. Hinglish. |
| L-517 Prakash | WAIT | 2 | 2026-02-13 | Start Tue 10 Feb, FU1 11 Feb. FU2 = 3 wd = Fri 13 Feb. |
| L-518 Ravi | SEND | 1 | 2026-02-14 | Start Wed 11 Feb (₹2,500). FU1 due today. Hinglish. |

Totals: SEND 6, WAIT 4, STOP 5, HUMAN 2.

### Run 2 — Mon 16 Feb 2026 11:00 (draft, 18 leads)

| Lead | Action | No | next_due | Why |
|---|---|---|---|---|
| L-501 | SEND | 2 | 2026-02-19 | FU2 was due Sat 14 Feb → late. FU3 = max(7 wd = 19 Feb, 1 wd after today = 17 Feb). |
| L-502 | HUMAN | | | Lead replied 14 Feb (asks how many days + how to pay advance), no reply from us (rule 12). Not "paid". |
| L-503, L-505, L-506, L-511, L-515 | STOP | | | Same as run 1. |
| L-504 | SEND | 3 | | FU3 was due 13 Feb → late. Last one. |
| L-507, L-510 | HUMAN | | | Same as run 1. |
| L-508 Zoya (new) | SEND | 1 | 2026-02-18 | Start = our ₹7,000 msg Sat 14 Feb. FU1 due Mon 16 Feb. Hinglish. FU2 = 3 wd after 14 Feb = Wed 18 Feb. |
| L-509 | SEND | 1 | 2026-02-17 | FU1 was due 13 Feb → late. No price. FU2 = max(16 Feb, 17 Feb) = 17 Feb. |
| L-512 | WAIT | 1 | 2026-02-17 | Lead replied 14 Feb → count reset. Our 16 Feb 10:20 reply (₹5,500) is the new start. FU1 due Tue 17 Feb. |
| L-513 | WAIT | 3 | 2026-02-17 | FU2 was sent on time in run 1. FU3 due 17 Feb. |
| L-514 | WAIT | C | 2026-03-02 | Still February. |
| L-516 | SEND | 2 | 2026-02-19 | FU2 due 14 Feb → late. FU3 = max(19 Feb, 17 Feb). |
| L-517 | SEND | 2 | 2026-02-18 | FU2 due 13 Feb → late. FU3 = max(7 wd after 10 Feb = 18 Feb, 17 Feb). |
| L-518 | STOP | | | "band karo ye messages please" on 13 Feb (rule 9). |

### Run 3 — Mon 2 Mar 2026 10:30 (draft)

| Lead | Action | No | next_due | Why |
|---|---|---|---|---|
| L-501, L-516, L-517 | SEND | 3 | | FU3 overdue. Last one. |
| L-502, L-507, L-510 | HUMAN | | | No new data since run 2, so nothing changed. |
| L-503, L-505, L-506, L-511, L-515, L-518 | STOP | | | Same as before. |
| L-504 | STOP | | | 3 follow-ups sent, no reply. |
| L-508 | SEND | 2 | 2026-03-03 | FU2 due 18 Feb → late. FU3 = max(7 wd after 14 Feb = 23 Feb, 1 wd after 2 Mar = 3 Mar). |
| L-509 | SEND | 2 | 2026-03-03 | FU2 due 17 Feb → late. FU3 = max(20 Feb, 3 Mar). |
| L-512 | SEND | 1 | 2026-03-03 | FU1 due 17 Feb → late. Price ₹5,500. FU2 = max(19 Feb, 3 Mar). |
| L-513 | SEND | 3 | | FU3 due 17 Feb → late. |
| L-514 | SEND | C | 2026-03-03 | First working day of March. Come-back message (Hinglish). It becomes the new start, so FU1 = Tue 3 Mar. |

---

## 10b. Check against TEST-CHECKLIST.md Part D

Every trap lead in D2 matches the tables above: L-503, L-511, L-518, L-506, L-510, L-514, L-512, L-502, L-508, and the continued numbering for L-504/505/512/513/517. The D1 date examples agree too: Sat + 3 = Wed (L-508 FU2 = 18 Feb), and run 3 = first working day of March.
The check turned up two gaps in sections 3 and 5: a lead with no `messages` key, and the "delete outputs, keep state → identical" re-run test. Both are added above.

## 11. Open questions on `followup_rules.md`

**Answers chosen (Prompt 5).** These go into the README as decisions:
1. L-507 → HUMAN (rule 11). 2. Sendable window is 10:00 ≤ t < 19:00. 3. L-502 → HUMAN in runs 2 and 3. 4. No new lead messages between run 2 and run 3. 5. The late rule applies at every step. 6. Only the next number is sent, never skipped (D2). 7. Paid + unanswered → STOP (rule 10 > rule 12). 8. Nikita → Hinglish. 9. A late come-back goes at the first run on/after its due date and becomes the start message.

Original questions:

1. **L-507 Sunil, "not now, leave it for now".** I read it as unclear (rule 11) → HUMAN. The alternative readings are stop (→ STOP) or "later" (but no month is given, so rule 13 doesn't apply). Is HUMAN right?
2. **Working-hours edges.** Is 19:00 exactly still sendable? I plan 10:00 ≤ t < 19:00. It doesn't affect these three runs.
3. **Rule 12 vs. "unclear" for L-502 in run 2.** Mohit asks about delivery time and how to pay the advance. I plan HUMAN for rule 12, and HUMAN again in run 3 because there's no reply from us in the data. OK?
4. **Run 3 input.** `run_dates.json` says run 3 reads `new_messages.json` again, which only covers up to 16 Feb 11:00. So I assume no lead wrote anything between run 2 and run 3. Correct, or will more data be given for run 3?
5. **Late follow-up chains.** When a follow-up goes out late, is the next due date always max(rule 5 date, 1 wd after the actual send)? I apply it to every step (FU1→FU2 and FU2→FU3), not only the first late one.
6. **Overdue by more than one step.** In run 3, FU2 and FU3 dates have both passed for L-508/L-509, but I send only FU2 (rule 6: in order, one per run). Confirm.
7. **Paid but still talking.** For L-506 the action is STOP (no sales follow-ups). Should a paid lead whose last message is unanswered be HUMAN instead? It doesn't happen in this data. I plan STOP, since rule 10 is above rule 12.
8. **Mixed-language leads.** Nikita (L-516) writes mostly English with Hindi words. I plan Hinglish. OK?
9. **Come-back message time.** Pankaj said "agle mahine" on 7 Feb. If no run falls on 2 Mar, I'd send the come-back at the first run after it (late), and that send becomes the start message. OK?
