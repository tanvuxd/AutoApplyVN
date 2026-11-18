import csv
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "application_tracker.py"
spec = importlib.util.spec_from_file_location("application_tracker", SCRIPT)
tracker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tracker)


class ApplicationTrackerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        tracker.init(self.directory)

    def add(self, **kwargs):
        defaults = dict(employer="Example Australia", program="Graduate Program", intake="2027",
                        url="https://example.com/jobs?id=12")
        defaults.update(kwargs)
        return tracker.add(self.directory, **defaults)

    def test_init_is_idempotent_without_overwrite(self):
        self.add()
        original = (self.directory / tracker.STORE_NAME).read_bytes()
        self.assertFalse(tracker.init(self.directory)["created"])
        self.assertEqual(original, (self.directory / tracker.STORE_NAME).read_bytes())

    def test_workspace_bootstrap_creates_a_vietnam_profile_only_when_requested(self):
        profile = self.directory / "profile.json"
        self.assertFalse(profile.exists())
        self.assertTrue(tracker.init(self.directory, with_profile=True)["profile_created"])
        settings = json.loads(profile.read_text(encoding="utf-8"))
        self.assertEqual("Việt Nam", settings["preferences"]["market"])
        self.assertEqual("Asia/Ho_Chi_Minh", settings["preferences"]["display_timezone"])
        settings["person"]["legal_name"] = "Trần Ngọc Linh"
        profile.write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")
        original = profile.read_bytes()
        self.assertFalse(tracker.init(self.directory, with_profile=True)["profile_created"])
        self.assertEqual(original, profile.read_bytes())

    def test_share_summary_csv_omits_receipts_and_private_destination(self):
        employer = "\ufeff =HYPERLINK(example)"
        record = self.add(employer=employer, program="Thực tập", url="https://example.com/private?token=secret",
                          public_url="https://example.com/listing")["application"]
        tracker.update(self.directory, record["id"], "submitted", confirmation="PRIVATE-RECEIPT",
                       evidence_url="https://example.com/receipt")
        target = self.directory / "summary.csv"
        tracker.export_csv(self.directory, target, share_summary=True)
        csv_text = target.read_text(encoding="utf-8-sig")
        self.assertNotIn("secret", csv_text)
        self.assertNotIn("PRIVATE-RECEIPT", csv_text)
        self.assertNotIn("example.com/receipt", csv_text)
        with target.open(encoding="utf-8-sig", newline="") as handle:
            row, = csv.DictReader(handle)
        self.assertEqual("https://example.com/listing", row["public_url"])
        self.assertEqual("'" + employer, row["employer"])
        self.assertEqual("Thực tập", row["program"])

    def test_identity_duplicates_return_original_without_mutation(self):
        first = self.add()["application"]
        original = (self.directory / tracker.STORE_NAME).read_bytes()
        duplicate = self.add(employer=" EXAMPLE  Australia ", program="graduate program")
        self.assertTrue(duplicate["duplicate"])
        self.assertEqual(first, duplicate["application"])
        self.assertEqual(original, (self.directory / tracker.STORE_NAME).read_bytes())

    def test_tracking_parameters_deduplicate_but_job_ids_are_preserved(self):
        first = self.add(url="https://example.com/jobs?id=12&utm_source=board")["application"]
        duplicate = self.add(program="Graduate scheme", url="https://EXAMPLE.com/jobs?utm_campaign=x&id=12")
        self.assertEqual(first["id"], duplicate["application"]["id"])
        distinct = self.add(program="Internship", url="https://example.com/jobs?id=13")
        self.assertTrue(distinct["created"])
        self.assertNotEqual(first["id"], distinct["application"]["id"])
        self.assertNotEqual(tracker.canonical_url("https://example.com/jobs#12"),
                            tracker.canonical_url("https://example.com/jobs#13"))

    def test_new_intake_is_distinct_and_id_is_stable(self):
        first = self.add()["application"]
        second = self.add(intake="2028", url="https://example.com/jobs?id=14")["application"]
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(first["id"], tracker.application_id("EXAMPLE AUSTRALIA", "Graduate Program", "2027"))

    def test_annual_url_can_be_reused_by_a_new_intake(self):
        first = self.add(intake="2027", url="https://example.com/graduates")["application"]
        second = self.add(intake="2028", url="https://example.com/graduates")
        self.assertTrue(second["created"])
        self.assertNotEqual(first["id"], second["application"]["id"])
        duplicate = self.add(program="Graduate opportunities", intake=" 2028 ",
                             url="https://example.com/graduates?utm_source=board")
        self.assertTrue(duplicate["duplicate"])
        self.assertEqual(second["application"]["id"], duplicate["application"]["id"])
        self.assertEqual(2, len(tracker.read_store(self.directory)["applications"]))

    def test_distinct_locations_streams_and_requisitions_are_trackable(self):
        first = self.add(location="Sydney", stream="Engineering", requisition_id="SYD-1",
                         url="https://example.com/jobs?id=101")["application"]
        second = self.add(location="Melbourne", stream="Engineering", requisition_id="MEL-1",
                          url="https://example.com/jobs?id=102")
        third = self.add(location="Sydney", stream="Data", requisition_id="SYD-2",
                         url="https://example.com/jobs?id=103")
        self.assertTrue(second["created"])
        self.assertTrue(third["created"])
        self.assertEqual(3, len({first["id"], second["application"]["id"], third["application"]["id"]}))
        duplicate = self.add(location=" SYDNEY ", stream="engineering", requisition_id="syd-1",
                             url="https://example.com/jobs?id=201")
        self.assertTrue(duplicate["duplicate"])
        self.assertEqual(first["id"], duplicate["application"]["id"])
        changed_title = self.add(program="Engineering graduate opportunities", location="Sydney",
                                 stream="Engineering", requisition_id="SYD-1",
                                 url="https://example.com/jobs?id=101&utm_source=board")
        self.assertTrue(changed_title["duplicate"])
        self.assertEqual(first["id"], changed_title["application"]["id"])

    def test_old_records_keep_ids_when_requisition_field_is_absent(self):
        old = self.add(location="Sydney")["application"]
        data = tracker.read_store(self.directory)
        data["applications"][0].pop("requisition_id")
        tracker.write_store(self.directory, data)
        duplicate = self.add(location="Sydney", url="https://example.com/jobs?id=999")
        self.assertTrue(duplicate["duplicate"])
        self.assertEqual(old["id"], duplicate["application"]["id"])

    def test_explicit_requisition_disambiguates_shared_listing_and_deduplicates_syndication(self):
        first = self.add(employer="Công ty Sao Mai", program="Thực tập Phân tích", requisition_id="VN-012")["application"]
        same_link_other_requisition = self.add(employer="Công ty Sao Mai", program="Thực tập Phân tích",
                                               requisition_id="VN-013")
        self.assertTrue(same_link_other_requisition["created"])
        syndicated = self.add(employer=" CÔNG TY SAO MAI ", program="Analytics Intern",
                              url="https://example.org/listing", requisition_id="vn-012")
        self.assertFalse(syndicated["created"])
        self.assertEqual(first["id"], syndicated["application"]["id"])
        self.assertTrue(self.add(employer="Công ty Sao Mai", program="Analytics Intern", intake="2028",
                                 url="https://example.org/listing", requisition_id="VN-012")["created"])
        with self.assertRaises(tracker.TrackerError):
            self.add(employer="Công ty Sao Mai", program="Một tin thiếu mã tuyển dụng")

    def test_import_discovery_stages_selected_postings_atomically_and_remains_local(self):
        postings = self.directory / "leads.json"
        candidates = [{
            "source_posting_id": posting,
            "employer": "Công ty Ví Dụ",
            "program": title,
            "locations": ["Hà Nội", "TP.HCM"],
            "application_url": f"https://example.com/job/{posting}",
            "requisition_id": None,
            "status": "submitted",
            "confirmation": "FAKE-CONFIRMATION",
        } for posting, title in (("alpha", "Thực tập dữ liệu"), ("beta", "Fresher QA"))]
        postings.write_text(json.dumps({"provider": "lever", "board": "example", "jobs": candidates},
                                       ensure_ascii=False), encoding="utf-16")
        original = (self.directory / tracker.STORE_NAME).read_bytes()
        args = ["import-discovery", "--directory", str(self.directory), "--input", str(postings),
                "--posting-id", "alpha", "--intake", "2027-Q1"]
        def capture(argv, expected=0):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(expected, tracker.main(argv))
            return json.loads(out.getvalue() or err.getvalue())

        self.assertIn("absent", capture(args + ["--posting-id", "missing"], expected=2)["error"])
        self.assertEqual(original, (self.directory / tracker.STORE_NAME).read_bytes())
        preview = capture(args + ["--dry-run"])
        self.assertTrue(preview["dry_run"])
        self.assertEqual(1, preview["created"])
        self.assertEqual(original, (self.directory / tracker.STORE_NAME).read_bytes())
        saved = capture(args)
        self.assertFalse(saved["dry_run"])
        self.assertEqual(preview["applications"], saved["applications"])
        self.assertEqual(1, capture(args)["duplicates"])
        stored = tracker.read_store(self.directory)["applications"]
        self.assertEqual(["Thực tập dữ liệu"], [app["program"] for app in stored])
        self.assertEqual("shortlisted", stored[0]["status"])
        self.assertFalse(stored[0]["confirmation"])
        self.assertNotIn("public_url", stored[0])

    def test_discovery_provider_identity_preserves_distinct_posts_without_requisition_ids(self):
        postings = self.directory / "leads.json"
        candidates = [{
            "source_posting_id": posting,
            "employer": "Công ty Ví Dụ",
            "program": "Kỹ sư Junior",
            "locations": ["Hà Nội"],
            "application_url": f"https://example.com/role/{posting}",
            "requisition_id": None,
        } for posting in ("one", "two")]
        postings.write_text(json.dumps({"provider": "ashby", "board": "example", "jobs": candidates}),
                            encoding="utf-8")
        result = tracker.import_discovery(self.directory, postings, ["one", "two"], "2027-Q1")
        self.assertEqual((2, 0), (result["created"], result["duplicates"]))
        first, second = result["applications"]
        self.assertNotEqual(first["id"], second["id"])
        repeat = tracker.import_discovery(self.directory, postings, ["two", "one"], "2027-Q1")
        self.assertEqual((0, 2), (repeat["created"], repeat["duplicates"]))
        self.assertEqual([second["id"], first["id"]], [app["id"] for app in repeat["applications"]])
        manual = self.add(employer="Công ty Ví Dụ", program="Kỹ sư Junior", intake="2027-Q1",
                          url="https://example.com/role/two", location="Hà Nội")
        self.assertEqual(second["id"], manual["application"]["id"])

    def test_same_requisition_with_explicit_distinct_locations_and_streams_keeps_legacy_ids(self):
        first = self.add(employer="Ví Dụ", program="Fresher", location="Hà Nội", stream="Data",
                         requisition_id="VN-32", url="https://example.com/data")["application"]
        second = self.add(employer="Ví Dụ", program="Fresher", location="TP.HCM", stream="Sales",
                          requisition_id="VN-32", url="https://example.com/sales")["application"]
        self.assertNotEqual(first["id"], second["id"])
        exact = self.add(employer="Ví Dụ", program="Fresher", location="TP.HCM", stream="Sales",
                         requisition_id="VN-32", url="https://example.com/sales")
        self.assertEqual(second["id"], exact["application"]["id"])
        with self.assertRaises(tracker.TrackerError):
            self.add(employer="Ví Dụ", program="Fresher", requisition_id="VN-32",
                     url="https://example.com/generic")

    def test_agenda_reports_local_dates_and_reconciliation_without_mutation(self):
        packet_bytes = {}
        deadlines = {
            "past": ("2026-11-17", "Asia/Ho_Chi_Minh", "past_date"),
            "today": ("2026-11-18", "GMT+7", "today"),
            "soon": ("2026-11-25", "Asia/Saigon", "within_window"),
            "later": ("2026-11-26", "+07:00", "later"),
            "foreign": ("2026-11-18", "Asia/Tokyo", None),
            "wrong_format": ("18/11/2026", "Asia/Ho_Chi_Minh", None),
            "rolling": (None, None, None),
        }
        for suffix, (closing_date, zone, _) in deadlines.items():
            app = self.add(program=suffix, url=f"https://example.com/{suffix}")["application"]
            packet = self.directory / "applications" / app["id"] / "packet.json"
            packet.parent.mkdir(parents=True)
            packet.write_text(json.dumps({
                "application_id": app["id"],
                "opportunity": {"deadline": {
                    "date": closing_date,
                    "time": "17:00" if suffix == "today" else "24:30",
                    "timezone": zone,
                    "source_url": "https://example.com/jobs?private=TEST",
                    "rolling_or_early_close": True if suffix in {"rolling", "soon"} else None,
                }},
                "questions": [{"answer": "PRIVATE-DRAFT"}],
            }), encoding="utf-8-sig")
            packet_bytes[packet] = packet.read_bytes()
        pending = self.add(program="Chờ biên nhận", url="https://example.com/pending")["application"]
        tracker.update(self.directory, pending["id"], "filled")
        tracker.update(self.directory, pending["id"], "submission-pending")
        self.add(program="Chưa có hồ sơ", url="https://example.com/missing")
        tracked = self.directory / tracker.STORE_NAME
        original = tracked.read_bytes()
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(0, tracker.main(["agenda", "--directory", str(self.directory),
                                             "--as-of", "2026-11-18", "--days", "7"]))
        result = json.loads(output.getvalue())
        self.assertEqual("2026-11-25", result["through"])
        self.assertEqual([(suffix, state) for suffix, (_, _, state) in deadlines.items() if state],
                         [(entry["program"], entry["state"]) for entry in result["deadlines"]])
        self.assertTrue(result["deadlines"][2]["rolling_or_early_close"])
        self.assertEqual("17:00", result["deadlines"][1]["deadline_time"])
        self.assertIsNone(result["deadlines"][1]["rolling_or_early_close"])
        self.assertIsNone(result["deadlines"][2]["deadline_time"])
        self.assertEqual({"timezone_unverified_or_outside_vietnam", "date_unverified",
                          "rolling_or_early_close", "missing_packet"},
                         {entry["reason"] for entry in result["needs_deadline_check"]})
        self.assertEqual([pending["id"]], [entry["id"] for entry in result["reconcile_submissions"]])
        self.assertNotIn("PRIVATE-DRAFT", output.getvalue())
        self.assertNotIn("private=TEST", output.getvalue())
        self.assertEqual(original, tracked.read_bytes())
        for packet, original in packet_bytes.items():
            self.assertEqual(original, packet.read_bytes())
        for invalid in ("2026-02-30", "20261118", "9999-12-31"):
            with self.subTest(invalid=invalid), self.assertRaises(tracker.TrackerError):
                tracker.agenda(self.directory, as_of=invalid)

    def test_agenda_orders_confirmed_times_within_the_same_day(self):
        for name, local_time in (("evening", "17:00"), ("hour unknown", None), ("morning", "09:00")):
            listing = self.add(program=name, url=f"https://example.com/{name.replace(' ', '-')}")["application"]
            packet = self.directory / "applications" / listing["id"] / "packet.json"
            packet.parent.mkdir(parents=True)
            packet.write_text(json.dumps({
                "application_id": listing["id"],
                "opportunity": {"deadline": {
                    "date": "2026-11-18", "time": local_time, "timezone": "GMT+7",
                    "source_url": "https://example.com/tin-tuyen",
                }},
            }), encoding="utf-8")
        deadlines = tracker.agenda(self.directory, as_of="2026-11-18")["deadlines"]
        self.assertEqual(["morning", "evening", "hour unknown"], [row["program"] for row in deadlines])

    def test_malformed_and_empty_store_are_preserved(self):
        for invalid in ("", "{", "{}", '{"schema_version":1,"applications":[{}]}'):
            with self.subTest(invalid=invalid):
                path = self.directory / tracker.STORE_NAME
                path.write_text(invalid, encoding="utf-8")
                with self.assertRaises(tracker.TrackerError):
                    tracker.init(self.directory)
                self.assertEqual(invalid, path.read_text(encoding="utf-8"))

    def test_malformed_optional_identity_fields_are_preserved(self):
        self.add()
        path = self.directory / tracker.STORE_NAME
        data = tracker.read_store(self.directory)
        data["applications"][0]["requisition_id"] = None
        path.write_text(json.dumps(data), encoding="utf-8")
        original = path.read_bytes()
        with self.assertRaises(tracker.TrackerError):
            self.add()
        self.assertEqual(original, path.read_bytes())

    def test_submitted_requires_observed_confirmation(self):
        identifier = self.add()["application"]["id"]
        original = (self.directory / tracker.STORE_NAME).read_bytes()
        with self.assertRaises(tracker.TrackerError):
            tracker.update(self.directory, identifier, "submitted")
        self.assertEqual(original, (self.directory / tracker.STORE_NAME).read_bytes())
        result = tracker.update(self.directory, identifier, "submitted", confirmation="Application received: TEST-1")
        self.assertEqual("submitted", result["application"]["status"])
        with self.assertRaises(tracker.TrackerError):
            tracker.update(self.directory, identifier, "filled")

    def test_pending_and_unknown_attempts_need_reconciliation(self):
        identifier = self.add()["application"]["id"]
        tracker.update(self.directory, identifier, "filled")
        tracker.update(self.directory, identifier, "submission-pending")
        with self.assertRaises(tracker.TrackerError):
            tracker.update(self.directory, identifier, "ready")
        tracker.update(self.directory, identifier, "submission-unknown")
        with self.assertRaises(tracker.TrackerError):
            tracker.update(self.directory, identifier, "filled", note="retry")
        result = tracker.update(self.directory, identifier, "ready",
                                note="Employer portal confirms no application was received",
                                evidence_url="https://example.com/my-applications")
        self.assertEqual("ready", result["application"]["status"])

    def test_reconciliation_can_use_local_evidence_in_the_application_folder(self):
        identifier = self.add()["application"]["id"]
        tracker.update(self.directory, identifier, "filled")
        tracker.update(self.directory, identifier, "submission-pending")
        tracker.update(self.directory, identifier, "submission-unknown")
        private = self.directory / "unrelated.txt"
        private.write_text("Unrelated workspace file", encoding="utf-8")
        active = self.directory / "applications" / identifier
        active.mkdir(parents=True)
        receipt = active / "xac-nhan.txt"
        receipt.write_text("Giả lập máy chủ xác nhận bị từ chối trước khi gửi.", encoding="utf-8")
        for path in (private, Path("../../unrelated.txt"), Path("missing.txt")):
            with self.subTest(path=path), self.assertRaises(tracker.TrackerError):
                tracker.update(self.directory, identifier, "ready", note="Send failed", evidence_file=path)
        with self.assertRaises(tracker.TrackerError):
            tracker.update(self.directory, identifier, "ready", evidence_file=Path("xac-nhan.txt"))
        result = tracker.update(self.directory, identifier, "ready", note="Observed test provider rejection",
                                expect_status="submission-unknown", evidence_file=Path("xac-nhan.txt"))
        record = result["application"]
        self.assertEqual("ready", record["status"])
        self.assertEqual(f"applications/{identifier}/xac-nhan.txt", record["history"][-1]["evidence_file"])
        self.assertEqual("ready", tracker.read_store(self.directory)["applications"][0]["status"])
        summary = self.directory / "public.csv"
        tracker.export_csv(self.directory, summary, share_summary=True)
        self.assertNotIn("xac-nhan", summary.read_text(encoding="utf-8-sig"))

    def test_uncertain_submission_can_be_confirmed_without_retry(self):
        identifier = self.add()["application"]["id"]
        tracker.update(self.directory, identifier, "ready")
        tracker.update(self.directory, identifier, "submission-pending")
        tracker.update(self.directory, identifier, "submission-unknown")
        confirmed = tracker.update(self.directory, identifier, "submitted",
                                   confirmation="Portal shows submitted 2026-11-16")
        self.assertEqual("submitted", confirmed["application"]["status"])
        self.assertEqual(5, len(confirmed["application"]["history"]))

    def test_only_first_submission_claim_succeeds_and_stale_updates_cannot_rewind(self):
        identifier = self.add()["application"]["id"]
        tracker.update(self.directory, identifier, "filled", expect_status="shortlisted")
        tracker.update(self.directory, identifier, "submission-pending", expect_status="filled")
        with self.assertRaisesRegex(tracker.TrackerError, "already pending"):
            tracker.update(self.directory, identifier, "submission-pending")
        with self.assertRaisesRegex(tracker.TrackerError, "Expected filled"):
            tracker.update(self.directory, identifier, "submission-pending", expect_status="filled")
        tracker.update(self.directory, identifier, "submitted", confirmation="Application received",
                       expect_status="submission-pending")
        tracker.update(self.directory, identifier, "interview", expect_status="submitted")
        with self.assertRaisesRegex(tracker.TrackerError, "found interview"):
            tracker.update(self.directory, identifier, "submitted", expect_status="submission-pending")
        self.assertEqual("interview", tracker.read_store(self.directory)["applications"][0]["status"])

    def test_prior_interrupted_attempt_can_be_imported_without_invented_progress(self):
        identifier = self.add()["application"]["id"]
        with self.assertRaises(tracker.TrackerError):
            tracker.update(self.directory, identifier, "submission-unknown")
        uncertain = tracker.update(self.directory, identifier, "submission-unknown",
                                   note="Applicant reports submitting before the browser crashed")
        self.assertEqual(["shortlisted", "submission-unknown"],
                         [event["status"] for event in uncertain["application"]["history"]])
        self.assertEqual("", uncertain["application"]["evidence_url"])
        with self.assertRaises(tracker.TrackerError):
            tracker.update(self.directory, identifier, "ready", note="Try again")
        with self.assertRaises(tracker.TrackerError):
            tracker.update(self.directory, identifier, "submission-pending", note="Try again")

    def test_exclusive_lock_blocks_a_second_writer(self):
        with tracker.locked(self.directory):
            with self.assertRaises(tracker.TrackerError):
                self.add()
            self.assertTrue((self.directory / ".applications.lock").exists())
        self.assertFalse((self.directory / ".applications.lock").exists())
        self.assertTrue(self.add()["created"])

    def test_export_neutralises_formula_injection_and_preserves_files(self):
        self.add(employer=" =HYPERLINK(\"https://example.com\")", location="@SUM(1,1)")
        output = self.directory / "export.csv"
        tracker.export_csv(self.directory, output)
        with output.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(rows[0]["employer"].startswith("'"))
        self.assertTrue(rows[0]["location"].startswith("'"))
        original = output.read_bytes()
        with self.assertRaises(FileExistsError):
            tracker.export_csv(self.directory, output)
        self.assertEqual(original, output.read_bytes())
        with self.assertRaises(tracker.TrackerError):
            tracker.export_csv(self.directory, self.directory / tracker.STORE_NAME)

    def test_invalid_urls_and_credentials_rejected(self):
        for value in ("file:///tmp/x", "https://user:secret@example.com/job", "https://example.com:no/job"):
            with self.subTest(value=value), self.assertRaises(tracker.TrackerError):
                self.add(url=value)

    def test_cli_returns_json_for_success_and_error(self):
        output = io.StringIO()
        with redirect_stdout(output):
            code = tracker.main(["list", "--directory", str(self.directory)])
        self.assertEqual(0, code)
        self.assertEqual({"applications": []}, json.loads(output.getvalue()))
        errors = io.StringIO()
        with redirect_stderr(errors):
            code = tracker.main(["list", "--directory", str(self.directory / "missing")])
        self.assertEqual(2, code)
        self.assertIn("error", json.loads(errors.getvalue()))

    def test_sheet_binding_preserves_old_tracker_and_defers_unchanged_history(self):
        old = self.add()["application"]["id"]
        old_store = (self.directory / tracker.STORE_NAME).read_bytes()
        unbound = tracker.sheet_pending(self.directory)
        self.assertIsNone(unbound["binding"])
        self.assertEqual([], unbound["rows"])
        self.assertEqual(old_store, (self.directory / tracker.STORE_NAME).read_bytes())
        bound = tracker.sheet_bind(self.directory, "https://docs.google.com/spreadsheets/d/book_1-2/edit#gid=123", 123)
        self.assertEqual({"spreadsheet_id": "book_1-2", "sheet_id": 123}, bound["binding"])
        self.assertEqual([], tracker.sheet_pending(self.directory, audit=True)["rows"])
        fresh = self.add(intake="2031")["application"]["id"]
        self.assertEqual([fresh], [r["id"] for r in tracker.sheet_pending(self.directory)["rows"]])
        tracker.update(self.directory, old, "researching")
        self.assertEqual([old], [r["id"] for r in tracker.sheet_pending(self.directory, old)["rows"]])
        self.assertFalse(tracker.sheet_bind(self.directory, "book_1-2", 123)["changed"])

    def test_sheet_rows_only_expose_allowlisted_values_and_opt_in_listing_links(self):
        tracker.sheet_bind(self.directory, "book", 0)
        role = dict(url="https://example.com/candidate/private-a", employer="=literal", requisition_id="000123")
        identifier = self.add(**role)["application"]["id"]
        tracker.update(self.directory, identifier, "submitted", note="private-note",
                       confirmation="private-receipt", evidence_url="https://example.com/private-b")
        initial = tracker.sheet_pending(self.directory)
        row = dict(zip(initial["headers"], initial["rows"][0]["values"]))
        self.assertEqual("submitted", row["Status"])
        self.assertEqual("=literal", row["Employer"])  # Must be written as RAW or stringValue remotely.
        self.assertEqual("000123", row["Requisition ID"])
        self.assertEqual("", row["Public listing URL"])
        self.assertNotIn("private-", json.dumps(initial))
        self.assertTrue(self.add(public_url="https://example.com/jobs/123?utm_source=board", **role)["duplicate"])
        updated = tracker.sheet_pending(self.directory)
        row = dict(zip(updated["headers"], updated["rows"][0]["values"]))
        self.assertEqual("https://example.com/jobs/123", row["Public listing URL"])
        self.assertEqual(identifier, row["Application ID"])
        self.assertNotIn("private-", json.dumps(updated))

    def test_sheet_retry_replays_latest_snapshot_and_rejects_stale_ack(self):
        tracker.sheet_bind(self.directory, "book", 0)
        identifier = self.add()["application"]["id"]
        first, = tracker.sheet_pending(self.directory)["rows"]
        self.assertEqual([first], tracker.sheet_pending(self.directory)["rows"])
        tracker.update(self.directory, identifier, "submission-unknown", note="Earlier interrupted attempt")
        second, = tracker.sheet_pending(self.directory)["rows"]
        self.assertNotEqual(first["revision"], second["revision"])
        with self.assertRaisesRegex(tracker.TrackerError, "Stale"):
            tracker.sheet_ack(self.directory, identifier, first["revision"])
        self.assertEqual([second], tracker.sheet_pending(self.directory)["rows"])
        tracker.sheet_ack(self.directory, identifier, second["revision"])
        self.assertEqual([], tracker.sheet_pending(self.directory)["rows"])
        self.assertEqual([second], tracker.sheet_pending(self.directory, audit=True)["rows"])
        self.assertTrue(tracker.sheet_ack(self.directory, identifier, second["revision"])["acknowledged"])
        # A stale writer reporting a late write after a newer ACK must queue reconciliation.
        with self.assertRaisesRegex(tracker.TrackerError, "Stale"):
            tracker.sheet_ack(self.directory, identifier, first["revision"])
        self.assertEqual([second], tracker.sheet_pending(self.directory)["rows"])

    def test_sheet_destination_switch_rejects_old_acks_even_after_returning_to_original_tab(self):
        identifier = self.add()["application"]["id"]
        tracker.sheet_bind(self.directory, "bookA", 0, include_existing=True)
        first, = tracker.sheet_pending(self.directory)["rows"]
        with self.assertRaisesRegex(tracker.TrackerError, "--replace"):
            tracker.sheet_bind(self.directory, "bookB", 0)
        tracker.sheet_bind(self.directory, "bookB", 0, replace=True, include_existing=True)
        with self.assertRaisesRegex(tracker.TrackerError, "Stale"):
            tracker.sheet_ack(self.directory, identifier, first["revision"])
        tracker.sheet_bind(self.directory, "bookA", 0, replace=True, include_existing=True)
        with self.assertRaisesRegex(tracker.TrackerError, "Stale"):
            tracker.sheet_ack(self.directory, identifier, first["revision"])
        current, = tracker.sheet_pending(self.directory)["rows"]
        self.assertEqual(first["values"], current["values"])
        self.assertNotEqual(first["revision"], current["revision"])

    def test_sheet_selective_enrolment_and_explicit_historical_backfill(self):
        a = self.add(intake="2027")["application"]["id"]
        b = self.add(intake="2028")["application"]["id"]
        tracker.sheet_bind(self.directory, "book", 2, include_id=[b])
        selected, = tracker.sheet_pending(self.directory)["rows"]
        self.assertEqual(b, selected["id"])
        tracker.sheet_ack(self.directory, b, selected["revision"])
        self.assertEqual([], tracker.sheet_pending(self.directory)["rows"])
        tracker.sheet_bind(self.directory, "book", 2, include_existing=True)
        selected, = tracker.sheet_pending(self.directory)["rows"]
        self.assertEqual(a, selected["id"])
        self.assertEqual([a, b], [r["id"] for r in tracker.sheet_pending(self.directory, audit=True)["rows"]])
        self.assertFalse(tracker.sheet_bind(self.directory, "book", 2, include_existing=True)["changed"])

    def test_invalid_sheet_destination_and_damaged_sync_state_never_overwrite_tracker(self):
        path = self.directory / tracker.STORE_NAME
        original = path.read_bytes()
        for book, tab in (("", 0), ("https://docs.google.com.attacker.test/spreadsheets/d/x", 0),
                          ("https://token@docs.google.com/spreadsheets/d/x", 0), ("book", -1), ("book", True)):
            with self.subTest(book=book, tab=tab), self.assertRaises(tracker.TrackerError):
                tracker.sheet_bind(self.directory, book, tab)
        with self.assertRaisesRegex(tracker.TrackerError, "Application ID"):
            tracker.sheet_bind(self.directory, "book", 0, include_id=["missing"])
        self.assertEqual(original, path.read_bytes())
        tracker.sheet_bind(self.directory, "book", 0)
        data = tracker.read_store(self.directory)
        data["google_sheet"]["acknowledged"] = None
        path.write_text(json.dumps(data), encoding="utf-8")
        damaged = path.read_bytes()
        with self.assertRaisesRegex(tracker.TrackerError, "left unchanged"):
            self.add()
        self.assertEqual(damaged, path.read_bytes())

    def test_sheet_unbind_cli_preserves_all_applications_and_cancels_pending_sync(self):
        self.add(intake="2026")
        tracker.sheet_bind(self.directory, "book", 2)
        synced = self.add(intake="2027")["application"]["id"]
        self.add(intake="2028")
        row, = tracker.sheet_pending(self.directory, synced)["rows"]
        tracker.sheet_ack(self.directory, synced, row["revision"])
        expected = tracker.read_store(self.directory)
        del expected["google_sheet"]

        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(0, tracker.main(["sheet-unbind", "--directory", str(self.directory)]))
        self.assertEqual({"binding": None, "changed": True}, json.loads(output.getvalue()))
        self.assertEqual(expected, tracker.read_store(self.directory))
        self.assertEqual([], tracker.sheet_pending(self.directory, audit=True)["rows"])
        with self.assertRaisesRegex(tracker.TrackerError, "No Google Sheet"):
            tracker.sheet_ack(self.directory, synced, row["revision"])
        store = self.directory / tracker.STORE_NAME
        original = store.read_bytes()
        self.assertEqual({"binding": None, "changed": False}, tracker.sheet_unbind(self.directory))
        self.assertEqual(original, store.read_bytes())


if __name__ == "__main__":
    unittest.main()
