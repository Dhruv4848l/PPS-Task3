"""Decision engine: one decision per lead for one run time.

Order (followup_rules.md, "if two rules clash, the higher one wins"):
  8 broken data -> HUMAN
  9 stop request anywhere in the chat -> STOP
 10 paid anywhere in the chat -> STOP
 11 lead's last message is unclear -> HUMAN
 12 lead's last message has no reply from us -> HUMAN
 13 lead asked to come back next month -> WAIT C / SEND C
 then the schedule (rules 4-7) and the working-hours check (rule 2).

Our own sends from earlier runs must already be in `lead.messages`
(tag "followup" for follow-ups, tag "comeback" for come-back messages).
"""

from dataclasses import dataclass, field
from datetime import date, datetime

from agent import classify
from agent.dates import add_working_days, first_working_day_of_next_month, is_sendable, \
    next_sendable_date, to_ist
from agent.loader import Lead, Message

SEND, WAIT, STOP, HUMAN = "SEND", "WAIT", "STOP", "HUMAN"
DAYS_AFTER_START = {1: 1, 2: 3, 3: 7}  # rule 5
MAX_FOLLOWUPS = 3  # rule 7
COMEBACK_TAG = "comeback"


@dataclass
class Decision:
    lead_id: str
    action: str
    followup_no: str = ""  # "1", "2", "3", "C" or ""
    next_due: date | None = None
    reason: str = ""
    rule: str = ""
    context: dict = field(default_factory=dict)  # for the message writer


def _fmt(d: date) -> str:
    return f"{d:%a} {d.day} {d:%b}"


def _context(lead: Lead, start: Message | None) -> dict:
    lead_texts = [m.text for m in lead.messages if m.frm == "lead"]
    our_texts = [m.text for m in lead.messages if m.frm == "us" and not m.tag]
    first = (lead.name or "").split()[0] if lead.name else ""
    return {
        "first_name": first,
        "language": classify.detect_language(lead_texts, our_texts),
        "price": classify.find_price(start.text) if start else None,
        "start_text": start.text if start else "",
        "our_texts": [m.text for m in lead.messages if m.frm == "us"],
    }


def _due_date(start: Message, followups: list[Message], number: int, sent_on: date | None = None):
    """Rules 5 and 6. `sent_on` = date the previous follow-up went out (if any)."""
    normal = add_working_days(to_ist(start.ts).date(), DAYS_AFTER_START[number])
    if sent_on is None and followups:
        sent_on = to_ist(followups[-1].ts).date()
    if sent_on is None:
        return normal
    return max(normal, add_working_days(sent_on, 1))


def decide(lead: Lead, run_at: datetime) -> Decision:
    run_at = to_ist(run_at)
    today = run_at.date()
    lid = lead.lead_id
    msgs = lead.messages

    # Rule 8: broken data
    if lead.problems:
        return Decision(lid, HUMAN, reason="Broken data: " + "; ".join(lead.problems), rule="8")
    if not msgs:
        return Decision(lid, HUMAN, reason="Chat has no messages", rule="8")

    lead_msgs = [m for m in msgs if m.frm == "lead"]
    last_lead_i = max((i for i, m in enumerate(msgs) if m.frm == "lead"), default=-1)

    # Rule 9: stop request, anywhere in the chat, forever
    for m in lead_msgs:
        if classify.is_stop_request(m.text):
            return Decision(lid, STOP, rule="9",
                            reason=f'Lead asked us to stop on {_fmt(to_ist(m.ts).date())}: "{m.text}"')

    # Rule 10: paid
    for m in msgs:
        if classify.says_paid(m.text, m.frm):
            return Decision(lid, STOP, rule="10",
                            reason=f'Lead has paid ({_fmt(to_ist(m.ts).date())}: "{m.text}"). '
                                   f'No sales follow-ups')

    last_lead = lead_msgs[-1] if lead_msgs else None

    # Rule 11: unclear what the lead wants
    if last_lead and classify.is_unclear(last_lead.text):
        return Decision(lid, HUMAN, rule="11",
                        reason=f'Unclear if the lead wants us to stop or come back later: '
                               f'"{last_lead.text}". Karan to decide')

    # Rule 12: lead's last message has no reply from us
    if msgs[-1].frm == "lead":
        return Decision(lid, HUMAN, rule="12",
                        reason=f'Lead wrote on {_fmt(to_ist(msgs[-1].ts).date())} and has no reply '
                               f'yet: "{msgs[-1].text}". Karan to reply')

    after_lead = msgs[last_lead_i + 1:]

    # Rule 13: come back next month
    if last_lead and classify.asks_next_month(last_lead.text):
        comebacks = [m for m in after_lead if m.tag == COMEBACK_TAG]
        if not comebacks:
            due = first_working_day_of_next_month(to_ist(last_lead.ts).date())
            ctx = _context(lead, None)
            asked = f'Lead asked to come back next month on {_fmt(to_ist(last_lead.ts).date())}'
            if today < due:
                return Decision(lid, WAIT, "C", due, rule="13", context=ctx,
                                reason=f"{asked}. Come-back message due {_fmt(due)}")
            if not is_sendable(run_at):
                nxt = next_sendable_date(run_at)
                return Decision(lid, WAIT, "C", nxt, rule="2", context=ctx,
                                reason=f"{asked}. Come-back due, but run is outside working hours")
            return Decision(lid, SEND, "C", add_working_days(today, 1), rule="13", context=ctx,
                            reason=f"{asked}. First working day of the month: come-back message")
        # a come-back was sent: it is the new start message (rule 13 -> rule 4)

    # Rule 4: start message = our latest non-follow-up message after the lead's last message
    starts = [i for i, m in enumerate(after_lead) if m.frm == "us" and not m.is_followup]
    if not starts:
        return Decision(lid, HUMAN, rule="4",
                        reason="No start message from us to follow up on. Karan to check")
    start = after_lead[starts[-1]]
    followups = [m for m in after_lead[starts[-1] + 1:] if m.is_followup]
    ctx = _context(lead, start)
    start_day = _fmt(to_ist(start.ts).date())

    # Rule 7: max 3
    if len(followups) >= MAX_FOLLOWUPS:
        return Decision(lid, STOP, rule="7",
                        reason=f"All 3 follow-ups sent after our message of {start_day}, no reply")

    number = len(followups) + 1
    due = _due_date(start, followups, number)
    late = today > due
    if today < due:
        return Decision(lid, WAIT, str(number), due, rule="5", context=ctx,
                        reason=f"Follow-up {number} due {_fmt(due)} "
                               f"({DAYS_AFTER_START[number]} working "
                               f"{'day' if DAYS_AFTER_START[number] == 1 else 'days'} "
                               f"after our message of {start_day})")
    if not is_sendable(run_at):
        nxt = next_sendable_date(run_at)
        return Decision(lid, WAIT, str(number), nxt, rule="2", context=ctx,
                        reason=f"Follow-up {number} is due but the run is outside working hours")

    next_due = None
    if number < MAX_FOLLOWUPS:
        next_due = _due_date(start, followups, number + 1, sent_on=today)
    reason = f"Follow-up {number} due {_fmt(due)}"
    reason += f", sent late today" if late else ", sending today"
    reason += f" (our message of {start_day}, no reply)"
    if number == MAX_FOLLOWUPS:
        reason += ". Last follow-up"
    return Decision(lid, SEND, str(number), next_due, rule="6" if late else "5",
                    context=ctx, reason=reason)


def decide_all(leads: dict[str, Lead], run_at: datetime) -> list[Decision]:
    return [decide(lead, run_at) for _, lead in sorted(leads.items())]
