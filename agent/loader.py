"""Load and validate the run list and the lead chat files.

Bad data inside one lead never stops the run: the problem is logged and stored on
that lead (`Lead.problems`), and the decision engine gives that lead to Karan
(HUMAN, rule 8). Only a file that cannot be read or parsed at all raises LoadError.
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from agent.dates import parse_ts

log = logging.getLogger("followup.loader")

VALID_FROM = ("lead", "us")


class LoadError(Exception):
    """A whole input file is missing or unreadable."""


@dataclass
class Message:
    ts: datetime
    frm: str  # "lead" or "us"
    sender: str
    text: str
    tag: str | None = None
    source: str = "chats"  # chats | new_messages | outbox

    @property
    def is_followup(self) -> bool:
        return self.frm == "us" and self.tag == "followup"


@dataclass
class Lead:
    lead_id: str
    name: str = ""
    messages: list[Message] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    def add_problem(self, problem: str) -> None:
        self.problems.append(problem)
        log.error("%s: %s", self.lead_id, problem)


@dataclass
class Run:
    run: int
    at: datetime
    read: list[str]


def read_json(path: Path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError as e:
        raise LoadError(f"file not found: {path}") from e
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise LoadError(f"cannot parse {path}: {e}") from e
    except OSError as e:
        raise LoadError(f"cannot read {path}: {e}") from e


def load_runs(data_dir: Path) -> list[Run]:
    raw = read_json(Path(data_dir) / "run_dates.json")
    runs = []
    try:
        for item in raw["runs"]:
            runs.append(Run(run=int(item["run"]), at=parse_ts(item["at"]),
                            read=list(item.get("read", ["chats.json"]))))
    except (KeyError, TypeError, ValueError) as e:
        raise LoadError(f"run_dates.json is not valid: {e!r}") from e
    return runs


def _parse_message(raw, where: str, source: str) -> tuple[Message | None, str | None]:
    """Return (message, None) or (None, problem)."""
    if not isinstance(raw, dict):
        return None, f"{where}: message is not an object"
    try:
        ts = parse_ts(raw.get("ts"))
    except ValueError as e:
        return None, f"{where}: bad timestamp {raw.get('ts')!r} ({e})"
    frm = raw.get("from")
    if frm not in VALID_FROM:
        return None, f"{where}: 'from' must be lead or us, got {frm!r}"
    text = raw.get("text")
    if not isinstance(text, str) or not text.strip():
        return None, f"{where}: missing or empty text"
    tag = raw.get("tag")
    if tag is not None and not isinstance(tag, str):
        return None, f"{where}: tag is not a string: {tag!r}"
    return Message(ts=ts, frm=frm, sender=str(raw.get("sender", "")), text=text,
                   tag=tag, source=source), None


def _add_message(lead: Lead, raw, where: str, source: str, run_at: datetime) -> None:
    msg, problem = _parse_message(raw, where, source)
    if problem:
        lead.add_problem(problem)
        return
    if msg.ts > run_at:
        log.warning("%s: %s dated %s is after the run time %s, ignored",
                    lead.lead_id, where, msg.ts.isoformat(), run_at.isoformat())
        return
    lead.messages.append(msg)


def _load_chats(path: Path, run_at: datetime, leads: dict[str, Lead]) -> None:
    raw = read_json(path)
    items = raw.get("leads") if isinstance(raw, dict) else None
    if not isinstance(items, list):
        raise LoadError(f"{path.name}: no 'leads' list")
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            lid = f"UNKNOWN-{i + 1}"
            leads[lid] = Lead(lid)
            leads[lid].add_problem(f"{path.name} lead #{i + 1} is not an object")
            continue
        lid = item.get("lead_id")
        if not isinstance(lid, str) or not lid.strip():
            lid = f"UNKNOWN-{i + 1}"
            leads[lid] = Lead(lid, str(item.get("name", "")))
            leads[lid].add_problem(f"{path.name} lead #{i + 1} has no lead_id")
            continue
        if lid in leads:
            leads[lid].add_problem(f"{path.name}: lead_id appears more than once")
            continue
        lead = Lead(lid, str(item.get("name", "")))
        leads[lid] = lead
        msgs = item.get("messages")
        if not isinstance(msgs, list):
            lead.add_problem(f"{path.name}: 'messages' is missing or not a list")
            continue
        for j, m in enumerate(msgs):
            _add_message(lead, m, f"{path.name} message #{j + 1}", "chats", run_at)


def _load_new_messages(path: Path, run_at: datetime, leads: dict[str, Lead]) -> None:
    raw = read_json(path)
    if not isinstance(raw, dict):
        raise LoadError(f"{path.name}: top level is not an object")
    new_ids = set()
    for i, item in enumerate(raw.get("new_leads", []) or []):
        lid = item.get("lead_id") if isinstance(item, dict) else None
        if not isinstance(lid, str) or not lid.strip():
            log.error("%s: new lead #%d has no lead_id, skipped", path.name, i + 1)
            continue
        if lid in leads:
            log.warning("%s: new lead %s already exists, kept the existing one", path.name, lid)
        else:
            leads[lid] = Lead(lid, str(item.get("name", "")))
        new_ids.add(lid)
    msgs = raw.get("messages")
    if not isinstance(msgs, list):
        raise LoadError(f"{path.name}: no 'messages' list")
    for j, m in enumerate(msgs):
        where = f"{path.name} message #{j + 1}"
        lid = m.get("lead_id") if isinstance(m, dict) else None
        if not isinstance(lid, str) or not lid.strip():
            log.error("%s: no lead_id, message skipped", where)
            continue
        if lid not in leads:
            leads[lid] = Lead(lid)
            leads[lid].add_problem(f"{where}: message for a lead that is not in chats.json "
                                   f"or new_leads")
        _add_message(leads[lid], m, where, "new_messages", run_at)


def load_leads(data_dir: Path, run: Run) -> dict[str, Lead]:
    """Read the files listed for this run and return leads keyed by lead_id.

    Messages are sorted by time. Messages dated after the run time are ignored.
    """
    data_dir = Path(data_dir)
    leads: dict[str, Lead] = {}
    for name in run.read:
        path = data_dir / name
        if name == "chats.json":
            _load_chats(path, run.at, leads)
        elif name == "new_messages.json":
            _load_new_messages(path, run.at, leads)
        else:
            raise LoadError(f"run {run.run}: unknown input file {name!r}")
    for lead in leads.values():
        lead.messages.sort(key=lambda m: m.ts)
    log.info("run %d: loaded %d leads from %s", run.run, len(leads), ", ".join(run.read))
    return dict(sorted(leads.items()))
