# Prompts log

## Prompt 1 — Fri Nov 27 16:30:06 IST 2026

```text
Before we start the task, set up this folder. Do these steps now:

1. If this folder has no .git folder of its own, run `git init` here, even if a parent folder is a git repository.
2. If git has no user name or email, set them for this repository only (`git config user.name` and `git config user.email`).
3. Make a `.gitignore` file that ignores `.env`, `.venv/`, `node_modules/` and `__pycache__/`.
4. Make the folder `agent-log/` and the file `agent-log/PROMPTS.md`. If the file is already there, keep it and continue its numbering.
5. Add this whole message to `agent-log/PROMPTS.md` as the next "Prompt N", with the date and time.
6. Commit all files. Use the commit message format below, with the title "Setup".

From now on, follow these rules.

LOG EVERY MESSAGE
- When I send you a message, first add it to `agent-log/PROMPTS.md` as the next "Prompt N", with the date and time. Copy it word for word. Do not shorten or reword it.
- Get the date and time by running the `date` command. Do not guess it.
- If my message has an API key, password or token in it, write [SECRET REMOVED] in its place, in the log and in commit messages.
- If you are in a plan or read-only mode and cannot write files, log the message as soon as you can write again.
- Under each prompt, add 1 to 3 lines: what you did, the files you changed, and the commands you ran.
- If I reject, undo or correct your work, write that down in one line.
- Never change or delete earlier entries in `agent-log/PROMPTS.md`.

COMMIT WHEN A PIECE OF WORK IS DONE
- Do not commit after every message. Commit when one piece of work is finished and runs (for example, one step of the plan), or when I tell you to commit.
- Use this commit message format:

    <one line: what this commit adds or changes>

    Prompts for this commit:
    - Prompt 4 (10:42): <my message, word for word>
    - Prompt 5 (10:47): <my message, word for word>

    Corrections: <what I rejected, undid or corrected, or "none">
    Commands run: <the main commands, for example the tests>

- List every prompt since the last commit, in order. If a prompt is longer than 15 lines, write its first 15 lines and then "(full text: agent-log/PROMPTS.md, Prompt N)".
- Write the commit message to the file `.git/COMMIT_DRAFT.txt` and commit with `git commit -F .git/COMMIT_DRAFT.txt`. Git never tracks files inside `.git/`.

KEYS
- Never put API keys or passwords in a file that git tracks. Read them from an environment variable or from `.env`.

When the setup is done, reply "Setup done" and wait for my next message.
```

**Done:** Ran `git init` here. Git name/email already set globally, so no repo-level config was added. Created `.gitignore` and `agent-log/PROMPTS.md`, then committed all files as "Setup".
**Files:** `.gitignore`, `agent-log/PROMPTS.md` (new); `AGENT-SETUP-PROMPT.md`, `HANDOUT.md`, `data/` (committed unchanged).
**Commands:** `date`, `git init`, `git config user.name`, `git config user.email`, `git add -A`, `git commit -F .git/COMMIT_DRAFT.txt`.

## Prompt 2 — Fri Nov 27 16:30:56 IST 2026

```text
Read HANDOUT.md and everything in data/batch-afternoon/ (followup_rules.md, chats.json, new_messages.json, run_dates.json). Do not write code yet. Write PLAN.md and show it to me.

My plan, put it into PLAN.md and tell me where it is wrong or missing something:
1. Python, standard library only. Messages from templates, no LLM needed.
2. Date engine: working days Mon-Sat, hours 10:00-19:00 IST, "N working days after" skips Sundays and ignores time of day, next sendable date. Unit tests from the rule examples (Saturday + 1 working day = Monday).
3. Load and validate chats.json, and from run 2 also new_messages.json (including new leads). Bad data (for example an impossible date) goes to HUMAN with a log entry, the run never crashes.
4. Decision engine in the priority order of the rules: broken data (8) > stop request in any language (9) > paid (10) > unclear (11) > lead's last message has no reply (12) > come back next month (13), then the follow-up schedule (4-7): 1, 3, 7 working days after the start message, the late-send rule, max 3, reset when the lead replies.
5. State file state/sent.json: records what was sent in each run, so a re-run sends nothing twice and later runs know the history. Each message counts as sent at its run's time.
6. Messages: English or Hinglish to match the lead, short, signed "Karan, Kestrel Code Labs", never promise profit, accuracy or a delivery date. Follow-up 1 mentions the price if our last message had one.
7. One command per run: python followup.py --run 1 (and 2, 3). Outputs out/run-<n>/decisions.csv, outbox.jsonl and a log file. Re-running a run gives identical output and no new outbox lines.
8. Before building, list for every lead in run 1 the action you expect and why, so I can check it against the rules.
9. List anything unclear in followup_rules.md as questions for me.
```

