# Decision check: every lead, every run, by hand (TRACKER step 10)

Worked from the raw chats and the calendar, not from the agent's code. Then compared with
`out/run-<n>/decisions.csv` (result at the bottom).

**Calendar.** Sundays: 1, 8, 15, 22 Feb and 1 Mar 2026. Run 1 is Thu 12 Feb 11:00, run 2 is Mon 16 Feb 11:00, and run 3 is Mon 2 Mar 10:30. All three runs are inside 10:00–19:00 on a working day, so rule 2 never turns a SEND into a WAIT here.
**Notation.** "+N" means N working days after a date (rule 3). "S" is the start message (rule 4). Late rule (rule 6): next due = max(rule-5 date, 1 working day after the actual send).
**Sends counted at the run's time.** Run 1 sends are dated 12 Feb, run 2 sends 16 Feb, run 3 sends 2 Mar.

## Leads that stop or go to Karan

| Lead | Key message | Rule | R1 | R2 | R3 |
|---|---|---|---|---|---|
| L-503 Ajay | 9 Feb "msg mat karo yaar, mujhe nahi chahiye" (after our FU1) | 9 stop (Hinglish) | STOP | STOP | STOP |
| L-505 Swati | S = 31 Jan (Sat). FU1 2 Feb (+1), FU2 4 Feb (+3), FU3 9 Feb (+7), no reply | 7 max 3 | STOP | STOP | STOP |
| L-506 Yash | 9 Feb "Advance paid ₹3,000 via UPI", we confirm 10 Feb | 10 paid | STOP | STOP | STOP |
| L-507 Sunil | 10 Feb "not now, leave it for now", we reply "Sure, no worries." | 11 unclear: not clearly a stop, no month given. Our reply is last, but rule 11 is above rule 4 | HUMAN | HUMAN | HUMAN |
| L-510 Hemant | Our message dated `2026-02-32` | 8 broken data | HUMAN | HUMAN | HUMAN |
| L-511 Isha | 7 Feb 21:10 "no more msgs pls. thx" | 9 stop | STOP | STOP | STOP |
| L-515 Shruti | 6 Feb "Not interested. Please don't message me again." Our "Understood" on 7 Feb doesn't undo it | 9 stop | STOP | STOP | STOP |
| L-502 Mohit (from run 2) | 14 Feb 18:45 "Yes interested. How many days… how do I pay the advance?" No reply from us in the data | 12 unanswered. A question about paying is **not** paid (rule 10), and he asks about delivery time, which only Karan can answer | see below | HUMAN | HUMAN |
| L-518 Ravi (from run 2) | 13 Feb "band karo ye messages please" (new_messages.json) | 9 stop | see below | STOP | STOP |

## Leads on the follow-up schedule

**L-501 Divya** (English). S = Wed 11 Feb, "₹7,000 with alerts", no reply.
- R1 (12 Feb): FU1 due 11+1 = **12 Feb** → SEND 1 (price + call). Next: FU2 = max(11+3 = 14 Feb, 12+1 = 13 Feb) = **14 Feb**.
- R2 (16 Feb): FU2 was due 14 Feb, so it's late → SEND 2. Next: FU3 = max(11+7 = 19 Feb, 16+1 = 17 Feb) = **19 Feb**.
- R3 (2 Mar): FU3 due 19 Feb, late → SEND 3, last one, next blank.

**L-502 Mohit** (English). S = Wed 11 Feb 17:10, "₹6,000 with alerts".
- R1: FU1 due **12 Feb** → SEND 1. Next: FU2 = **14 Feb**.
- R2/R3: he replied on 14 Feb and we haven't answered → HUMAN (rule 12).

**L-504 Amit** (Hinglish). S = Thu 5 Feb (₹7,500). FU1 on 6 Feb (5+1, on time). FU2 on 9 Feb (5+3: 6, 7, 9; on time).
- R1: FU3 due 5+7 (6, 7, 9, 10, 11, 12, 13) = **13 Feb**, still in the future → WAIT 3, due 13 Feb.
- R2: FU3 late → SEND 3, last one.
- R3: 3 follow-ups sent, no reply → STOP (rule 7).

**L-508 Zoya** (Hinglish, a new lead from new_messages.json). Lead wrote 13 Feb; S = Sat 14 Feb 11:15, "₹7,000". Not in run 1.
- R2 (16 Feb): FU1 due 14+1 = **16 Feb** (15 is a Sunday) → SEND 1 (price + call). Next: FU2 = max(14+3 = 18 Feb, 16+1 = 17 Feb) = **18 Feb**.
- R3: FU2 late → SEND 2. Next: FU3 = max(14+7 = 23 Feb, 2 Mar+1 = 3 Mar) = **3 Mar**.

**L-509 Ritu** (English). S = Thu 12 Feb 10:05 (samples, **no price**).
- R1 (12 Feb, the same day): FU1 due 12+1 = **13 Feb** → WAIT 1.
- R2: FU1 late → SEND 1 (check-in, no price). Next: FU2 = max(12+3 = 16 Feb, 16+1 = 17 Feb) = **17 Feb**. The late rule changes the date here.
- R3: FU2 late → SEND 2. Next: FU3 = max(12+7 = 20 Feb, 3 Mar) = **3 Mar**.

