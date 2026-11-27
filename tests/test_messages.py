"""Part D3: every SEND in runs 1-3 has the right content, language and signature."""

import re
import unittest

from agent.decide import Decision
from agent.messages import SIGNATURE, TEMPLATES, MessageError, check_message, write_message
from tests.test_decide import simulate_runs

HINGLISH_LEADS = {"L-504", "L-508", "L-512", "L-514", "L-516", "L-517", "L-518"}
ENGLISH_LEADS = {"L-501", "L-502", "L-509", "L-513"}
D3_PROMISE_GREP = re.compile(r"guarantee|profit|accura|deliver.*(by|in) \d", re.I)
HINGLISH_WORDS = re.compile(r"\b(hai|hain|kar|karein|aap|chaho|baat|kabhi|mahine|kaisa|wala)\b")


def all_sends():
    results = simulate_runs()
    out = []
    for n in (1, 2, 3):
        for lid, d in results[n].items():
            if d.action == "SEND":
                out.append((n, lid, d, write_message(d)))
    return out


class TestEverySend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sends = all_sends()

    def test_count(self):
        self.assertEqual(len(self.sends), 6 + 6 + 8)

    def test_signed_short_no_promises(self):
        for n, lid, d, text in self.sends:
            with self.subTest(run=n, lead=lid):
                self.assertTrue(text.endswith(SIGNATURE))
                self.assertLessEqual(len(text), 300)
                self.assertIsNone(D3_PROMISE_GREP.search(text))
                first = d.context["first_name"]
                self.assertTrue(first and text.startswith(f"Hi {first},"))

    def test_language_matches_lead(self):
        for n, lid, d, text in self.sends:
            with self.subTest(run=n, lead=lid, text=text):
                if lid in HINGLISH_LEADS:
                    self.assertRegex(text, HINGLISH_WORDS)
                else:
                    self.assertIn(lid, ENGLISH_LEADS)
                    self.assertNotRegex(text, HINGLISH_WORDS)

    def test_content_per_step(self):
        for n, lid, d, text in self.sends:
            with self.subTest(run=n, lead=lid, no=d.followup_no):
                low = text.lower()
                if d.followup_no == "1" and d.context["price"]:
                    self.assertIn(d.context["price"], text)
                    self.assertIn("call", low)
                elif d.followup_no == "2":
                    self.assertIn("spec", low)
                    self.assertIn("call", low)
                elif d.followup_no == "3":
                    self.assertTrue("any time" in low or "kabhi bhi" in low)
                elif d.followup_no == "C":
                    self.assertTrue("this month" in low or "is mahine" in low)

    def test_never_repeats_an_earlier_message_to_the_lead(self):
        for n, lid, d, text in self.sends:
            self.assertNotIn(text, d.context["our_texts"])


class TestTemplatesAndGuard(unittest.TestCase):
    def test_every_template_passes_the_guard(self):
        for key, variants in TEMPLATES.items():
            for v in variants:
                with self.subTest(key=key):
                    check_message(f"{v.format(name='Asha', price='₹7,000')} - {SIGNATURE}")

    def test_guard_blocks_promises_and_missing_signature(self):
        for bad in ("Ready in 3 days", "Guaranteed profit", "90% accuracy",
                    "We will deliver by Monday"):
            with self.subTest(bad=bad), self.assertRaises(MessageError):
                check_message(f"Hi, {bad}. - {SIGNATURE}")
        with self.assertRaises(MessageError):
            check_message("Hi there, short note.")
        with self.assertRaises(MessageError):
            check_message("x" * 301 + SIGNATURE)

    def test_second_variant_when_first_already_sent(self):
        ctx = {"first_name": "Ritu", "language": "english", "price": None}
        first = write_message(Decision("L-T", "SEND", "1", context=dict(ctx, our_texts=[])))
        second = write_message(Decision("L-T", "SEND", "1", context=dict(ctx, our_texts=[first])))
        self.assertNotEqual(first, second)
        self.assertTrue(second.endswith(SIGNATURE))

    def test_no_name_falls_back(self):
        d = Decision("L-T", "SEND", "3", context={"first_name": "", "language": "english",
                                                  "our_texts": []})
        self.assertTrue(write_message(d).startswith("Hi there,"))


if __name__ == "__main__":
    unittest.main()