**Done:** Read HANDOUT.md and all four files in data/batch-afternoon/. Wrote PLAN.md: your 9 points with review notes, expected decisions per lead for run 1 (plus drafts for runs 2–3), and 9 open questions. No code, no commit yet.
**Files:** `PLAN.md` (new), `agent-log/PROMPTS.md`.
**Commands:** `date`, `cat` on HANDOUT.md and the data files.

## Prompt 3 — Fri Nov 27 16:33:57 IST 2026

```text
## 4. Then
- Read PLAN.md and the expected-decision list. **Correct at least one thing.** Check it against `TEST-CHECKLIST.md` Part D (the trap table). That correction is logged, and it counts toward the coding-agent point.
- Build step by step, in the order of the TRACKER steps for Task 3. After each step, run the matching Part D checks **yourself**.
- At the end, write `AGENT-NOTES.md` (one real correction), `/export` the chat into `agent-log/`, and make the final commit.
```

**Done:** Nothing built. This text reads as steps for the user (correct the plan, run the Part D checks, /export). Asked the user for their correction before building, and didn't open TEST-CHECKLIST.md or TRACKER.md.
**Files:** `agent-log/PROMPTS.md`.
**Commands:** `date`, `ls` of this folder and the parent folder.

## Prompt 4 — Fri Nov 27 16:34:49 IST 2026

```text
Compare section 10 of PLAN.md with the Part D trap table, and send me what's wrong plus your answers to the open questions in section 11. I'll fix PLAN.md, log the correction and commit it.
```

**Done:** Read Part D of ../TEST-CHECKLIST.md and compared it with PLAN.md section 10. All Part D traps match the plan. Found 2 gaps elsewhere in the plan (missing `messages` key validation, and the "delete outputs, keep state" re-run check), and proposed answers to the section 11 questions. PLAN.md not edited.
**Files:** `agent-log/PROMPTS.md`.
**Commands:** `date`, `grep`/read of ../TEST-CHECKLIST.md Part D.

## Prompt 5 — Fri Nov 27 16:35:41 IST 2026

```text
Yes, apply and commit
```

**Done:** Added the 2 Part D gaps to PLAN.md (sections 3 and 5), plus a Part D check note (10b) and the chosen answers to the section 11 questions. Committed PLAN.md with prompts 2–5.
**Files:** `PLAN.md`, `agent-log/PROMPTS.md`.
**Commands:** `date`, `git add -A`, `git commit -F .git/COMMIT_DRAFT.txt`.

## Prompt 6 — Fri Nov 27 16:36:31 IST 2026

```text
Yes, start step 1
```

**Done:** Read the Task 3 steps in ../TRACKER.md. Steps 1–3 were already done, so I built step 4: the date engine (`agent/dates.py`), with 26 unit tests covering the Part D1 cases. All tests pass.
**Files:** `agent/__init__.py`, `agent/dates.py`, `tests/__init__.py`, `tests/test_dates.py`, `agent-log/PROMPTS.md`.
**Commands:** `date`, `python -m unittest -v tests.test_dates`, `git commit -F .git/COMMIT_DRAFT.txt`.

## Prompt 7 — Fri Nov 27 16:38:55 IST 2026

```text
Yes, step 5
```

**Done:** Built step 5: the loader and validation (`agent/loader.py`). Bad data is logged and flagged on that lead only; an unreadable file raises LoadError. Messages after the run time are ignored. Added 10 loader tests (36 total, all pass). Part D checks done by hand: L-510 is flagged and the other 16 leads are clean; a copy with L-507's `messages` key removed flags only L-507 and L-510, and all 17 leads still load.
**Files:** `agent/loader.py`, `tests/test_loader.py`, `agent-log/PROMPTS.md`.
**Commands:** `date`, `python -m unittest tests.test_loader tests.test_dates`, a Python check script on the real data and a broken copy in the scratchpad, `git commit -F .git/COMMIT_DRAFT.txt`.

## Prompt 8 — Fri Nov 27 16:41:06 IST 2026

```text
Yes, step 6
```

