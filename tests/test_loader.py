import json
import shutil
import tempfile
import unittest
from pathlib import Path

from agent.dates import parse_ts
from agent.loader import LoadError, Run, load_leads, load_runs

DATA = Path(__file__).resolve().parent.parent / "data" / "batch-afternoon"


class TestRealData(unittest.TestCase):
    def setUp(self):
        self.runs = {r.run: r for r in load_runs(DATA)}

    def test_run_dates(self):
        self.assertEqual([1, 2, 3], sorted(self.runs))
        self.assertEqual(self.runs[1].at, parse_ts("2026-02-12T11:00:00+05:30"))
        self.assertEqual(self.runs[1].read, ["chats.json"])
        self.assertIn("new_messages.json", self.runs[2].read)

    def test_run1_has_17_leads_only_l510_broken(self):
        with self.assertLogs("followup.loader", level="ERROR") as cm:
            leads = load_leads(DATA, self.runs[1])
        self.assertEqual(len(leads), 17)
        self.assertNotIn("L-508", leads)
        broken = [lid for lid, lead in leads.items() if lead.problems]
        self.assertEqual(broken, ["L-510"])
        self.assertIn("2026-02-32", leads["L-510"].problems[0])
        self.assertTrue(any("L-510" in line for line in cm.output))
        # other leads are complete
        self.assertEqual(len(leads["L-505"].messages), 5)
        self.assertEqual(sum(m.is_followup for m in leads["L-505"].messages), 3)

    def test_run2_adds_new_lead_and_new_messages(self):
        leads = load_leads(DATA, self.runs[2])
        self.assertEqual(len(leads), 18)
        self.assertEqual(leads["L-508"].name, "Zoya Siddiqui")
        self.assertEqual([m.frm for m in leads["L-508"].messages], ["lead", "us"])
        self.assertEqual(leads["L-518"].messages[-1].text, "band karo ye messages please")
        kunal = leads["L-512"].messages
        self.assertEqual(kunal[-1].ts, parse_ts("2026-02-16T10:20:00+05:30"))
        self.assertEqual(kunal, sorted(kunal, key=lambda m: m.ts))
        self.assertEqual(leads["L-502"].messages[-1].frm, "lead")


class TestBrokenData(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        for name in ("chats.json", "new_messages.json", "run_dates.json"):
            shutil.copy(DATA / name, self.dir / name)
        self.run1 = Run(1, parse_ts("2026-02-12T11:00:00+05:30"), ["chats.json"])
        self.run2 = Run(2, parse_ts("2026-02-16T11:00:00+05:30"),
                        ["chats.json", "new_messages.json"])

    def tearDown(self):
        shutil.rmtree(self.dir)

    def edit(self, name, fn):
        path = self.dir / name
        data = json.loads(path.read_text(encoding="utf-8"))
        fn(data)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_missing_messages_key_only_hits_that_lead(self):  # Part D4
        self.edit("chats.json", lambda d: d["leads"][0].pop("messages"))
        with self.assertLogs("followup.loader", level="ERROR") as cm:
            leads = load_leads(self.dir, self.run1)
        self.assertEqual(len(leads), 17)
        self.assertIn("'messages' is missing", leads["L-501"].problems[0])
        self.assertTrue(any("L-501" in line for line in cm.output))
        self.assertEqual(sorted(lid for lid, l in leads.items() if l.problems),
                         ["L-501", "L-510"])

    def test_bad_from_and_empty_text(self):
        def f(d):
            d["leads"][1]["messages"][0]["from"] = "bot"
            d["leads"][2]["messages"][0]["text"] = ""
        self.edit("chats.json", f)
        leads = load_leads(self.dir, self.run1)
        self.assertTrue(leads["L-502"].problems)
        self.assertTrue(leads["L-503"].problems)

    def test_missing_lead_id_and_duplicate(self):
        def f(d):
            d["leads"][0].pop("lead_id")
            d["leads"].append(dict(d["leads"][1]))
        self.edit("chats.json", f)
        leads = load_leads(self.dir, self.run1)
        self.assertIn("UNKNOWN-1", leads)
        self.assertTrue(leads["UNKNOWN-1"].problems)
        self.assertIn("more than once", leads["L-502"].problems[0])

    def test_message_after_run_time_is_ignored(self):
        def f(d):
            d["leads"][0]["messages"].append({
                "ts": "2026-02-12T12:00:00+05:30", "from": "lead",
                "sender": "Divya Reddy", "text": "future"})
        self.edit("chats.json", f)
        with self.assertLogs("followup.loader", level="WARNING") as cm:
            leads = load_leads(self.dir, self.run1)
        self.assertEqual(len(leads["L-501"].messages), 2)
        self.assertFalse(leads["L-501"].problems)
        self.assertTrue(any("after the run time" in line for line in cm.output))

    def test_new_message_for_unknown_lead(self):
        def f(d):
            d["messages"].append({"lead_id": "L-999", "ts": "2026-02-13T12:00:00+05:30",
                                  "from": "lead", "sender": "X", "text": "hi"})
        self.edit("new_messages.json", f)
        leads = load_leads(self.dir, self.run2)
        self.assertIn("L-999", leads)
        self.assertTrue(leads["L-999"].problems)

    def test_unparseable_file_raises_load_error(self):
        (self.dir / "chats.json").write_text("{ not json", encoding="utf-8")
        with self.assertRaises(LoadError):
            load_leads(self.dir, self.run1)

    def test_missing_file_raises_load_error(self):
        (self.dir / "new_messages.json").unlink()
        with self.assertRaises(LoadError):
            load_leads(self.dir, self.run2)


if __name__ == "__main__":
    unittest.main()
