import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from parse_deadline import parse_deadline
sys.path.pop(0)

SOURCE = "https://employer.example/vi/jobs/sample"


class ParseDeadlineTests(unittest.TestCase):
    def test_vietnamese_explicit_deadline_round_trips(self):
        text = "Hạn chót lúc 17h00 ngày 27/11/2026 (GMT+7). Có thể đóng sớm."
        self.assertEqual({
            "deadline": {"original_text": text, "source_url": SOURCE, "date": "2026-11-27", "time": "17:00",
                         "timezone": "Asia/Ho_Chi_Minh", "rolling_or_early_close": True},
            "issues": [],
        }, parse_deadline(text, SOURCE))

    def test_vietnamese_date_with_punctuation_and_date_only(self):
        for text in ("Hạn nộp ngày 27 tháng 11 năm 2026.", "Hạn nộp 27/11/2026."):
            with self.subTest(text=text):
                result = parse_deadline(text, SOURCE, "Asia/Ho_Chi_Minh")
                self.assertEqual("2026-11-27", result["deadline"]["date"])
                self.assertIsNone(result["deadline"]["time"])
                self.assertIsNone(result["deadline"]["rolling_or_early_close"])
                self.assertFalse(result["issues"])

    def test_vietnamese_spelled_out_time_is_distinguished_from_a_countdown(self):
        for text in ("Hạn nộp lúc 17 giờ 30 ngày 27 tháng 11 năm 2026 (giờ Việt Nam).",
                     "17 giờ 30 phút ngày 27 tháng 11 năm 2026 (ICT)"):
            with self.subTest(text=text):
                self.assertEqual("17:30", parse_deadline(text, SOURCE)["deadline"]["time"])
        relative = parse_deadline("Còn 17 giờ 30 phút, giờ Việt Nam", SOURCE)
        self.assertIsNone(relative["deadline"]["time"])
        self.assertIn("date_not_explicit", relative["issues"])

    def test_notices_without_a_full_date_keep_it_unresolved(self):
        for text in ("Còn 3 ngày", "Hạn 27/11", "Cho đến khi tuyển đủ"):
            with self.subTest(text=text):
                result = parse_deadline(text, SOURCE)
                self.assertIsNone(result["deadline"]["date"])
                self.assertIsNone(result["deadline"]["timezone"])
                self.assertIn("date_not_explicit", result["issues"])
        self.assertTrue(parse_deadline(text, SOURCE)["deadline"]["rolling_or_early_close"])

    def test_conflicting_dates_times_and_zones_are_not_picked(self):
        result = parse_deadline("27/11/2026, 17:00-18:00 UTC hoặc 29/11/2026 giờ Việt Nam", SOURCE)
        self.assertIsNone(result["deadline"]["date"])
        self.assertIsNone(result["deadline"]["time"])
        self.assertIsNone(result["deadline"]["timezone"])
        self.assertEqual({"multiple_date_values", "multiple_time_values", "multiple_timezone_values"},
                         set(result["issues"]))

    def test_invalid_calendar_numbers_and_offsets_are_reported(self):
        result = parse_deadline("31/02/2026 lúc 24:15 GMT+25:00", SOURCE)
        self.assertEqual({"invalid_date", "invalid_time", "invalid_timezone"}, set(result["issues"]))
        self.assertIsNone(result["deadline"]["timezone"])
        self.assertIsNone(parse_deadline("21:00 GMT+7:5 27/11/2026", SOURCE)["deadline"]["timezone"])

    def test_iso_offset_and_clock_formats(self):
        iso = parse_deadline("Closes 2026-11-27T18:32:14+08:30", SOURCE)
        self.assertEqual("2026-11-27", iso["deadline"]["date"])
        self.assertEqual("18:32:14", iso["deadline"]["time"])
        self.assertEqual("+08:30", iso["deadline"]["timezone"])
        for excerpt, expected in (("11:59 pm 27/11/2026", "23:59"), ("12:00 AM 27/11/2026", "00:00"),
                                  ("17h 27/11/2026", "17:00"), ("17h 30 (27/11/2026)", "17:30")):
            with self.subTest(excerpt=excerpt):
                self.assertEqual(expected, parse_deadline(excerpt, SOURCE)["deadline"]["time"])

    def test_zone_from_another_source_must_not_override_an_explicit_conflict(self):
        result = parse_deadline("Hạn 27/11/2026 lúc 18:00 UTC", SOURCE, "Asia/Ho_Chi_Minh")
        self.assertIn("multiple_timezone_values", result["issues"])
        self.assertIsNone(result["deadline"]["timezone"])

    def test_cli_validates_source_and_keeps_unicode(self):
        result = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "parse_deadline.py"),
                                 "Hạn 27/11/2026, giờ Việt Nam", "--source-url", SOURCE],
                                capture_output=True, encoding="utf-8", check=True)
        self.assertEqual("Hạn 27/11/2026, giờ Việt Nam", json.loads(result.stdout)["deadline"]["original_text"])
        invalid = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "parse_deadline.py"),
                                  "Hạn 27/11/2026", "--source-url", "file:///etc/passwd"],
                                 capture_output=True, encoding="utf-8")
        self.assertEqual(2, invalid.returncode)
        self.assertFalse(invalid.stdout)


if __name__ == "__main__":
    unittest.main()
