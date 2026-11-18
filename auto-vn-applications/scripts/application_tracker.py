#!/usr/bin/env python3
"""Local application records only: this program never sends an application."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata
import uuid
from contextlib import contextmanager, nullcontext
from datetime import date, datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

STATUSES = (
    "shortlisted", "researching", "needs-info", "drafting", "ready", "filled",
    "submission-pending", "submitted", "submission-unknown", "assessment",
    "interview", "offer", "rejected", "withdrawn", "closed",
)
EDITABLE = set(STATUSES[:6])
UNRESOLVED = {"submission-pending", "submission-unknown"}
FOLLOW_UP = {"assessment", "interview", "offer", "rejected", "withdrawn", "closed"}
STORE_NAME = "applications.json"
MAX_DISCOVERY_IMPORT_BYTES = 1024 * 1024
DISCOVERY_PROVIDERS = {"ashby", "greenhouse", "lever", "lever-eu"}
VIETNAM_TIME = timezone(timedelta(hours=7), "Asia/Ho_Chi_Minh")
VIETNAM_DEADLINE_ZONES = {"asia/ho_chi_minh", "asia/saigon", "+07:00", "utc+07:00",
                          "gmt+07:00", "utc+7", "gmt+7", "ict"}
SHEET_COLUMNS = (
    ("Application ID", "id"), ("Employer", "employer"), ("Program", "program"),
    ("Intake", "intake"), ("Program type", "program_type"), ("Stream", "stream"),
    ("Location", "location"), ("Requisition ID", "requisition_id"), ("Status", "status"),
    ("Public listing URL", "public_url"), ("Created (UTC)", "created_at"), ("Updated (UTC)", "updated_at"),
)


class TrackerError(Exception):
    pass


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def normalise(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def canonical_url(value):
    try:
        parts = urlsplit(value.strip())
        if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
            raise ValueError("expected an http(s) application URL")
        if parts.username is not None or parts.password is not None:
            raise ValueError("URLs must not contain credentials")
        parts.port  # Validate malformed ports as well.
    except ValueError as exc:
        raise TrackerError(f"Invalid URL: {exc}") from exc
    tracking = {"gclid", "fbclid", "msclkid", "_ga", "_gl"}
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.casefold().startswith("utm_") and k.casefold() not in tracking]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(),
                      parts.path or "/", urlencode(sorted(query)), parts.fragment))


def identity(employer, program, intake, stream="", location="", requisition_id=""):
    core = tuple(normalise(v) for v in (employer, program, intake))
    specifics = tuple(normalise(v) for v in (stream, location, requisition_id))
    return core + specifics if any(specifics) else core


def application_id(employer, program, intake, stream="", location="", requisition_id="", source_posting=None):
    key = identity(employer, program, intake, stream, location, requisition_id)
    scoped_key = {"identity": key, "source_posting": source_posting} if source_posting else key
    payload = json.dumps(scoped_key, ensure_ascii=False, sort_keys=True)
    return "app-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def spreadsheet_key(value):
    value = value.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]+", value):
        return value
    # Keep only the workbook ID. The gid for the verified tab is supplied separately.
    match = re.fullmatch(
        r"https://docs\.google\.com/spreadsheets/(?:u/\d+/)?d/([A-Za-z0-9_-]+)(?:[/?#][^\s]*)?",
        value,
    )
    if match:
        return match[1]
    raise TrackerError("Expected a Google spreadsheet ID or https://docs.google.com/spreadsheets/d/ link")


def validate_sheet_state(state, ids):
    if not isinstance(state, dict):
        raise ValueError("invalid Google Sheet binding")
    if not isinstance(state.get("spreadsheet_id"), str) or not re.fullmatch(r"[A-Za-z0-9_-]+", state["spreadsheet_id"]):
        raise ValueError("invalid bound spreadsheet ID")
    if type(state.get("sheet_id")) is not int or not 0 <= state["sheet_id"] <= 2147483647:
        raise ValueError("invalid bound sheet ID")
    if not isinstance(state.get("generation"), str) or not re.fullmatch(r"[a-f0-9]{32}", state["generation"]):
        raise ValueError("invalid Google Sheet binding generation")
    for key in ("deferred", "acknowledged"):
        versions = state.get(key)
        if not isinstance(versions, dict) or any(
            app not in ids or not isinstance(version, str) or not re.fullmatch(r"[a-f0-9]{64}", version)
            for app, version in versions.items()
        ):
            raise ValueError(f"invalid Google Sheet {key} revisions")


def valid_posting_scope(source):
    if not isinstance(source, dict):
        return False
    provider, board, identifier = (source.get(key) for key in ("provider", "board", "id"))
    return (
        isinstance(provider, str) and provider in DISCOVERY_PROVIDERS
        and isinstance(board, str) and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", board))
        and isinstance(identifier, str) and 0 < len(identifier) <= 256
        and all(not character.isspace() and ord(character) >= 32 for character in identifier)
    )


def read_store(directory):
    path = directory / STORE_NAME
    if not path.is_file():
        raise TrackerError("Tracker not found. Run init first; existing data will not be reset.")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError("unsupported schema_version")
        records = data.get("applications")
        if not isinstance(records, list):
            raise ValueError("applications must be an array")
        seen = set()
        for record in records:
            if not isinstance(record, dict):
                raise ValueError("application must be an object")
            for field in ("id", "employer", "program", "intake", "url", "canonical_url",
                          "created_at", "updated_at"):
                if not isinstance(record.get(field), str) or not record[field].strip():
                    raise ValueError(f"missing or invalid application field: {field}")
            for field in ("location", "program_type", "stream", "requisition_id", "confirmation",
                          "evidence_url", "evidence_file", "public_url"):
                if field in record and not isinstance(record[field], str):
                    raise ValueError(f"invalid application field: {field}")
            if "source_posting" in record and not valid_posting_scope(record["source_posting"]):
                raise ValueError("invalid source posting identity")
            if record["id"] in seen or not re.fullmatch(r"app-[a-f0-9]{16}", record["id"]):
                raise ValueError("duplicate or invalid application ID")
            seen.add(record["id"])
            if record.get("status") not in STATUSES or not isinstance(record.get("history"), list):
                raise ValueError("invalid status or history")
            if canonical_url(record["url"]) != record["canonical_url"]:
                raise ValueError("canonical URL does not match URL")
            if record.get("public_url"):
                canonical_url(record["public_url"])
            if record["status"] == "submitted" and not str(record.get("confirmation", "")).strip():
                raise ValueError("submitted record has no observed confirmation")
        if "google_sheet" in data:
            validate_sheet_state(data["google_sheet"], seen)
        return data
    except (ValueError, TypeError, RecursionError, TrackerError) as exc:
        raise TrackerError(f"Invalid tracker; left unchanged: {exc}") from exc


@contextmanager
def locked(directory):
    lock_path = directory / ".applications.lock"
    try:
        descriptor = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise TrackerError("Tracker is locked. Retry after the other writer finishes. If it crashed, "
                           "verify no writer is running before manually removing .applications.lock.") from exc
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump({"pid": os.getpid(), "created_at": now()}, handle)
        yield
    finally:
        lock_path.unlink()


def write_store(directory, data):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=directory,
                                         prefix=".applications-", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, directory / STORE_NAME)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def create_profile(directory):
    path = directory / "profile.json"
    if path.exists():
        if not path.is_file():
            raise TrackerError("profile.json exists and is not a regular file")
        return False
    template = Path(__file__).resolve().parents[1] / "assets" / "profile.template.json"
    data = template.read_bytes()
    try:
        handle = path.open("xb")
    except FileExistsError:
        return False
    created = os.fstat(handle.fileno())
    try:
        with handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except OSError:
        try:
            if os.path.samestat(created, path.lstat()):
                path.unlink()
        except FileNotFoundError:
            pass
        raise
    return True


def init(directory, with_profile=False):
    directory.mkdir(parents=True, exist_ok=True)
    with locked(directory):
        created = not (directory / STORE_NAME).exists()
        if created:
            write_store(directory, {"schema_version": 1, "applications": []})
            count = 0
        else:
            count = len(read_store(directory)["applications"])
        result = {"created": created, "count": count}
        if with_profile:
            result["profile_created"] = create_profile(directory)
        return result


def prepare_listing(employer, program, intake, url, location="", program_type="", stream="",
                    requisition_id="", public_url=""):
    for label, value in (("employer", employer), ("program", program), ("intake", intake)):
        if not isinstance(value, str) or not value.strip():
            raise TrackerError(f"{label} must not be empty")
    return {
        "employer": employer.strip(), "program": program.strip(), "intake": intake.strip(),
        "url": url.strip(), "canonical_url": canonical_url(url), "location": location,
        "program_type": program_type, "stream": stream, "requisition_id": requisition_id,
        **({"public_url": canonical_url(public_url)} if public_url else {}),
    }


def listing_identity(listing):
    return identity(listing["employer"], listing["program"], listing["intake"],
                    listing.get("stream", ""), listing.get("location", ""), listing.get("requisition_id", ""))


def find_duplicate(records, listing):
    key = listing_identity(listing)
    incoming_requisition = normalise(listing["requisition_id"])
    intake = normalise(listing["intake"])
    employer = normalise(listing["employer"])
    source = listing.get("source_posting")
    url_matches, requisition_matches = [], []
    for record in records:
        if normalise(record["intake"]) != intake:
            continue
        existing_requisition = normalise(record.get("requisition_id", ""))
        source_of_record = record.get("source_posting")
        if source and source == source_of_record:
            if existing_requisition and incoming_requisition and existing_requisition != incoming_requisition:
                raise TrackerError("The same source posting reports a different requisition ID. Verify the original listing.")
            return record
        if not source and not source_of_record and listing_identity(record) == key:
            return record
        if existing_requisition and incoming_requisition and existing_requisition != incoming_requisition:
            continue
        if not (source and source_of_record) and record["canonical_url"] == listing["canonical_url"]:
            url_matches.append(record)
        if existing_requisition and existing_requisition == incoming_requisition and normalise(record["employer"]) == employer:
            conflicting_context = any(
                record.get(field) and listing[field] and normalise(record[field]) != normalise(listing[field])
                for field in ("stream", "location")
            )
            if not conflicting_context:
                requisition_matches.append(record)
    matches = url_matches or requisition_matches
    if len(matches) > 1:
        raise TrackerError("Several applications match this listing. Identify the specific role URL, stream or location.")
    return next(iter(matches), None)


def add_listing(data, listing):
    duplicate = find_duplicate(data["applications"], listing)
    if duplicate is not None:
        changed = bool(listing.get("public_url") and not duplicate.get("public_url"))
        if changed:
            duplicate.update(public_url=listing["public_url"], updated_at=now())
        return {"created": False, "duplicate": True, "application": duplicate}, changed
    stamp = now()
    record = {
        "id": application_id(listing["employer"], listing["program"], listing["intake"],
                             listing["stream"], listing["location"], listing["requisition_id"],
                             listing.get("source_posting")),
        **listing,
        "status": "shortlisted", "created_at": stamp, "updated_at": stamp,
        "confirmation": "", "evidence_url": "", "history": [{"at": stamp, "status": "shortlisted"}],
    }
    data["applications"].append(record)
    return {"created": True, "duplicate": False, "application": record}, True


def add(directory, employer, program, intake, url, location="", program_type="", stream="", requisition_id="", public_url=""):
    listing = prepare_listing(employer, program, intake, url, location, program_type, stream, requisition_id, public_url)
    with locked(directory):
        data = read_store(directory)
        result, changed = add_listing(data, listing)
        if changed:
            write_store(directory, data)
        return result


def read_discovery_listings(input_file, posting_ids, intake):
    with input_file.open("rb") as handle:
        payload = handle.read(MAX_DISCOVERY_IMPORT_BYTES + 1)
    if len(payload) > MAX_DISCOVERY_IMPORT_BYTES:
        raise TrackerError("Discovery file must be at most 1 MiB")
    try:
        source = json.loads(payload)
    except (ValueError, RecursionError) as exc:
        raise TrackerError("Discovery file is not valid JSON") from exc
    if not isinstance(source, dict):
        raise TrackerError("Expected an export from discover_jobs.py")
    scope = {"provider": source.get("provider"), "board": source.get("board")}
    if not valid_posting_scope({**scope, "id": "candidate"}):
        raise TrackerError("Discovery export lacks a valid provider or board")
    scope["board"] = scope["board"].lower()
    jobs = source.get("jobs")
    if not isinstance(jobs, list) or len(jobs) > 100:
        raise TrackerError("Expected a jobs array of at most 100 entries")
    by_id = {}
    for job in jobs:
        identifier = job.get("source_posting_id") if isinstance(job, dict) else None
        if not valid_posting_scope({**scope, "id": identifier}) or identifier in by_id:
            raise TrackerError("Discovery entries must have unique source_posting_id strings")
        by_id[identifier] = job
    listings = []
    for identifier in dict.fromkeys(posting_ids):
        if identifier not in by_id:
            raise TrackerError("A requested --posting-id is absent from the discovery file")
        job = by_id[identifier]
        url = job.get("application_url")
        locations = job.get("locations")
        requisition = job.get("requisition_id")
        if not isinstance(url, str) or not url.strip() or not isinstance(locations, list) or any(
            not isinstance(location, str) for location in locations
        ) or (requisition is not None and not isinstance(requisition, str)):
            raise TrackerError("A selected discovery entry has invalid URL, locations or requisition ID")
        listing = prepare_listing(job.get("employer"), job.get("program"), intake, url,
                                  location=", ".join(locations), requisition_id=requisition or "")
        listings.append({**listing, "source_posting": {**scope, "id": identifier}})
    return listings


def import_discovery(directory, input_file, posting_ids, intake, dry_run=False):
    listings = read_discovery_listings(input_file, posting_ids, intake)
    with (nullcontext() if dry_run else locked(directory)):
        data = read_store(directory)
        results = [add_listing(data, listing)[0] for listing in listings]
        created = sum(result["created"] for result in results)
        if created and not dry_run:
            write_store(directory, data)
    return {"dry_run": dry_run, "created": created, "duplicates": len(results) - created,
            "applications": [{key: result["application"][key] for key in ("id", "employer", "program", "status")}
                             for result in results]}


def validate_transition(record, status, note, confirmation, evidence_url, evidence_file=""):
    previous = record["status"]
    if status == "submitted" and not (confirmation or record.get("confirmation", "")).strip():
        raise TrackerError("submitted requires --confirmation containing an observed portal receipt, "
                           "portal success message or authorised email send receipt; a click is insufficient.")
    has_reconciliation = bool(note.strip() and (evidence_url.strip() or evidence_file))
    if previous in UNRESOLVED and status in EDITABLE and not has_reconciliation:
        raise TrackerError("Unresolved submission: check the original submission channel before retrying. "
                           "Returning to an editable status requires --note and one of --evidence-url or --evidence-file "
                           "documenting that no application was received.")
    if previous in UNRESOLVED and status in FOLLOW_UP and not has_reconciliation:
        raise TrackerError("Resolving an uncertain submission requires --note and one of --evidence-url or --evidence-file.")
    if previous == "submitted" or previous in FOLLOW_UP:
        if status in EDITABLE or status in UNRESOLVED:
            raise TrackerError("A submitted or progressed application cannot be reset for resubmission.")
    if status == "submission-pending" and previous == "submission-pending":
        raise TrackerError("A submission attempt is already pending. Reconcile with the original channel before retrying.")
    if status == "submission-pending" and previous not in {"ready", "filled"}:
        raise TrackerError("Mark ready or filled before recording a submission attempt.")
    if status == "submission-unknown" and previous not in UNRESOLVED:
        if previous not in EDITABLE or not note.strip():
            raise TrackerError("submission-unknown requires a recorded submission-pending attempt, "
                               "or --note documenting a known prior interrupted attempt.")


def local_evidence_file(directory, identifier, evidence_file):
    workspace = directory.resolve()
    application = workspace / "applications" / identifier
    path = evidence_file if evidence_file.is_absolute() else application / evidence_file
    try:
        if application.resolve() != application:
            raise TrackerError("Use a regular application folder for local reconciliation evidence")
        path = path.resolve()
    except RuntimeError as exc:
        raise TrackerError("--evidence-file must resolve to a regular local file") from exc
    if not path.is_relative_to(application) or not path.is_file():
        raise TrackerError("--evidence-file must be an existing file in the application folder")
    return path.relative_to(workspace).as_posix()


def update(directory, identifier, status, note="", confirmation="", evidence_url="", expect_status=None, evidence_file=None):
    if status not in STATUSES:
        raise TrackerError("Unknown application status")
    if evidence_url:
        canonical_url(evidence_url)  # Validate without changing the actual evidence link.
    with locked(directory):
        data = read_store(directory)
        record = next((r for r in data["applications"] if r["id"] == identifier), None)
        if record is None:
            raise TrackerError("Application ID not found")
        if expect_status is not None and record["status"] != expect_status:
            raise TrackerError(f"Expected {expect_status} but found {record['status']}. Re-read the application before acting.")
        local_evidence = local_evidence_file(directory, identifier, evidence_file) if evidence_file is not None else ""
        validate_transition(record, status, note, confirmation, evidence_url, local_evidence)
        event = {"at": now(), "status": status}
        for key, value in (("note", note), ("confirmation", confirmation), ("evidence_url", evidence_url),
                           ("evidence_file", local_evidence)):
            if value:
                event[key] = value
                if key != "note":
                    record[key] = value
        record["status"] = status
        record["updated_at"] = event["at"]
        record["history"].append(event)
        write_store(directory, data)
        return {"application": record}


def safe_csv(value):
    value = str(value)
    formula_start = next(
        (character for character in value if not (character.isspace() or unicodedata.category(character) == "Cf")),
        "",
    )
    return "'" + value if formula_start in {"=", "+", "-", "@"} or value.startswith(("\t", "\r", "\n")) else value


def export_csv(directory, output, share_summary=False):
    records = read_store(directory)["applications"]
    fields = [key for _, key in SHEET_COLUMNS] if share_summary else [
        "id", "employer", "program", "intake", "program_type", "stream", "location", "requisition_id",
        "status", "url", "confirmation", "evidence_url", "created_at", "updated_at"
    ]
    if output.resolve() == (directory / STORE_NAME).resolve():
        raise TrackerError("CSV output must not replace the JSON tracker")
    # Exclusive creation protects previous exports and unrelated files.
    with output.open("x", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for record in records:
            writer.writerow({key: safe_csv(record.get(key, "")) for key in fields})
    return {"exported": len(records), "output": str(output.resolve())}


def read_deadline(directory, identifier):
    packet_path = directory / "applications" / identifier / "packet.json"
    try:
        packet = json.loads(packet_path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return None, "missing_packet"
    except (OSError, ValueError, RecursionError):
        return None, "unreadable_packet"
    if not isinstance(packet, dict) or packet.get("application_id") != identifier:
        return None, "packet_identity_mismatch"
    opportunity = packet.get("opportunity")
    deadline = opportunity.get("deadline") if isinstance(opportunity, dict) else None
    if not isinstance(deadline, dict):
        return None, "missing_deadline"
    return deadline, None


def iso_date(value):
    try:
        parsed = date.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed.isoformat() == value else None


def agenda(directory, days=7, as_of=None):
    """Summarise calendar day deadlines and unresolved attempts without changing records."""
    if not 0 <= days <= 90:
        raise TrackerError("--days must be from 0 to 90")
    today = datetime.now(VIETNAM_TIME).date() if as_of is None else iso_date(as_of)
    if today is None or (date.max - today).days < days:
        raise TrackerError("--as-of must be a YYYY-MM-DD date with room for the selected window")
    end = today + timedelta(days=days)
    dated, to_check, reconciliation = [], [], []
    for record in read_store(directory)["applications"]:
        item = {key: record[key] for key in ("id", "employer", "program", "status")}
        if record["status"] in UNRESOLVED:
            reconciliation.append(item)
        if record["status"] not in EDITABLE:
            continue
        deadline, issue = read_deadline(directory, record["id"])
        if issue:
            to_check.append({**item, "reason": issue})
            continue
        closing_date = iso_date(deadline.get("date"))
        zone = str(deadline.get("timezone") or "").strip().lower()
        source_url = deadline.get("source_url")
        rolling = deadline.get("rolling_or_early_close")
        rolling = rolling if type(rolling) is bool else None
        if not closing_date:
            issue = "rolling_or_early_close" if rolling and deadline.get("date") is None else "date_unverified"
        elif zone not in VIETNAM_DEADLINE_ZONES:
            issue = "timezone_unverified_or_outside_vietnam"
        elif not isinstance(source_url, str) or not source_url.strip():
            issue = "source_missing"
        else:
            try:
                canonical_url(source_url)
            except TrackerError:
                issue = "source_invalid"
        if issue:
            to_check.append({**item, "reason": issue})
            continue
        if closing_date < today:
            state = "past_date"
        elif closing_date == today:
            state = "today"
        elif closing_date <= end:
            state = "within_window"
        else:
            state = "later"
        closing_time = deadline.get("time")
        if not isinstance(closing_time, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?", closing_time):
            closing_time = None
        dated.append({
            **item,
            "deadline_date": closing_date.isoformat(),
            "deadline_time": closing_time,
            "state": state,
            "rolling_or_early_close": rolling,
        })
    dated.sort(key=lambda item: (item["deadline_date"], item["deadline_time"] or "24:00", item["id"]))
    return {
        "as_of": today.isoformat(),
        "through": end.isoformat(),
        "timezone": "Asia/Ho_Chi_Minh",
        "deadlines": dated,
        "needs_deadline_check": to_check,
        "reconcile_submissions": reconciliation,
    }


def sheet_destination(state):
    return {key: state[key] for key in ("spreadsheet_id", "sheet_id")}


def sheet_row(record, state):
    # Keep private notes, receipts, signed application links and applicant profile fields local.
    values = [record.get(field, "") for _, field in SHEET_COLUMNS]
    payload = json.dumps([state["generation"], values], ensure_ascii=False, separators=(",", ":"))
    revision = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return {"id": record["id"], "revision": revision, "values": values}


def sheet_bind(directory, spreadsheet_id, sheet_id, replace=False, include_existing=False, include_id=()):
    destination = {"spreadsheet_id": spreadsheet_key(spreadsheet_id), "sheet_id": sheet_id}
    if type(sheet_id) is not int or not 0 <= sheet_id <= 2147483647:
        raise TrackerError("Expected the non-negative numeric Google tab ID (gid)")
    with locked(directory):
        data = read_store(directory)
        records = data["applications"]
        selected = set(include_id)
        if selected.difference(record["id"] for record in records):
            raise TrackerError("Application ID not found")
        state = data.get("google_sheet")
        changed = state is None or sheet_destination(state) != destination
        if changed:
            if state is not None and not replace:
                raise TrackerError("A different Google Sheet is bound; use --replace to change the destination")
            state = dict(destination, generation=uuid.uuid4().hex, acknowledged={}, deferred={})
            data["google_sheet"] = state
            if not include_existing:
                state["deferred"] = {r["id"]: sheet_row(r, state)["revision"] for r in records}
        if include_existing:
            selected.update(state["deferred"])
        for identifier in selected:
            if identifier in state["deferred"]:
                del state["deferred"][identifier]
                changed = True
        if changed:
            write_store(directory, data)
        return {"binding": destination, "changed": changed}


def sheet_unbind(directory):
    with locked(directory):
        data = read_store(directory)
        changed = data.pop("google_sheet", None) is not None
        if changed:
            write_store(directory, data)
        return {"binding": None, "changed": changed}


def sheet_pending(directory, identifier=None, audit=False):
    data = read_store(directory)
    state = data.get("google_sheet")
    result = {"binding": sheet_destination(state) if state else None,
              "headers": [title for title, _ in SHEET_COLUMNS], "rows": []}
    if state is None:
        return result
    records = data["applications"]
    if identifier:
        records = [r for r in records if r["id"] == identifier]
        if not records:
            raise TrackerError("Application ID not found")
    for record in records:
        row = sheet_row(record, state)
        deferred = state["deferred"].get(row["id"]) == row["revision"]
        acknowledged = state["acknowledged"].get(row["id"]) == row["revision"]
        if not deferred and (audit or not acknowledged):
            result["rows"].append(row)
    return result


def sheet_ack(directory, identifier, revision):
    if not re.fullmatch(r"[a-f0-9]{64}", revision):
        raise TrackerError("Expected a sheet revision returned by sheet-pending")
    with locked(directory):
        data = read_store(directory)
        state = data.get("google_sheet")
        if not state:
            raise TrackerError("No Google Sheet is bound")
        record = next((r for r in data["applications"] if r["id"] == identifier), None)
        if record is None:
            raise TrackerError("Application ID not found")
        current = sheet_row(record, state)["revision"]
        if revision != current:
            # A late remote write could have overwritten even a previously verified row.
            if state["acknowledged"].pop(identifier, None) is not None:
                write_store(directory, data)
            raise TrackerError("Stale sheet revision or changed binding; re-read the pending row and verify the target")
        if state["deferred"].get(identifier) == revision:
            raise TrackerError("Existing application has not been selected for Google Sheets")
        if state["acknowledged"].get(identifier) != revision:
            state["acknowledged"][identifier] = revision
            state["deferred"].pop(identifier, None)
            write_store(directory, data)
        return {"id": identifier, "acknowledged": True}


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    subcommands = cli.add_subparsers(dest="command", required=True)
    for name, help_text in (("init", "Create an empty tracker without overwriting existing data"),
                            ("add", "Add a listing; return existing record on a duplicate"),
                            ("import-discovery", "Shortlist selected postings from a local discover_jobs.py export"),
                            ("list", "Read applications, optionally filtered by status"),
                            ("agenda", "Review Vietnam calendar deadlines and unresolved submission attempts"),
                            ("update", "Record status and observed evidence; never submits forms"),
                            ("export", "Create a new CSV file; existing files are preserved"),
                            ("sheet-bind", "Bind the workspace to a verified Google spreadsheet and tab"),
                            ("sheet-unbind", "Stop mirroring this workspace; keep local applications and existing sheet rows"),
                            ("sheet-pending", "List literal sheet rows that still need remote verification"),
                            ("sheet-ack", "Acknowledge one revision after remote readback")):
        command = subcommands.add_parser(name, help=help_text)
        command.add_argument("--directory", required=True, type=Path, help="Local application workspace")
        if name == "init":
            command.add_argument("--with-profile", action="store_true", help="Create a blank Vietnam profile when missing")
        elif name == "add":
            for field in ("employer", "program", "intake", "url"):
                command.add_argument("--" + field, required=True)
            for field in ("location", "program-type", "stream", "requisition-id"):
                command.add_argument("--" + field, default="")
            command.add_argument("--public-url", default="", help="Verified public job listing URL for Google Sheets")
        elif name == "import-discovery":
            command.add_argument("--input", dest="input_file", required=True, type=Path, help="Local JSON discovery export")
            command.add_argument("--posting-id", dest="posting_ids", action="append", required=True,
                                 help="Selected source_posting_id; repeat to select multiple postings")
            command.add_argument("--intake", required=True, help="Tracker intake label for the selected postings")
            command.add_argument("--dry-run", action="store_true", help="Preview the changes without writing")
        elif name == "list":
            command.add_argument("--status", choices=STATUSES)
        elif name == "agenda":
            command.add_argument("--days", type=int, default=7, help="Days after today covered by the window (0–90)")
            command.add_argument("--as-of", help="Override the Vietnam calendar date (YYYY-MM-DD)")
        elif name == "update":
            command.add_argument("--id", dest="identifier", required=True)
            command.add_argument("--status", choices=STATUSES, required=True)
            command.add_argument("--expect-status", choices=STATUSES, help="Update only if the stored status still matches")
            command.add_argument("--note", default="", help="Observed change, known prior interrupted attempt, or reconciliation details")
            command.add_argument("--confirmation", default="", help="Observed portal confirmation or authorised email send receipt")
            command.add_argument("--evidence-url", default="", help="Portal, confirmation page, or authorised email receipt URL")
            command.add_argument("--evidence-file", type=Path, help="Existing evidence file relative to the application folder")
        elif name == "export":
            command.add_argument("--output", type=Path, required=True)
            command.add_argument("--share-summary", action="store_true", help="Export only the summary columns used by Sheets")
        elif name == "sheet-bind":
            command.add_argument("--spreadsheet-id", required=True, help="Google spreadsheet ID or link")
            command.add_argument("--sheet-id", required=True, type=int, help="Numeric tab ID (gid)")
            command.add_argument("--replace", action="store_true", help="Switch this workspace to a different destination")
            command.add_argument("--include-existing", action="store_true", help="Backfill all historical applications")
            command.add_argument("--include-id", action="append", default=[], help="Include an existing application by ID")
        elif name == "sheet-pending":
            command.add_argument("--id", dest="identifier", help="Only inspect pending work for this application")
            command.add_argument("--audit", action="store_true", help="Include previously acknowledged rows for remote reconciliation")
        elif name == "sheet-ack":
            command.add_argument("--id", dest="identifier", required=True)
            command.add_argument("--revision", required=True)
    return cli


def main(argv=None):
    args = vars(parser().parse_args(argv))
    command = args.pop("command")
    try:
        if command == "list":
            records = read_store(args["directory"])["applications"]
            if args["status"]:
                records = [r for r in records if r["status"] == args["status"]]
            result = {"applications": records}
        else:
            operation = {"init": init, "add": add, "import-discovery": import_discovery,
                         "agenda": agenda, "update": update, "export": export_csv,
                         "sheet-bind": sheet_bind, "sheet-unbind": sheet_unbind,
                         "sheet-pending": sheet_pending, "sheet-ack": sheet_ack}[command]
            result = operation(**args)
        print(json.dumps(result, ensure_ascii=True))
        return 0
    except (TrackerError, OSError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
