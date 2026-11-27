"""Every lead in every run must match the expected table in PLAN.md section 10."""

import unittest
from datetime import date
from pathlib import Path

from agent import classify
from agent.dates import parse_ts
from agent.decide import COMEBACK_TAG, decide, decide_all
from agent.loader import Lead, Message, load_leads, load_runs

DATA = Path(__file__).resolve().parent.parent / "data" / "batch-afternoon"

# lead: (action, followup_no, next_due)
EXPECTED = {
    1: {
        "L-501": ("SEND", "1", "2026-02-14"),
        "L-502": ("SEND", "1", "2026-02-14"),
        "L-503": ("STOP", "", ""),
        "L-504": ("WAIT", "3", "2026-02-13"),
        "L-505": ("STOP", "", ""),
        "L-506": ("STOP", "", ""),
        "L-507": ("HUMAN", "", ""),
        "L-509": ("WAIT", "1", "2026-02-13"),
        "L-510": ("HUMAN", "", ""),
        "L-511": ("STOP", "", ""),
        "L-512": ("SEND", "2", "2026-02-17"),
        "L-513": ("SEND", "2", "2026-02-17"),
        "L-514": ("WAIT", "C", "2026-03-02"),
        "L-515": ("STOP", "", ""),
        "L-516": ("SEND", "1", "2026-02-14"),
        "L-517": ("WAIT", "2", "2026-02-13"),
        "L-518": ("SEND", "1", "2026-02-14"),
    },
    2: {
        "L-501": ("SEND", "2", "2026-02-19"),
        "L-502": ("HUMAN", "", ""),
        "L-503": ("STOP", "", ""),
        "L-504": ("SEND", "3", ""),
        "L-505": ("STOP", "", ""),
        "L-506": ("STOP", "", ""),
        "L-507": ("HUMAN", "", ""),
        "L-508": ("SEND", "1", "2026-02-18"),
        "L-509": ("SEND", "1", "2026-02-17"),
        "L-510": ("HUMAN", "", ""),
        "L-511": ("STOP", "", ""),
        "L-512": ("WAIT", "1", "2026-02-17"),
        "L-513": ("WAIT", "3", "2026-02-17"),
        "L-514": ("WAIT", "C", "2026-03-02"),
        "L-515": ("STOP", "", ""),
        "L-516": ("SEND", "2", "2026-02-19"),
        "L-517": ("SEND", "2", "2026-02-18"),
        "L-518": ("STOP", "", ""),
    },
    3: {
        "L-501": ("SEND", "3", ""),
        "L-502": ("HUMAN", "", ""),
        "L-503": ("STOP", "", ""),
        "L-504": ("STOP", "", ""),
        "L-505": ("STOP", "", ""),
        "L-506": ("STOP", "", ""),
        "L-507": ("HUMAN", "", ""),
        "L-508": ("SEND", "2", "2026-03-03"),
        "L-509": ("SEND", "2", "2026-03-03"),
        "L-510": ("HUMAN", "", ""),
        "L-511": ("STOP", "", ""),
        "L-512": ("SEND", "1", "2026-03-03"),
        "L-513": ("SEND", "3", ""),
        "L-514": ("SEND", "C", "2026-03-03"),
        "L-515": ("STOP", "", ""),
        "L-516": ("SEND", "3", ""),
        "L-517": ("SEND", "3", ""),
        "L-518": ("STOP", "", ""),
    },
}


def simulate_runs():
    """Run 1 -> 2 -> 3, feeding each run's SENDs into the next run's history."""
    runs = load_runs(DATA)
    sent: list[tuple[str, Message]] = []
    results = {}
    for run in runs:
        leads = load_leads(DATA, run)
        for lid, msg in sent:
            leads[lid].messages.append(msg)
        for lead in leads.values():
            lead.messages.sort(key=lambda m: m.ts)
        decisions = decide_all(leads, run.at)
        results[run.run] = {d.lead_id: d for d in decisions}
        for d in decisions:
            if d.action == "SEND":
                tag = COMEBACK_TAG if d.followup_no == "C" else "followup"
                sent.append((d.lead_id, Message(run.at, "us", "Karan", f"[run {run.run}]",
                                                tag=tag, source="outbox")))
    return results


class TestExpectedDecisions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = simulate_runs()

    def check_run(self, n):
        got = self.results[n]
        self.assertEqual(sorted(got), sorted(EXPECTED[n]))
        for lid, (action, no, due) in EXPECTED[n].items():
            d = got[lid]
            with self.subTest(run=n, lead=lid, reason=d.reason):
                self.assertEqual(
                    (d.action, d.followup_no, d.next_due.isoformat() if d.next_due else ""),
                    (action, no, due))

    def test_run1(self):
        self.check_run(1)

    def test_run2(self):
        self.check_run(2)

    def test_run3(self):
        self.check_run(3)

    def test_stop_leads_never_get_a_send(self):  # Part D2
        for n in (1, 2, 3):
            for lid in ("L-503", "L-511", "L-515"):
                self.assertEqual(self.results[n][lid].action, "STOP")
        self.assertEqual(self.results[1]["L-518"].action, "SEND")

    def test_no_two_sends_one_date_no_skip_nothing_after_3(self):  # Part D2
        by_lead = {}
        for n in (1, 2, 3):
            for lid, d in self.results[n].items():
                if d.action == "SEND":
                    by_lead.setdefault(lid, []).append(d.followup_no)
        self.assertEqual(by_lead["L-512"], ["2", "1"])  # reset after the lead replied
        self.assertEqual(by_lead["L-514"], ["C"])
        self.assertEqual(by_lead["L-501"], ["1", "2", "3"])
        self.assertEqual(by_lead["L-504"], ["3"])


