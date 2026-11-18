import importlib.util
import io
import json
from contextlib import redirect_stderr, redirect_stdout
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "discover_jobs.py"
spec = importlib.util.spec_from_file_location("discover_jobs", SCRIPT)
discovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(discovery)


def lever_post(identifier, location, *, country=None, secondary=None, apply_url=None):
    listing = f"https://jobs.lever.co/demo/{identifier}"
    return {
        "id": identifier,
        "text": "Thực tập sinh Kiểm thử",
        "categories": {"location": location, "allLocations": secondary, "commitment": "Internship"},
        "country": country,
        "workplaceType": "hybrid",
        "hostedUrl": listing,
        "applyUrl": apply_url if apply_url is not None else f"{listing}/apply",
    }


def greenhouse_post(identifier, location, **overrides):
    return {
        "id": identifier,
        "title": "Kỹ sư dữ liệu",
        "location": {"name": location},
        "absolute_url": f"https://careers.example.com/jobs/{identifier}",
        "internal_job_id": identifier,
        "requisition_id": "VN-42",
        "application_deadline": "2026-12-01T17:00:00+07:00",
        "language": "vi",
        **overrides,
    }


def ashby_post(identifier, **overrides):
    listing = f"https://jobs.ashbyhq.com/demo/{identifier}"
    return {
        "title": "Kỹ sư ứng dụng",
        "location": "Remote",
        "jobUrl": listing,
        "applyUrl": f"{listing}/application",
        "isListed": True,
        "publishedAt": "2026-10-30T09:00:00Z",
        "workplaceType": "Hybrid",
        "employmentType": "FullTime",
        **overrides,
    }


