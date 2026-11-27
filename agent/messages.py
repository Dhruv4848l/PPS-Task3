"""Message writer. PLACEHOLDER until step 8 (templates)."""

from agent.decide import Decision

SIGNATURE = "Karan, Kestrel Code Labs"


def write_message(d: Decision) -> str:
    return f"[placeholder: follow-up {d.followup_no}, {d.context.get('language')}] - {SIGNATURE}"
