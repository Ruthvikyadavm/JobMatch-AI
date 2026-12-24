"""Run Streamlit's built-in UI tests without a browser or a live server."""

import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(APP), default_timeout=10).run()
        self.assertFalse(self.app.exception)

    def click(self, label="Analyze Match"):
        next(b for b in self.app.button if b.label == label).click().run()
        self.assertFalse(self.app.exception)

    def metrics(self):
        return [m.value for m in self.app.metric]

    def test_sample(self):
        self.click("Load sample")
        self.click()
        self.assertEqual(self.metrics(), ["62.5%", "8", "5", "3"])
        self.assertIn(self.app.get("progress")[0].proto.value, (62, 63))
        self.assertTrue(any("ATS score" in c.value for c in self.app.caption))

    def test_clear(self):
        self.click("Load sample")
        self.click()
        self.click("Clear and reset")
        self.assertEqual(self.app.text_input[0].value, "")
        self.assertEqual(self.app.text_area[0].value, "")
        self.assertFalse(self.app.get("progress"))
        self.assertEqual(self.metrics(), ["—"] * 4)

    def test_repeated_analysis(self):
        self.click("Load sample")
        for job, expected in [("Python", "100%"), ("Python, Tableau", "50%"), ("Tableau", "0%")]:
            self.app.text_area[0].set_value(job).run()
            self.assertFalse(self.app.get("progress"))
            self.click()
            self.assertEqual(self.metrics()[0], expected)
            self.click()
            self.assertEqual(self.metrics()[0], expected)

    def test_empty_fields(self):
        for skills, job, warnings in [(" ", "\t", 2), ("", "Python", 1), ("SQL", "", 1)]:
            self.app.text_input[0].set_value(skills)
            self.app.text_area[0].set_value(job)
            self.click()
            self.assertEqual(len(self.app.warning), warnings)
            self.assertFalse(self.app.get("progress"))

    def test_no_recognized_skills(self):
        self.app.text_input[0].set_value("unknownskill")
        self.app.text_area[0].set_value("Strong communicator")
        self.click()
        self.assertTrue(self.app.warning)
        self.assertFalse(self.app.get("progress"))
        self.app.text_area[0].set_value("Python")
        self.click()
        self.assertTrue(self.app.warning)
        self.assertEqual(self.metrics()[0], "0%")

    def test_plain_text_inputs(self):
        marker = "<strong>private_example</strong>"
        self.app.text_input[0].set_value("SQL, " + marker)
        self.app.text_area[0].set_value(marker + " SQL")
        self.click()
        self.assertEqual(self.metrics(), ["100%", "1", "1", "0"])
        for element in [*self.app.markdown, *self.app.get("html")]:
            self.assertNotIn("private_example", str(element.proto))

    def test_error_recovery(self):
        self.click("Load sample")
        with patch("utils.skill_matcher.match_skills", side_effect=RuntimeError("internal detail")), \
                patch("logging.exception") as log:
            self.click()
            log.assert_called_once()
            self.assertNotIn("internal detail", self.app.error[0].value)
        self.click()
        self.assertFalse(self.app.error)
        self.assertEqual(self.metrics()[0], "62.5%")
