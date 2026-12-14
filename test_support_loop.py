import json
import sqlite3
import unittest
from support_loop import FIXTURES, evaluate, run

class TestLoop(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.event = json.loads(FIXTURES.read_text())[0]["event"]

    def tearDown(self):
        self.db.close()

    def test_evals(self):
        for row in evaluate():
            with self.subTest(case=row["case"]):
                self.assertTrue(row["pass"], row)

    def test_replay_does_not_call_provider(self):
        run(self.db, self.event)
        def unexpected(*_):
            self.fail("duplicate must not invoke model")
        self.assertTrue(run(self.db, self.event, unexpected)["replayed"])

    def test_reused_id_with_other_data_rejected(self):
        run(self.db, self.event)
        with self.assertRaises(ValueError):
            run(self.db, dict(self.event, body="Changed content"))

    def test_timeout_escalates(self):
        def timeout(*_):
            raise TimeoutError
        result = run(self.db, self.event, timeout)
        self.assertEqual(result["state"], "human_review")
        self.assertEqual(result["trace"], ["provider_timeout"] * 2)

    def test_incident_skips_inference(self):
        def unexpected(*_):
            self.fail("known incident must not invoke model")
        result = run(self.db, dict(self.event, category_hint="incident"), unexpected)
        self.assertNotIn("draft", result)
        self.assertEqual(result["state"], "human_review")