class DiscoverJobsTests(unittest.TestCase):
    def test_vietnamese_help_survives_a_legacy_piped_console_encoding(self):
        for script in (SCRIPT, SCRIPT.with_name("parse_deadline.py")):
            with self.subTest(script=script.name):
                result = subprocess.run([sys.executable, "-X", "utf8=0", str(script), "--help"],
                                        env=dict(os.environ, PYTHONIOENCODING="cp1252"),
                                        capture_output=True)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertIn(b"--help", result.stdout)

    def test_greenhouse_keeps_source_evidence_and_discards_unusable_or_duplicate_posts(self):
        first = greenhouse_post(11, "Đà Nẵng; Singapore")
        records = {"jobs": [first, first, greenhouse_post(22, "London"), None,
                            greenhouse_post(33, "Bình Dương", absolute_url="javascript:alert(1)")]}
        with patch.object(discovery, "fetch_json", return_value=records) as fetch:
            result = discovery.discover("greenhouse", "demo_1", "Công ty Mẫu", [], "ky su du lieu", 10)
        fetch.assert_called_once_with("https://boards-api.greenhouse.io/v1/boards/demo_1/jobs")
        self.assertEqual(1, result["matched_postings"])
        self.assertEqual(2, result["unusable_postings"])
        self.assertEqual(5, result["board_postings"])
        job, = result["jobs"]
        self.assertEqual(["Đà Nẵng; Singapore"], job["locations"])
        self.assertEqual("Đà Nẵng; Singapore", job["location_match"]["value"])
        self.assertEqual("Công ty Mẫu", job["employer"])
        self.assertEqual("11", job["source_posting_id"])
        self.assertEqual("VN-42", job["requisition_id"])
        self.assertEqual("vi", job["posting_language"])
        self.assertEqual("2026-12-01T17:00:00+07:00", job["deadline_source_text"])
        self.assertEqual("unverified", job["live_state"])
        self.assertEqual(result["checked_at"], job["checked_at"])

    def test_greenhouse_marks_explicit_prospect(self):
        records = {"jobs": [greenhouse_post(11, "Việt Nam", internal_job_id=None)]}
        with patch.object(discovery, "fetch_json", return_value=records):
            result = discovery.discover("greenhouse", "demo", "Công ty Mẫu", [], None, 10)
        self.assertEqual("prospect", result["jobs"][0]["posting_kind"])

    def test_lever_matches_secondary_location_or_explicit_vietnam_country(self):
        records = [lever_post("secondary", "Singapore", secondary=["Singapore", "TP. Hồ Chí Minh"]),
                   lever_post("country", None, country="VN"), lever_post("remote", "Remote"),
                   lever_post("foreign", "Vietnamese-speaking team, Sydney", country="AU")]
        with patch.object(discovery, "fetch_json", return_value=records) as fetch:
            result = discovery.discover("lever-eu", "demo", "Mẫu", [], None, 10)
        fetch.assert_called_once_with("https://api.eu.lever.co/v0/postings/demo?mode=json")
        secondary, country = result["jobs"]
        self.assertEqual(["Singapore", "TP. Hồ Chí Minh"], secondary["locations"])
        self.assertEqual({"field": "location", "value": "TP. Hồ Chí Minh"}, secondary["location_match"])
        self.assertEqual([], country["locations"])
        self.assertEqual({"field": "country_code", "value": "VN"}, country["location_match"])
        self.assertIsNone(country["requisition_id"])

    def test_explicit_alternative_locations_and_title_filter_apply_locally(self):
        records = [lever_post("hanoi", "Hà Nội", country="VN"), lever_post("danang", "Da Nang"),
                   lever_post("bacninh", "Bắc Ninh"), lever_post("bentre", "Bến Tre")]
        with patch.object(discovery, "fetch_json", return_value=records):
            result = discovery.discover("lever", "demo", "Mẫu", ["Đà Nẵng", "bac ninh"], "THỰC TẬP", 1)
        self.assertEqual(2, result["matched_postings"])
        self.assertEqual(["danang"], [job["source_posting_id"] for job in result["jobs"]])

    def test_lever_checks_the_posting_and_board_on_returned_links(self):
        wrong_destination = lever_post("safe", "Hà Nội", apply_url="https://jobs.lever.co/demo/different/apply")
        unrelated_board = lever_post("unrelated", "Hà Nội")
        unrelated_board["hostedUrl"] = "https://jobs.lever.co/another/unrelated"
        unrelated_board["applyUrl"] = "https://jobs.lever.co/another/unrelated/apply"
        valid_eu = lever_post("eu", "Hà Nội", apply_url="https://jobs.eu.lever.co/demo/eu/apply")
        valid_eu["hostedUrl"] = "https://jobs.eu.lever.co/demo/eu"
        with patch.object(discovery, "fetch_json", return_value=[wrong_destination, unrelated_board, valid_eu]):
            result = discovery.discover("lever-eu", "demo", "Công ty Mẫu", [], None, 10)
        self.assertEqual(1, result["unusable_postings"])
        self.assertEqual(["safe", "eu"], [job["source_posting_id"] for job in result["jobs"]])
        self.assertEqual(wrong_destination["hostedUrl"], result["jobs"][0]["application_url"])
        self.assertEqual(valid_eu["applyUrl"], result["jobs"][1]["application_url"])

    def test_title_filter_matches_whole_words_with_punctuation_or_diacritics(self):
        records = {"jobs": [greenhouse_post(11, "Hà Nội", title="Data-Intern (SQL)"),
                            greenhouse_post(22, "Hà Nội", title="Internal Auditor"),
                            greenhouse_post(33, "Hà Nội", title="Data Internship"),
                            greenhouse_post(44, "Hà Nội", title="Thực tập sinh, Dữ liệu")]}
        for keyword, expected in (("Intern", "11"), ("data intern", "11"), ("thuc tap sinh", "44")):
            with self.subTest(keyword=keyword), patch.object(discovery, "fetch_json", return_value=records):
                result = discovery.discover("greenhouse", "demo", "Mẫu", [], keyword, 10)
                self.assertEqual([expected], [job["source_posting_id"] for job in result["jobs"]])

    def test_cli_allows_vietnamese_and_english_keyword_alternatives_in_one_request(self):
        records = {"jobs": [greenhouse_post(11, "Hà Nội", title="Data-Intern (SQL)"),
                            greenhouse_post(22, "Hà Nội", title="Internal Auditor"),
                            greenhouse_post(33, "Hà Nội", title="Thực tập sinh, Dữ liệu")]}
        output = io.StringIO()
        with patch.object(discovery, "fetch_json", return_value=records) as fetch, redirect_stdout(output):
            code = discovery.main(["greenhouse", "demo", "--employer", "Mẫu", "--keyword", "Data Intern",
                                   "--keyword", "thuc tap sinh"])
        self.assertEqual(0, code)
        fetch.assert_called_once()
        self.assertEqual(["11", "33"], [job["source_posting_id"] for job in json.loads(output.getvalue())["jobs"]])

    def test_ashby_filters_direct_link_only_postings_and_keeps_vietnam_postal_evidence(self):
        posting_id = "8ec226e0-ed1d-43fe-b6ca-f8769e6badab"
        listed = ashby_post(posting_id.upper(), secondaryLocations=[
            {"location": "APAC Office", "address": {"addressLocality": "Bắc Ninh", "addressCountry": "Việt Nam"}}
        ])
        unlisted = {**listed, "isListed": False, "title": "Private direct link"}
        missing_listed_flag = {key: value for key, value in listed.items() if key != "isListed"}
        integer_flag = {**listed, "isListed": 1}
        data = {"jobs": [unlisted, missing_listed_flag, integer_flag, listed]}
        with patch.object(discovery, "fetch_json", return_value=data) as fetch:
            result = discovery.discover("ashby", "Demo", "Công ty Mẫu", ["bac ninh"], "", 10)
        fetch.assert_called_once_with("https://api.ashbyhq.com/posting-api/job-board/Demo")
        self.assertEqual(1, result["board_postings"])
        job, = result["jobs"]
        self.assertEqual(posting_id, job["source_posting_id"])
        self.assertEqual(["Remote", "APAC Office"], job["locations"])
        self.assertEqual({"field": "postal_location", "value": "Bắc Ninh"}, job["location_match"])
        self.assertEqual("VN", job["country_code"])
        self.assertEqual("Hybrid", job["workplace_type"])
        self.assertEqual("FullTime", job["employment_type"])
        self.assertEqual(listed["applyUrl"], job["application_url"])
        self.assertIsNone(job["deadline_source_text"])

    def test_ashby_accepts_explicit_country_code_without_guessing_remote_locations(self):
        vietnam = ashby_post("8ec226e0-ed1d-43fe-b6ca-f8769e6badab",
                             address={"postalAddress": {"addressCountry": "vnm"}})
        other = ashby_post("180ac846-ac35-4b7e-9cf7-268c87274e4e",
                           address={"postalAddress": {"addressCountry": "Sri Lanka"}})
        with patch.object(discovery, "fetch_json", return_value={"jobs": [vietnam, other]}):
            result = discovery.discover("ashby", "demo", "Mẫu", [], None, 10)
        job, = result["jobs"]
        self.assertEqual({"field": "country_code", "value": "VN"}, job["location_match"])
        self.assertEqual(["Remote"], job["locations"])

    def test_ashby_requires_a_valid_job_url_and_falls_back_when_apply_link_differs(self):
        posting_id = "8ec226e0-ed1d-43fe-b6ca-f8769e6badab"
        wrong_apply = "https://jobs.ashbyhq.com/demo/180ac846-ac35-4b7e-9cf7-268c87274e4e/application"
        valid = ashby_post(posting_id, location="Hà Nội", applyUrl=wrong_apply)
        records = [
            ashby_post(posting_id, location="Hà Nội", jobUrl=f"https://careers.example.org/demo/{posting_id}"),
            ashby_post(posting_id, location="Hà Nội", jobUrl=f"https://jobs.ashbyhq.com/other/{posting_id}"),
            ashby_post("not-a-uuid", location="Hà Nội"), valid,
        ]
        with patch.object(discovery, "fetch_json", return_value={"jobs": records}):
            result = discovery.discover("ashby", "demo", "Mẫu", [], None, 10)
        self.assertEqual(3, result["unusable_postings"])
        job, = result["jobs"]
        self.assertEqual(valid["jobUrl"], job["application_url"])

    def test_lever_uses_the_public_listing_if_apply_url_points_elsewhere(self):
        record = lever_post("unsafe", "Hanoi", apply_url="https://unknown.example.com/apply")
        with patch.object(discovery, "fetch_json", return_value=[record]):
            result = discovery.discover("lever", "demo", "Mẫu", [], None, 10)
        job, = result["jobs"]
        self.assertEqual(record["hostedUrl"], job["application_url"])
        self.assertIsNone(discovery.public_url("https://secret@careers.example.com/role"))
        self.assertIsNone(discovery.public_url("https://careers.example.com\\invalid"))

    def test_successful_cli_defaults_and_empty_board_return_valid_json(self):
        output = io.StringIO()
        with patch.object(discovery, "fetch_json", return_value=[]), redirect_stdout(output):
            result = discovery.main(["lever", "empty", "--employer", "Công ty Mẫu"])
        self.assertEqual(0, result)
        self.assertEqual([], json.loads(output.getvalue())["jobs"])

    def test_output_file_is_new_utf8_json_and_is_preserved_on_second_run(self):
        record = lever_post("demo", "Hà Nội")
        output, errors = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "tin việc.json")
            argv = ["lever", "demo", "--employer", "Công ty Mẫu", "--output", str(path)]
            with patch.object(discovery, "fetch_json", return_value=[record]), redirect_stdout(output), redirect_stderr(errors):
                self.assertEqual(0, discovery.main(argv))
                saved = path.read_bytes()
                self.assertEqual(1, discovery.main(argv))
            self.assertEqual(saved, path.read_bytes())
        self.assertEqual("", output.getvalue())
        self.assertIn("đã tồn tại", errors.getvalue())
        self.assertIn("Thực tập sinh Kiểm thử".encode("utf-8"), saved)
        self.assertEqual("Hà Nội", json.loads(saved)["jobs"][0]["locations"][0])

    def test_fetch_failure_creates_no_output_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "jobs.json")
            argv = ["lever", "demo", "--employer", "Mẫu", "--output", str(path)]
            error = discovery.DiscoveryError("Nguồn trả về lỗi")
            with patch.object(discovery, "fetch_json", side_effect=error), redirect_stderr(io.StringIO()):
                self.assertEqual(1, discovery.main(argv))
            self.assertFalse(path.exists())

    def test_invalid_arguments_make_no_network_request(self):
        invalid = (["lever", "https://other.example.com/", "--employer", "Demo"],
                   ["lever", "demo?mode=html", "--employer", "Demo"],
                   ["lever", "demo", "--employer", "Demo", "--limit", "101"])
        for argv in invalid:
            with self.subTest(argv=argv), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                with patch.object(discovery, "fetch_json") as fetch:
                    try:
                        discovery.main(argv)
                    finally:
                        fetch.assert_not_called()
            self.assertEqual(2, error.exception.code)

    def test_wrong_top_level_shape_exits_nonzero_without_output(self):
        output, errors = io.StringIO(), io.StringIO()
        with patch.object(discovery, "fetch_json", return_value={"jobs": {}}):
            with redirect_stdout(output), redirect_stderr(errors):
                code = discovery.main(["greenhouse", "demo", "--employer", "Demo"])
        self.assertEqual(1, code)
        self.assertEqual("", output.getvalue())
        self.assertIn("Cấu trúc danh sách", errors.getvalue())

    def test_request_uses_get_timeout_and_bounded_read(self):
        url = "https://api.lever.co/v0/postings/demo?mode=json"
        with patch.object(discovery, "build_opener") as build:
            opener = build.return_value
            response = opener.open.return_value.__enter__.return_value
            response.read.return_value = b"[]"
            self.assertEqual([], discovery.fetch_json(url))
        request, = opener.open.call_args.args
        self.assertEqual(url, request.full_url)
        self.assertEqual("GET", request.get_method())
        self.assertIsNone(request.data)
        self.assertEqual({"timeout": discovery.NETWORK_TIMEOUT}, opener.open.call_args.kwargs)
        response.read.assert_called_once_with(discovery.MAX_RESPONSE_BYTES + 1)
        redirect, = build.call_args.args
        self.assertIsNone(redirect.redirect_request(request, None, 302, "redirect", {}, "https://example.com"))

    def test_network_and_json_failures_are_reported(self):
        url = "https://api.lever.co/v0/postings/demo?mode=json"
        for code, message in ((302, "HTTP 302"), (404, "Không tìm thấy"), (429, "HTTP 429")):
            with self.subTest(code=code), patch.object(discovery, "build_opener") as build:
                build.return_value.open.side_effect = HTTPError(url, code, "status", {}, io.BytesIO())
                with self.assertRaisesRegex(discovery.DiscoveryError, message):
                    discovery.fetch_json(url)
        with patch.object(discovery, "build_opener") as build:
            build.return_value.open.side_effect = URLError("offline")
            with self.assertRaisesRegex(discovery.DiscoveryError, "kết nối"):
                discovery.fetch_json(url)
        with patch.object(discovery, "build_opener") as build:
            response = build.return_value.open.return_value.__enter__.return_value
            response.read.return_value = b"<html>"
            with self.assertRaisesRegex(discovery.DiscoveryError, "JSON không hợp lệ"):
                discovery.fetch_json(url)
            with patch.object(discovery, "MAX_RESPONSE_BYTES", 4):
                with self.assertRaisesRegex(discovery.DiscoveryError, "vượt giới hạn"):
                    discovery.fetch_json(url)


if __name__ == "__main__":
    unittest.main()
