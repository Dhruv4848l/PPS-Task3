# Agent notes: reading the coding agent's output and correcting it

Coding agent: Claude Code (desktop app). The full prompt log is in `agent-log/PROMPTS.md`,
and every commit lists the prompts behind it.

## 1. My correction

> **TO FILL IN (by me, not the agent).** The handout and TEST-CHECKLIST Part E ask for a *real*
> mistake that **I** found in the agent's output, with what I saw and what I changed.
> Copy it here from `TRACKER.md` → "Agent mistakes caught".

- **Where** (file / step / prompt number):
- **What the agent produced:**
- **What was wrong, and how I noticed:**
- **What I changed or told it to change:**
- **How I checked the fix:**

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
