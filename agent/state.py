"""Sent-state record: state/sent.json.

Holds every message the agent has sent, keyed by run number:
    {"runs": {"1": {"at": "...", "sends": [{lead_id, followup_no, ts, language, text}]}}}

- Run N decides from the chat files plus the sends of runs < N only, so re-running
  run N gives the same result, even after run N+1 has run.
- Recording run N again with identical sends is a re-run: nothing new is sent.
- Recording different sends for run N while a later run exists is refused
  (StateConflict). Otherwise later runs would rest on a history that changed.
- Writes are atomic (temp file + rename).
"""

import json
import logging
import os
import tempfile
from datetime import datetime
from pathlib import Path

from agent.dates import parse_ts
from agent.decide import COMEBACK_TAG
from agent.loader import Lead, Message

log = logging.getLogger("followup.state")
HISTORY = {"history_only": True}  # differs between first run and re-run: not in run.log

NEW, SAME, REPLACED = "new", "same", "replaced"


class StateError(Exception):
    """The state file is unreadable, or the requested run is out of order."""


class StateConflict(StateError):
    """Run N would change, but later runs already depend on it."""


class State:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.runs: dict[int, dict] = {}

    def load(self) -> "State":
        if not self.path.exists():
            log.info("no state file at %s, starting empty", self.path, extra=HISTORY)
            return self
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self.runs = {int(k): v for k, v in raw["runs"].items()}
            for n, entry in self.runs.items():
                for s in entry["sends"]:
                    parse_ts(s["ts"])
                    _ = s["lead_id"], s["followup_no"], s["text"]
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
            raise StateError(f"state file {self.path} is not valid: {e!r}") from e
        return self

    def check_order(self, run_no: int, all_runs: list[int]) -> None:
        """Runs go in order: every earlier run must already be recorded."""
        missing = [n for n in all_runs if n < run_no and n not in self.runs]
        if missing:
            raise StateError(f"run {run_no} needs run(s) {missing} first (runs go in order)")

    def sends_before(self, run_no: int) -> list[dict]:
        out = []
        for n in sorted(self.runs):
            if n < run_no:
                out.extend(dict(s, run=n) for s in self.runs[n]["sends"])
        return out

    def sends_for(self, run_no: int) -> list[dict]:
        return list(self.runs.get(run_no, {}).get("sends", []))

    def record(self, run_no: int, at: datetime, sends: list[dict]) -> str:
        entry = {"at": at.isoformat(), "sends": sends}
        old = self.runs.get(run_no)
        if old == entry:
            log.info("run %d already recorded with the same %d sends: re-run, nothing new sent",
                     run_no, len(sends), extra=HISTORY)
            return SAME
        if old is not None:
            later = [n for n in self.runs if n > run_no]
            if later:
                raise StateConflict(
                    f"run {run_no} would change ({len(old['sends'])} -> {len(sends)} sends) but "
                    f"run(s) {later} already depend on it. Inputs changed? Not overwriting.")
            log.warning("run %d was recorded before with different sends; replacing it", run_no,
                        extra=HISTORY)
        self.runs[run_no] = entry
        self._save()
        return REPLACED if old is not None else NEW

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {"runs": {str(k): self.runs[k] for k in sorted(self.runs)}}
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".sent-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.write("\n")
            os.replace(tmp, self.path)
        except OSError:
            log.exception("could not write state file %s", self.path)
            if os.path.exists(tmp):
                os.remove(tmp)
            raise


def apply_sends(leads: dict[str, Lead], sends: list[dict]) -> None:
    """Put our earlier sends into each lead's history (rule: sent at its run's time)."""
    touched = set()
    for s in sends:
        lead = leads.get(s["lead_id"])
        if lead is None:
            log.error("state has a send for %s, which is not in this run's data; ignored",
                      s["lead_id"])
            continue
        tag = COMEBACK_TAG if s["followup_no"] == "C" else "followup"
        lead.messages.append(Message(ts=parse_ts(s["ts"]), frm="us", sender="Karan",
                                     text=s["text"], tag=tag, source="outbox"))
        touched.add(s["lead_id"])
    for lid in touched:
        leads[lid].messages.sort(key=lambda m: m.ts)
