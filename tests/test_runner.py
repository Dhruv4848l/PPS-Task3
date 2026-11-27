"""Part D4: re-run and state. Each test works in its own temp folder."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from agent.runner import main
from agent.state import State

DATA = Path(__file__).resolve().parent.parent / "data" / "batch-afternoon"


class RunnerTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.data = self.tmp / "data"
        shutil.copytree(DATA, self.data)
        self.out = self.tmp / "out"
        self.state = self.tmp / "state" / "sent.json"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def go(self, n, **kw):
        argv = ["--run", str(n), "--data-dir", str(self.data), "--out-dir", str(self.out),
                "--state", str(self.state)]
        if "at" in kw:
            argv += ["--at", kw["at"]]
        with self.assertLogs("followup", level="INFO") as cm:
            code = main(argv)
        self.logs = cm.output
        return code

    def files(self, n):
        d = self.out / f"run-{n}"
        return ((d / "decisions.csv").read_bytes().decode("utf-8"),
                (d / "outbox.jsonl").read_bytes().decode("utf-8"),
                (d / "run.log").read_bytes().decode("utf-8"))

    def outbox_lines(self, n):
        return self.files(n)[1].splitlines()


class TestReRun(RunnerTestCase):
    def test_run1_twice_adds_no_outbox_lines_and_same_csv(self):
        self.assertEqual(self.go(1), 0)
        first = self.files(1)
        self.assertEqual(len(self.outbox_lines(1)), 6)
        self.assertEqual(self.go(1), 0)
        self.assertEqual(self.files(1), first)  # csv, outbox and run.log byte-identical
        self.assertTrue(any("re-run, nothing new sent" in line for line in self.logs))
        self.assertNotIn("re-run", first[2])
        history = (self.tmp / "logs" / "followup.log").read_text(encoding="utf-8")
        self.assertEqual(history.count("was a first run"), 1)
        self.assertEqual(history.count("was a re-run"), 1)

    def test_run_2_again_after_run_3_is_unchanged(self):
        for n in (1, 2, 3):
            self.assertEqual(self.go(n), 0)
        run2 = self.files(2)
        state_before = self.state.read_text(encoding="utf-8")
        self.assertEqual(self.go(2), 0)
        self.assertEqual(self.files(2), run2)
        self.assertEqual(self.state.read_text(encoding="utf-8"), state_before)

    def test_delete_outputs_keep_state_gives_identical_outputs(self):
        for n in (1, 2, 3):
            self.go(n)
        before = {n: self.files(n) for n in (1, 2, 3)}
        shutil.rmtree(self.out)
        for n in (1, 2, 3):
            self.assertEqual(self.go(n), 0)
            self.assertEqual(self.files(n), before[n])

    def test_sends_counted_at_run_time_and_feed_the_next_run(self):
        self.go(1)
        sends = State(self.state).load().sends_for(1)
        self.assertEqual({s["ts"] for s in sends}, {"2026-02-12T11:00:00+05:30"})
        self.go(2)
        csv2 = self.files(2)[0]
        self.assertIn("L-512,WAIT,1,2026-02-17", csv2)  # run-1 FU2 is in history, reset by reply
        self.assertIn("L-501,SEND,2,2026-02-19", csv2)  # run-1 FU1 counted

    def test_no_lead_gets_two_messages_on_one_date(self):
        for n in (1, 2, 3):
            self.go(n)
        seen = set()
        for n in (1, 2, 3):
            for line in self.outbox_lines(n):
                s = json.loads(line)
                key = (s["lead_id"], s["ts"][:10])
                self.assertNotIn(key, seen)
                seen.add(key)


class TestOrderAndConflicts(RunnerTestCase):
    def test_run2_before_run1_is_refused(self):
        self.assertEqual(self.go(2), 2)
        self.assertFalse((self.out / "run-2" / "decisions.csv").exists())
        self.assertTrue(any("needs run(s) [1] first" in line for line in self.logs))

    def test_changed_input_with_later_runs_is_refused(self):
        self.go(1)
        self.go(2)
        path = self.data / "chats.json"
        d = json.loads(path.read_text(encoding="utf-8"))
        d["leads"][0]["messages"].append({"ts": "2026-02-11T20:00:00+05:30", "from": "lead",
                                          "sender": "Divya Reddy", "text": "ok"})
        path.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.go(1), 3)

    def test_unreadable_chats_file_exits_cleanly(self):
        (self.data / "chats.json").write_text("{ broken", encoding="utf-8")
        self.assertEqual(self.go(1), 1)
        self.assertTrue(any("input problem" in line for line in self.logs))


class TestBadData(RunnerTestCase):
    def test_missing_messages_key_is_human_and_rest_processed(self):  # Part D4
        path = self.data / "chats.json"
        d = json.loads(path.read_text(encoding="utf-8"))
        d["leads"][0].pop("messages")  # L-501
        path.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.go(1), 0)
        rows = self.files(1)[0].splitlines()
        self.assertEqual(len(rows), 18)  # header + 17 leads
        self.assertTrue(rows[1].startswith("L-501,HUMAN,,,Broken data"))
        self.assertTrue(any("L-501" in line and "ERROR" in line for line in self.logs))
        log_file = (self.out / "run-1" / "run.log").read_text(encoding="utf-8")
        self.assertIn("'messages' is missing", log_file)
        self.assertEqual(len(self.outbox_lines(1)), 5)  # L-501's send is gone, others stay


if __name__ == "__main__":
    unittest.main()