**Done:** Built step 6: text classifiers (`agent/classify.py`: stop, paid, next month, unclear, language, price) and the decision engine (`agent/decide.py`, rules 8→13, then 4–7 and rule 2). All 18 leads × 3 runs match the PLAN.md tables. Part D2 checked by hand from the printed tables. Fixed "1 working days" in the reason text. 47 tests pass.
**Files:** `agent/classify.py`, `agent/decide.py`, `tests/test_decide.py`, `agent-log/PROMPTS.md`.
**Commands:** `date`, a classifier check on every real message, `python -m unittest` (47 OK), a decision table print for runs 1–3, `git commit -F .git/COMMIT_DRAFT.txt`.

## Prompt 9 — Fri Nov 27 16:45:34 IST 2026

```text
Yes, step 7
```

**Done:** Built step 7: the sent-state record (`agent/state.py`, state/sent.json keyed by run, atomic writes, run-order and conflict checks) plus the runner and CLI (`agent/runner.py`, `followup.py`). Message text is still a placeholder until step 8. Part D4 checked by hand with the CLI, writing to the scratchpad: run 1 twice, 1→2→3 then run 2 again, and delete out/ but keep state all give identical files and 0 new outbox lines; the broken copy makes only L-507 (and L-510) HUMAN and logs it. 56 tests pass.
**Files:** `agent/state.py`, `agent/runner.py`, `agent/messages.py` (placeholder), `followup.py`, `tests/test_runner.py`, `agent-log/PROMPTS.md`.
**Commands:** `date`, `python -m unittest` (56 OK), `python followup.py --run 1/2/3` with scratchpad `--out-dir`/`--state`, `md5sum` comparisons, `git commit -F .git/COMMIT_DRAFT.txt`.

## Prompt 10 — Fri Nov 27 16:48:21 IST 2026

```text
Yes, step 8
```

**Done:** Built step 8: English and Hinglish templates for FU1 (with/without price), FU2, FU3 and the come-back message (`agent/messages.py`). A guard blocks long, unsigned or promising messages, and a second variant is used if the first was already sent to the lead. Printed all 20 run 1–3 messages and checked Part D3 (language, signature, content per step, promise grep). 65 tests pass.
**Files:** `agent/messages.py`, `agent/decide.py` (our earlier texts added to the context), `tests/test_messages.py`, `agent-log/PROMPTS.md`.
**Commands:** `date`, `python -m unittest` (65 OK), a message print for runs 1–3, `git commit -F .git/COMMIT_DRAFT.txt`.

## Prompt 11 — Fri Nov 27 16:50:29 IST 2026

```text
Yes, step 9
```

**Done:** Step 9. Before the real runs, fixed run.log so a re-run gives the same file (checklist A3): it's now rewritten each run with no clock times, and first-run/re-run lines go to a git-ignored `logs/followup.log`. Added `.gitattributes` (LF). Ran runs 1→2→3 into out/ and state/. All rows match PLAN.md, the CSV matches the outbox, and no promises or unsigned messages were found. Then the A3 re-run check from a separate shell (below).
**Files:** `agent/runner.py`, `agent/state.py`, `tests/test_runner.py`, `.gitignore`, `.gitattributes`, `out/run-1..3/*`, `state/sent.json`, `agent-log/PROMPTS.md`.
**Commands:** `date`, `python -m unittest` (65 OK), `python followup.py --run 1/2/3`, an output check script, `git add --renormalize`, `git commit -F .git/COMMIT_DRAFT.txt`, then a PowerShell re-run with `git status --porcelain`.
**Self-fix:** git warned that run.log and sent.json were written with CRLF on Windows, so they weren't byte-identical to the committed LF files. Both writers now use LF. Committed separately.
**A3 check (separate PowerShell):** after the re-run of runs 1–3, `git status --porcelain` was empty. After deleting out/ but keeping state/ and re-running, git status was still empty and the file hashes matched (Compare-Object printed nothing). Row and outbox counts did not grow (17/6, 18/6, 18/8). The A4 silent-except search found nothing.

## Prompt 12 — Fri Nov 27 16:53:40 IST 2026

```text
Yes, step 10
```

**Done:** Step 10. Re-derived every lead's decision for runs 1–3 from the raw chats and the real calendar, and wrote the rule and date trace in DECISION-CHECK.md. Comparing the hand table with the committed decisions.csv files gave 0 mismatches (17/18/18 rows).
**Files:** `DECISION-CHECK.md` (new), `agent-log/PROMPTS.md`.
**Commands:** `date`, `python -c calendar` (Jan–Mar 2026), a script comparing the hand table with the CSVs, `git commit -F .git/COMMIT_DRAFT.txt`.

## Prompt 13 — Fri Nov 27 16:55:00 IST 2026

```text
Yes, step 11
```

