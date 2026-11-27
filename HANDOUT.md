# Task 3: Follow-up agent

Kestrel Code Labs is a fake company. It builds TradingView (Pine Script) indicators,
strategies and screeners for traders. Karan does sales. Nikhil is the developer.
Many leads go quiet after a chat. Karan wants an agent that follows them up the right way.

## What to build

An agent that reads lead chat histories and, for one run date and time, decides for each lead:

| Action | Meaning |
|---|---|
| `SEND` | Send a message to this lead in this run. Write the message. |
| `WAIT` | Send nothing now. Say when the next message is due. |
| `STOP` | Send this lead no more follow-ups. Use it when the lead asked us to stop, when the lead has paid, or when all 3 follow-ups are sent and the lead has not replied. |
| `HUMAN` | Karan must look at this chat. Say why. |

The agent does not send real messages. It writes them to an outbox file.
You may use an LLM to write the message text, or templates, or both.

## What we give you

You are told your batch on the day. Use only `data/batch-<your batch>/`.

| File | What it is |
|---|---|
| `chats.json` | Lead chat histories up to run 1. Each message has `ts` (IST), `from` (`lead` or `us`), `sender`, `text`. Our follow-up messages have `"tag": "followup"`. |
| `new_messages.json` | Messages that came in after run 1 and before run 2. It can also hold new leads. Use it from run 2 on. |
| `run_dates.json` | The 3 runs, in order, with date and time. |
| `followup_rules.md` | The business rules. Your agent follows these. |

All names and phone numbers are fake. Do not call or message them.

Next to this handout you also get `AGENT-SETUP-PROMPT.md`. Paste it into your coding agent first. It sets up git and the prompt log.

## Output for each run

Write `out/run-<n>/decisions.csv` with these columns:

| Column | Value |
|---|---|
| `lead_id` | From the data. |
| `action` | `SEND`, `WAIT`, `STOP` or `HUMAN`. |
| `followup_no` | `1`, `2`, `3`, or `C` for a come-back message. For `WAIT`, the number that is due next. Blank for `STOP` and `HUMAN`. |
| `next_due` | `YYYY-MM-DD`. For `WAIT`: the date the waiting message is due. For `SEND`: the date the message after this one is due (blank after follow-up 3). Blank for `STOP` and `HUMAN`. |
| `reason` | A short reason in plain words. |
| `message` | The message text, for `SEND` only. |

Also write `out/run-<n>/outbox.jsonl` (one line per message sent) and a log file.

## Your coding agent's record

We read how you prompted your coding agent. Set this up before you start.

1. Open `AGENT-SETUP-PROMPT.md`. Paste its text into your coding agent as your first message. The agent then sets up git and logs each of your messages in `agent-log/PROMPTS.md`. Each time a piece of work is done, it makes a commit that lists the prompts behind that work.
2. Do not edit `agent-log/` yourself.
3. At the end, save your agent's full chat into `agent-log/`. In Claude Code, use `/export`. In other agents, use their export option, or copy the whole chat into `agent-log/chat.md`.
4. Make a last commit. Hand in the whole folder, with the `.git` folder in it.

## Rules

1. Follow `followup_rules.md`. If a rule is not clear to you, ask the person running the test,
   or write your choice and the reason in your README.
2. Your agent takes the run date and time as input, so it can run at any date and time.
   Run the three runs in `run_dates.json` in order. Each message your agent sends counts as sent at that run's
   time. Keep a record, so later runs know what was sent.
3. Running the same run again never sends anything twice: no new outbox lines, and
   `decisions.csv` comes out the same.
4. Bad data never crashes a run. Log the problem and carry on with the other leads.
5. Log every error. No silent `except: pass`.
6. API keys go in an environment variable or a `.env` file that is not in your code or repo.
7. Write at least one automated test.
8. Any language, any tools, any coding agent are fine.

## What to hand in

- Your code and a README: how to run each run, and any choices you made.
- `out/run-1/`, `out/run-2/`, `out/run-3/` with `decisions.csv` and `outbox.jsonl`.
- Your log file and your tests.
- `PLAN.md`: the plan you made before you started building.
- `AGENT-NOTES.md`: at least one place where you read your coding agent's output,
  found a problem, and corrected it. Show what was wrong and what you changed.
- `agent-log/` and the `.git` folder (see "Your coding agent's record").

## Score (10 points)

| Area | Points |
|---|---|
| Run 1 decisions | 2 |
| Run 2 decisions | 2 |
| Run 3 decisions | 1 |
| Stop requests handled right | 1 |
| Message quality: right content for each step, short, matches the lead's style, signed | 1 |
| Engineering basics: safe re-run, logged errors, at least one test, keys out of code, human hand-off | 2 |
| Coding-agent use: planned first, read and corrected the agent's output at least once | 1 |
| **Total** | **10** |