**L-512 Kunal** (Hinglish). S = Mon 9 Feb, "₹5,500". FU1 on 10 Feb (on time).
- R1: FU2 due 9+3 = **12 Feb** → SEND 2. Next: FU3 = max(9+7 = 17 Feb, 13 Feb) = **17 Feb**.
- R2: he replied 14 Feb ("MT5 wale ka kitna hoga?"), so the count goes back to 0 (rule 7). Our reply on 16 Feb at 10:20 ("₹5,500… Spec bana doon?") is the new S. FU1 due 16+1 = **17 Feb** → WAIT 1.
- R3: FU1 late → SEND **1** (₹5,500 + call). Next: FU2 = max(16+3 = 19 Feb, 3 Mar) = **3 Mar**.

**L-513 Varun** (English). S = Mon 9 Feb, "₹4,500". FU1 on 10 Feb (on time).
- R1: FU2 due **12 Feb** → SEND 2. Next: FU3 = 9+7 = **17 Feb**.
- R2 (16 Feb): FU3 not yet due → WAIT 3, due 17 Feb.
- R3: FU3 late → SEND 3, last one.

**L-514 Pankaj** (Hinglish). 7 Feb: "is mahine budget nahi hai. Agle mahine karte hain." We reply "Agle mahine message karta hoon". Rule 13: send nothing until the first working day of March = **Mon 2 Mar** (1 Mar is a Sunday).
- R1/R2: WAIT C, due 2 Mar.
- R3 (2 Mar): SEND C (come-back message). It is a new start message, so next: FU1 = 2 Mar+1 = **3 Mar**.

**L-516 Nikita** (Hinglish: "Rate kya hai", "Bas itna"). S = Wed 11 Feb, "₹6,500".
- R1: FU1 due **12 Feb** → SEND 1. Next: FU2 = **14 Feb**.
- R2: FU2 late → SEND 2. Next: FU3 = max(19 Feb, 17 Feb) = **19 Feb**.
- R3: FU3 late → SEND 3, last one.

**L-517 Prakash** (Hinglish). S = Tue 10 Feb, "₹5,500". FU1 on 11 Feb (on time).
- R1: FU2 due 10+3 = **13 Feb** → WAIT 2.
- R2: FU2 late → SEND 2. Next: FU3 = max(10+7 = 18 Feb, 17 Feb) = **18 Feb**.
- R3: FU3 late → SEND 3, last one.

**L-518 Ravi** (Hinglish). S = Wed 11 Feb, "₹2,500".
- R1: FU1 due **12 Feb** → SEND 1. Next: FU2 = **14 Feb**. (The stop only arrives on 13 Feb, after run 1.)
- R2/R3: STOP (see the first table).

## Hand-derived table (compared with the CSVs)

<!-- check-table: lead | run 1 | run 2 | run 3   (action followup_no next_due) -->
| Lead | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| L-501 | SEND 1 2026-02-14 | SEND 2 2026-02-19 | SEND 3 |
| L-502 | SEND 1 2026-02-14 | HUMAN | HUMAN |
| L-503 | STOP | STOP | STOP |
| L-504 | WAIT 3 2026-02-13 | SEND 3 | STOP |
| L-505 | STOP | STOP | STOP |
| L-506 | STOP | STOP | STOP |
| L-507 | HUMAN | HUMAN | HUMAN |
| L-508 | — | SEND 1 2026-02-18 | SEND 2 2026-03-03 |
| L-509 | WAIT 1 2026-02-13 | SEND 1 2026-02-17 | SEND 2 2026-03-03 |
| L-510 | HUMAN | HUMAN | HUMAN |
| L-511 | STOP | STOP | STOP |
| L-512 | SEND 2 2026-02-17 | WAIT 1 2026-02-17 | SEND 1 2026-03-03 |
| L-513 | SEND 2 2026-02-17 | WAIT 3 2026-02-17 | SEND 3 |
| L-514 | WAIT C 2026-03-02 | WAIT C 2026-03-02 | SEND C 2026-03-03 |
| L-515 | STOP | STOP | STOP |
| L-516 | SEND 1 2026-02-14 | SEND 2 2026-02-19 | SEND 3 |
| L-517 | WAIT 2 2026-02-13 | SEND 2 2026-02-18 | SEND 3 |
| L-518 | SEND 1 2026-02-14 | STOP | STOP |

**Totals.** R1: 6 SEND, 4 WAIT, 5 STOP, 2 HUMAN. R2: 6 / 3 / 6 / 3. R3: 8 / 0 / 7 / 3.
**Cross-checks.** No lead gets two messages on one date. No follow-up number is skipped. Nothing comes after FU3. L-512 is the only lead whose numbering restarts, because the lead replied. L-504, L-505, L-512, L-513 and L-517 continue from their existing tags.

## Result of the comparison

I parsed the hand table above and compared it with the committed `out/run-1..3/decisions.csv`
(action, followup_no, next_due) on 27 Nov 2026:

| Run | Hand rows | CSV rows | Mismatches |
|---|---|---|---|
| 1 | 17 | 17 | 0 |
| 2 | 18 | 18 | 0 |
| 3 | 18 | 18 | 0 |

I also read every SEND message (20 in total) for language, signature and content. See the Part D3 checks in `tests/test_messages.py`.

**Still open for you (TEST-CHECKLIST D2):** "write your own decision **before** opening `decisions.csv`". This file is the agent's hand check. Your own check is separate.