**Done:** Step 11. Wrote README.md (run commands, options, exit codes, tests, outputs, design, 16 choices) and AGENT-NOTES.md (self-caught fixes a–f, plus the plan review). The user's own correction is left as a TO FILL IN section, because the user hasn't corrected the agent yet in this session and the agent must not invent one. Tests: 65 passed with pytest. A5 mutations (an expected date in a test, WORK_END 19→18, the late rule removed) each made tests fail, and everything passed again after undoing.
**Files:** `README.md`, `AGENT-NOTES.md` (new), `agent-log/PROMPTS.md`.
**Commands:** `date`, `python -m pytest -q`, 3 sed mutations + `git checkout` to undo, a fresh clone into the scratchpad running the README commands, `git commit -F .git/COMMIT_DRAFT.txt`.
**A6 clone check (after commit 08572ad):** in a fresh `git clone` in the scratchpad, runs 1–3 exit 0 and git status is empty. With state/ and out/ deleted and runs 1→2→3 redone from zero, git status is still empty (byte-identical to the committed outputs). pytest: 65 passed.

## Prompt 14 — Fri Nov 27 16:57:45 IST 2026

```text
I'll tell you one
```

**Done:** Nothing changed. Waiting for the user to describe the correction.
**Files:** `agent-log/PROMPTS.md`.
**Commands:** `date`.

## Prompt 15 — Fri Nov 27 17:00:54 IST 2026

```text
Please fix the paid detection in agent/classify.py. I tested “When does the remaining balance need to be paid?” as the lead’s latest unanswered message. It returned STOP under Rule 10, but it should return HUMAN under Rule 12. Keep STOP for confirmed payments such as “I have paid the advance.” Add regression tests for both cases and run the suite.
```

**Done:** Reproduced the wrong STOP (rule 10) for "When does the remaining balance need to be paid?". Fixed `says_paid()` to check sentence by sentence, skipping questions, negations and payments still to come. Added 3 regression tests: the balance question → HUMAN rule 12, "I have paid the advance." → STOP rule 10, and 11 wording variants. They fail on the old code and pass on the new. Suite: 68 passed. Runs 1–3 re-run with unchanged outputs. Wrote the correction into AGENT-NOTES.md section 1 and README choice 3.
**Correction:** User found that paid detection treated a question about a future payment as paid (wrong STOP under rule 10). Fixed as above.
**Files:** `agent/classify.py`, `tests/test_decide.py`, `AGENT-NOTES.md`, `README.md`, `agent-log/PROMPTS.md`.
**Commands:** `date`, a reproduction script, `python -m pytest -q` (68 passed), regression tests run against the HEAD classify.py (6 failed), `python followup.py --run 1/2/3`, `git status`, `git commit -F .git/COMMIT_DRAFT.txt`.

## Prompt 16 — Fri Nov 27 17:03:00 IST 2026

```text
then continue with the final step i.e. 12
```

**Done:** Step 12, part 1. The GitHub CLI isn't installed and there's no remote. Exported this chat with the app's transcript export (the equivalent of /export; zip in Downloads) and checked it for secrets: no keys or tokens, but the Claude account email appeared 3 times. User's answers to the agent's questions: "Redact it" and "I create repo, you push". Saved a redacted copy to `agent-log/chat-export/transcript.jsonl` and a readable `agent-log/chat.md`. Final commit made. The push waits for the user's private repo URL.
**Files:** `agent-log/chat.md`, `agent-log/chat-export/transcript.jsonl` (new), `agent-log/PROMPTS.md`.
**Commands:** `date`, `git remote -v`, `gh --version` (not found), session transcript export, `unzip`, grep for emails and keys, a converter script in the scratchpad, `python -m pytest -q`, `git commit -F .git/COMMIT_DRAFT.txt`.

## Prompt 17 — Fri Nov 27 17:07:10 IST 2026

```text
https://github.com/Dhruv4848l/PPS-Task3
```

**Done:** Added `origin` = https://github.com/Dhruv4848l/PPS-Task3.git and pushed `master` from PowerShell (Git Bash couldn't run the credential helper). Remote master = local master = 162c64a, 0 ahead / 0 behind, 40 files each. Anonymous requests to the repo page and the API both return 404, so the repo is private. Then committed this log entry and pushed again. The collaborator invite is left to the user.
**Files:** `agent-log/PROMPTS.md`.
**Commands:** `date`, `git remote add origin …`, `git ls-remote origin`, `git push -u origin master`, `git fetch`, `git rev-parse`, `git rev-list --left-right --count`, `curl` (anonymous, 404), `git commit -F .git/COMMIT_DRAFT.txt`, `git push`.
