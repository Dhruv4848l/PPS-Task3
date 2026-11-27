"""One run: load -> add earlier sends -> decide -> write messages -> record -> write outputs.

Exit codes: 0 ok, 1 input file unreadable, 2 run out of order / bad state,
3 state conflict (a re-run would change history that later runs depend on).
"""

import argparse
import csv
import io
import json
import logging
import sys
from dataclasses import replace
from pathlib import Path

from agent.dates import parse_ts
from agent.decide import HUMAN, SEND, decide_all
from agent.loader import LoadError, load_leads, load_runs
from agent.messages import write_message
from agent.state import State, StateConflict, StateError, apply_sends

log = logging.getLogger("followup")

CSV_COLUMNS = ["lead_id", "action", "followup_no", "next_due", "reason", "message"]
ROOT = Path(__file__).resolve().parent.parent


class LFFileHandler(logging.FileHandler):
    """FileHandler that writes \\n line endings on every OS (byte-identical re-runs)."""

    def _open(self):
        return open(self.baseFilename, self.mode, encoding=self.encoding, newline="\n")


class NotHistoryOnly(logging.Filter):
    def filter(self, record):
        return not getattr(record, "history_only", False)


def setup_logging(run_log: Path, history_log: Path) -> list[logging.Handler]:
    """run.log: rewritten each run, no clock times, so a re-run gives the same file.
    history log: appended, with clock times and first-run / re-run lines (git-ignored)."""
    run_log.parent.mkdir(parents=True, exist_ok=True)
    history_log.parent.mkdir(parents=True, exist_ok=True)
    file_h = LFFileHandler(run_log, mode="w", encoding="utf-8")
    file_h.setFormatter(logging.Formatter("%(levelname)-7s %(name)s: %(message)s"))
    file_h.addFilter(NotHistoryOnly())
    hist_h = LFFileHandler(history_log, mode="a", encoding="utf-8")
    hist_h.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s"))
    stream = sys.stderr
    if hasattr(stream, "reconfigure"):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError) as e:  # stream already wrapped by a test runner
            print(f"note: could not switch stderr to UTF-8: {e}", file=sys.stderr)
    console_h = logging.StreamHandler(stream)
    console_h.setFormatter(logging.Formatter("%(levelname)-7s %(message)s"))
    root = logging.getLogger("followup")
    root.setLevel(logging.INFO)
    root.addHandler(file_h)
    root.addHandler(hist_h)
    root.addHandler(console_h)
    return [file_h, hist_h, console_h]


def _shown(path: Path) -> str:
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def decisions_csv(decisions, messages: dict[str, str]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(CSV_COLUMNS)
    for d in decisions:
        w.writerow([d.lead_id, d.action, d.followup_no,
                    d.next_due.isoformat() if d.next_due else "", d.reason,
                    messages.get(d.lead_id, "") if d.action == SEND else ""])
    return buf.getvalue()


def outbox_jsonl(run_no: int, sends: list[dict]) -> str:
    return "".join(json.dumps({"run": run_no, **s}, ensure_ascii=False) + "\n" for s in sends)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")


def run(run_no: int, data_dir: Path, out_dir: Path, state_path: Path, at_text: str | None = None) -> int:
    runs = {r.run: r for r in load_runs(data_dir)}
    if run_no not in runs:
        log.error("run %d is not in run_dates.json (have %s)", run_no, sorted(runs))
        return 2
    run_cfg = runs[run_no]
    if at_text:
        run_cfg = replace(run_cfg, at=parse_ts(at_text))
    at = run_cfg.at
    log.info("=== run %d at %s, data %s", run_no, at.isoformat(), _shown(data_dir))

    state = State(state_path).load()
    state.check_order(run_no, sorted(runs))
    leads = load_leads(data_dir, run_cfg)
    apply_sends(leads, state.sends_before(run_no))
    decisions = decide_all(leads, at)

    messages, sends = {}, []
    for i, d in enumerate(decisions):
        if d.action != SEND:
            continue
        try:
            text = write_message(d)
            if not text or not text.strip():
                raise ValueError("empty message")
        except Exception as e:  # one lead's message must not stop the run
            log.exception("%s: could not write follow-up %s message", d.lead_id, d.followup_no)
            decisions[i] = replace(d, action=HUMAN, followup_no="", next_due=None, rule="msg",
                                   reason=f"Message could not be written ({e}). Karan to send")
            continue
        messages[d.lead_id] = text
        sends.append({"lead_id": d.lead_id, "followup_no": d.followup_no, "ts": at.isoformat(),
                      "language": d.context.get("language", ""), "text": text})

    status = state.record(run_no, at, sends)
    recorded = state.sends_for(run_no)

    for d in decisions:
        log.info("%s %-5s %-1s %-10s %s", d.lead_id, d.action, d.followup_no,
                 d.next_due.isoformat() if d.next_due else "", d.reason)
    run_out = out_dir / f"run-{run_no}"
    write_text(run_out / "decisions.csv", decisions_csv(decisions, messages))
    write_text(run_out / "outbox.jsonl", outbox_jsonl(run_no, recorded))

    counts = {a: sum(d.action == a for d in decisions) for a in ("SEND", "WAIT", "STOP", "HUMAN")}
    log.info("run %d done: %s. Outbox has %d messages.", run_no, counts, len(recorded))
    log.info("run %d was a %s: %d new messages sent this time.", run_no,
             "re-run" if status == "same" else "first run",
             0 if status == "same" else len(recorded), extra={"history_only": True})
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Kestrel Code Labs follow-up agent")
    p.add_argument("--run", type=int, required=True, help="run number from run_dates.json")
    p.add_argument("--at", help="override the run time, e.g. 2026-02-12T11:00:00+05:30")
    p.add_argument("--data-dir", type=Path, default=ROOT / "data" / "batch-afternoon")
    p.add_argument("--out-dir", type=Path, default=ROOT / "out")
    p.add_argument("--state", type=Path, default=ROOT / "state" / "sent.json")
    p.add_argument("--history-log", type=Path, default=None,
                   help="append-only log with clock times (default: logs/followup.log)")
    args = p.parse_args(argv)

    handlers = setup_logging(args.out_dir / f"run-{args.run}" / "run.log",
                             args.history_log or args.out_dir.parent / "logs" / "followup.log")
    try:
        return run(args.run, args.data_dir, args.out_dir, args.state, args.at)
    except LoadError as e:
        log.error("input problem, run stopped: %s", e)
        return 1
    except StateConflict as e:
        log.error("%s", e)
        return 3
    except StateError as e:
        log.error("%s", e)
        return 2
    except ValueError as e:
        log.error("bad argument: %s", e)
        return 2
    finally:
        root = logging.getLogger("followup")
        for h in handlers:
            root.removeHandler(h)
            h.close()
