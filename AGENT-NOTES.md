# Agent notes: reading the coding agent's output and correcting it

Coding agent: Claude Code (desktop app). The full prompt log is in `agent-log/PROMPTS.md`,
and every commit lists the prompts behind it.

## 1. My correction: paid detection gave a wrong STOP (Prompt 15)

- **Where:** `agent/classify.py`, `says_paid()`, which feeds rule 10 in `agent/decide.py`. It was built in step 6 (Prompt 8).
- **What the agent produced:** the agent's own pattern list included a bare `r"\bpaid\b"`, and only negations ("not paid") were excluded. The agent's test covered only "how do I pay the advance?", which never contains the word *paid*, so the gap was hidden.
- **What was wrong, and how I noticed:** I tested a lead whose latest, unanswered message was *"When does the remaining balance need to be paid?"* The agent returned **STOP (rule 10, paid)**. That's wrong. It is a question about a payment still to come, so nobody has paid. The lead is waiting for an answer, so it should be **HUMAN (rule 12)**. A wrong STOP is the worst failure here, because rule 10 means we never follow up a hot lead again.
- **What I told it to change:** fix the paid detection. Keep STOP for confirmed payments such as *"I have paid the advance."* Add regression tests for both cases and run the suite.
- **What the agent changed:** `says_paid()` now checks the lead's text sentence by sentence. A sentence counts as paid only if it is a statement (no `?`), is not negated, and doesn't talk about a payment still to come (`PAID_NOT_YET`: "to be paid", "will be paid", "need to", "when", "how", "kab", …). Our own "Payment received" still counts as before.
- **How it was checked:**
  - Before the fix, reproduced it: the balance question → STOP rule 10.
  - New tests in `tests/test_decide.py`:
    - `test_regression_balance_question_is_human_rule_12` → HUMAN, rule 12.
    - `test_regression_confirmed_payment_is_stop_rule_10` → STOP, rule 10.
    - `test_regression_paid_wording_variants`: 7 not-paid wordings and 4 paid ones, including "I have paid the advance. When will you start?"
  - Ran the new tests against the **old** `classify.py`: the balance-question test and its variants fail (6 failures counting subtests).
  - With the fix, the full suite passes (68 tests).
  - Re-ran runs 1–3: the outputs are byte-identical. L-506's "Advance paid ₹3,000 via UPI" is still STOP, and L-502 is still HUMAN.

## 2. Problems found in the agent's own output during the build

Each of these came from checking the agent's output against the rules or the test checklist.
The agent fixed them itself, and each is recorded in the commit named.

| # | Step | What was wrong | How it was found | What changed | Commit |
|---|---|---|---|---|---|
| a | 9 | `out/run-N/run.log` was **appended to** with clock times, so every re-run changed a committed file. Checklist A3 needs `git status` to be empty after a re-run, so this would have failed | Read A3 before the real runs | `run.log` is rewritten each run with no clock times. First-run/re-run lines go to the git-ignored `logs/followup.log` | 1801cde |
| b | 9 | After the first commit of the outputs, git warned that `run.log` and `state/sent.json` were written with **CRLF** on Windows. Regenerated files would not be byte-identical to the committed LF files (A3, hardest version) | The git warning on commit | Both writers use `newline="\n"`, and `.gitattributes` pins LF. Then checked: no CR bytes, and `git hash-object` = HEAD | eb8304f |
| c | 6 | The decision engine used `list.index()` to find messages, which compares by value, so two identical messages could match the wrong one | Read the code before running it | Position-based lookups instead | f966153 |
| d | 6 | Reason text said "1 working **days**" | Read the printed decision table | Singular/plural fixed | f966153 |
| e | 6 | Possible wrong STOP: a plain `pay` keyword would mark L-502's "how do I pay the advance?" as **paid** (rule 10) and stop a hot lead | Read every real message against the classifiers before writing the engine | Only a payment statement counts ("advance paid…", our "payment received"). There's a test for it | f966153 |
| f | 5 | The Windows console crashed printing `₹` (cp1252) | The check script failed | The CLI writes UTF-8 to stderr, and all files are opened as UTF-8 | 96f5f68 |

## 3. Plan review against the trap table (before building)

The plan (`PLAN.md`) was compared with TEST-CHECKLIST Part D before any code was written.
Section 10 matched every trap lead. Two gaps were found and added (Prompts 4–5, commit a893aec):
- a lead with no `messages` key → HUMAN
- the test "delete outputs, keep state → identical"