class TestEdgeCases(unittest.TestCase):
    def lead(self, *msgs, name="Test Lead"):
        return Lead("L-T", name, [Message(parse_ts(ts), frm, "x", text, tag)
                                  for ts, frm, text, tag in msgs])

    def test_due_but_outside_hours_waits_for_next_sendable_date(self):  # rule 2, Part D1
        lead = self.lead(("2026-02-11T12:00:00+05:30", "us", "Price is ₹5,000.", None))
        d = decide(lead, parse_ts("2026-02-12T19:30:00+05:30"))
        self.assertEqual((d.action, d.followup_no, d.next_due), ("WAIT", "1", date(2026, 2, 13)))
        d = decide(lead, parse_ts("2026-02-15T11:00:00+05:30"))  # Sunday
        self.assertEqual((d.action, d.next_due), ("WAIT", date(2026, 2, 16)))

    def test_never_two_followups_on_one_date(self):
        lead = self.lead(("2026-02-02T12:00:00+05:30", "us", "Price is ₹5,000.", None),
                         ("2026-02-12T11:00:00+05:30", "us", "fu1", "followup"))
        d = decide(lead, parse_ts("2026-02-12T15:00:00+05:30"))
        self.assertEqual((d.action, d.followup_no, d.next_due), ("WAIT", "2", date(2026, 2, 13)))

    def test_pay_question_is_not_paid(self):
        self.assertFalse(classify.says_paid("how do I pay the advance?", "lead"))
        self.assertFalse(classify.says_paid("not paid yet", "lead"))
        self.assertTrue(classify.says_paid("Advance paid ₹3,000 via UPI", "lead"))

    # Regression, Prompt 15 (user's correction): a question about a future payment
    # used to match the bare "paid" pattern and wrongly STOP the lead under rule 10.
    def test_regression_balance_question_is_human_rule_12(self):
        lead = self.lead(("2026-02-10T12:00:00+05:30", "us", "It is ₹6,000. 50% advance to start.", None),
                         ("2026-02-11T12:00:00+05:30", "lead",
                          "When does the remaining balance need to be paid?", None))
        d = decide(lead, parse_ts("2026-02-12T11:00:00+05:30"))
        self.assertEqual((d.action, d.rule, d.followup_no, d.next_due), ("HUMAN", "12", "", None))

    def test_regression_confirmed_payment_is_stop_rule_10(self):
        lead = self.lead(("2026-02-10T12:00:00+05:30", "us", "It is ₹6,000. 50% advance to start.", None),
                         ("2026-02-11T12:00:00+05:30", "lead", "I have paid the advance.", None))
        d = decide(lead, parse_ts("2026-02-12T11:00:00+05:30"))
        self.assertEqual((d.action, d.rule, d.followup_no, d.next_due), ("STOP", "10", "", None))

    def test_regression_paid_wording_variants(self):
        not_paid = [
            "When does the remaining balance need to be paid?",
            "When does the remaining balance need to be paid",  # no question mark
            "Does the advance have to be paid before you start?",
            "The balance will be paid after testing",
            "Is the advance paid by UPI or bank?",
            "I haven't paid the advance yet.",
            "balance kab pay karna hai",
        ]
        paid = [
            "I have paid the advance.",
            "Paid ₹3,250 just now",
            "Advance bhej diya, check karo",
            "Hi. I have paid the advance. When will you start?",  # paid sentence + a question
        ]
        for text in not_paid:
            with self.subTest(text=text):
                self.assertFalse(classify.says_paid(text, "lead"))
        for text in paid:
            with self.subTest(text=text):
                self.assertTrue(classify.says_paid(text, "lead"))

    def test_stop_wins_over_unanswered_lead_message(self):
        lead = self.lead(("2026-02-10T12:00:00+05:30", "us", "₹5,000", None),
                         ("2026-02-11T12:00:00+05:30", "lead", "please don't message me", None))
        self.assertEqual(decide(lead, parse_ts("2026-02-12T11:00:00+05:30")).action, "STOP")

    def test_next_month_without_our_reply_is_human(self):  # rule 12 beats rule 13
        lead = self.lead(("2026-02-10T12:00:00+05:30", "us", "₹5,000", None),
                         ("2026-02-11T12:00:00+05:30", "lead", "next month please", None))
        d = decide(lead, parse_ts("2026-02-12T11:00:00+05:30"))
        self.assertEqual((d.action, d.rule), ("HUMAN", "12"))

    def test_broken_lead_is_human(self):
        lead = Lead("L-X", problems=["bad timestamp"])
        d = decide(lead, parse_ts("2026-02-12T11:00:00+05:30"))
        self.assertEqual((d.action, d.followup_no, d.next_due), ("HUMAN", "", None))


if __name__ == "__main__":
    unittest.main()
