#!/usr/bin/env python3
"""Tìm tin tuyển dụng Việt Nam từ bảng việc làm công khai của Greenhouse, Lever hoặc Ashby."""

import argparse
from datetime import datetime, timezone
from functools import partial
import http.client
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


ENDPOINTS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{board}/jobs",
    "lever": "https://api.lever.co/v0/postings/{board}?mode=json",
    "lever-eu": "https://api.eu.lever.co/v0/postings/{board}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{board}",
}
LEVER_HOSTS = {"jobs.lever.co", "jobs.eu.lever.co"}
ASHBY_JOB_PATH = re.compile(
    r"/(?P<board>[A-Za-z0-9_-]+)/(?P<id>[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"
    r"(?P<apply>/application)?/?", re.I
)
VIETNAM_PLACES = (
    "viet nam", "vietnam", "ho chi minh", "hcmc", "tp hcm", "tphcm", "sai gon", "saigon",
    "ha noi", "hanoi", "da nang", "danang", "hai phong", "haiphong", "can tho", "cantho",
    "hue", "bac ninh", "binh duong", "dong nai", "khanh hoa", "quang ninh", "quy nhon",
)
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
NETWORK_TIMEOUT = 15


class DiscoveryError(Exception):
    pass


class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def normalize(value):
    decomposed = unicodedata.normalize("NFKD", value.casefold().replace("đ", "d"))
    letters = "".join(character for character in decomposed if not unicodedata.combining(character))
    return " ".join(re.findall(r"[^\W_]+", letters))


def clean_text(value):
    return value.strip() if isinstance(value, str) and value.strip() else None


def identifier(value):
    if type(value) is int and value > 0:
        return str(value)
    return clean_text(value)


def board_slug(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", value):
        raise argparse.ArgumentTypeError("Mã bảng chỉ dùng chữ cái Latin, chữ số, dấu - hoặc _.")
    return value


def search_text(value):
    if len(value) > 160 or not normalize(value):
        raise argparse.ArgumentTypeError("Nhập từ khóa có chữ hoặc số, tối đa 160 ký tự.")
    return value.strip()


def public_url(value, hosts=None):
    if not isinstance(value, str) or any(char.isspace() or ord(char) < 32 or char == "\\" for char in value):
        return None
    try:
        parts = urlsplit(value)
        if (parts.scheme != "https" or not parts.hostname or parts.port not in (None, 443)
                or parts.username is not None or parts.password is not None):
            return None
    except ValueError:
        return None
    return value if hosts is None or parts.hostname in hosts else None


def fetch_json(url):
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "AutoApplyVN-discovery"}, method="GET")
    opener = build_opener(RejectRedirects())
    try:
        with opener.open(request, timeout=NETWORK_TIMEOUT) as response:
            payload = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as exc:
        with exc:
            if exc.code == 404:
                raise DiscoveryError("Không tìm thấy bảng việc làm. Kiểm tra nhà cung cấp và mã bảng.") from exc
            if exc.code == 429:
                raise DiscoveryError("Nguồn đang giới hạn truy cập (HTTP 429). Thử lại sau.") from exc
            raise DiscoveryError(f"Nguồn không trả về danh sách công khai (HTTP {exc.code}).") from exc
    except (OSError, URLError, http.client.HTTPException) as exc:
        raise DiscoveryError("Không đọc được nguồn tuyển dụng. Kiểm tra kết nối và thử lại.") from exc
    if len(payload) > MAX_RESPONSE_BYTES:
        raise DiscoveryError("Phản hồi vượt giới hạn 8 MiB. Hãy mở bảng tuyển dụng của công ty trong trình duyệt.")
    try:
        return json.loads(payload)
    except (ValueError, RecursionError) as exc:
        raise DiscoveryError("Nguồn trả về dữ liệu JSON không hợp lệ.") from exc


def locations_for(primary, multiple):
    locations = [primary]
    if isinstance(multiple, list):
        locations.extend(multiple)
    return list(dict.fromkeys(location for value in locations if (location := clean_text(value))))


def location_match(job, phrases, match_vietnam_country):
    for field, locations in (("location", job["locations"]), ("postal_location", job.get("postal_locations", []))):
        for location in locations:
            normalized = f" {normalize(location)} "
            if any(phrase in normalized for phrase in phrases):
                return {"field": field, "value": location}
    if match_vietnam_country and job["country_code"] == "VN":
        return {"field": "country_code", "value": "VN"}
    return None


def greenhouse_job(record):
    location = record.get("location")
    listing_url = public_url(record.get("absolute_url"))
    internal_id = record.get("internal_job_id")
    return {
        "source_posting_id": identifier(record.get("id")),
        "program": clean_text(record.get("title")),
        "requisition_id": identifier(record.get("requisition_id")),
        "locations": locations_for(location.get("name") if isinstance(location, dict) else None, None),
        "country_code": None,
        "workplace_type": None,
        "employment_type": None,
        "posting_kind": "prospect" if "internal_job_id" in record and internal_id is None else "unspecified",
        "posting_language": clean_text(record.get("language")),
        "application_url": listing_url,
        "discovery_urls": [listing_url] if listing_url else [],
        "deadline_source_text": clean_text(record.get("application_deadline")),
    }


def lever_posting_url(value, board, posting_id, *, application=False):
    url = public_url(value, LEVER_HOSTS)
    if url is None or posting_id is None:
        return None
    parts = urlsplit(url).path.strip("/").casefold().split("/")
    expected = [board.casefold(), posting_id.casefold()]
    if application:
        expected.append("apply")
    return url if parts == expected else None


def lever_job(record, board):
    categories = record.get("categories")
    if not isinstance(categories, dict):
        categories = {}
    posting_id = identifier(record.get("id"))
    listing_url = lever_posting_url(record.get("hostedUrl"), board, posting_id)
    application_url = lever_posting_url(record.get("applyUrl"), board, posting_id, application=True) or listing_url
    return {
        "source_posting_id": posting_id,
        "program": clean_text(record.get("text")),
        "requisition_id": None,
        "locations": locations_for(categories.get("location"), categories.get("allLocations")),
        "country_code": clean_text(record.get("country")),
        "workplace_type": clean_text(record.get("workplaceType")),
        "employment_type": clean_text(categories.get("commitment")),
        "posting_kind": "unspecified",
        "posting_language": None,
        "application_url": application_url,
        "discovery_urls": [listing_url] if listing_url else [],
        "deadline_source_text": None,
    }


def ashby_posting_url(value, board, *, application=False):
    url = public_url(value, {"jobs.ashbyhq.com"})
    match = ASHBY_JOB_PATH.fullmatch(urlsplit(url).path) if url else None
    if not match or match["board"].casefold() != board.casefold() or bool(match["apply"]) != application:
        return None, None
    return url, match["id"].lower()


def ashby_address(address):
    if not isinstance(address, dict):
        return {}
    postal = address.get("postalAddress")
    return postal if isinstance(postal, dict) else address


def ashby_job(record, board):
    listing_url, posting_id = ashby_posting_url(record.get("jobUrl"), board)
    apply_url, apply_id = ashby_posting_url(record.get("applyUrl"), board, application=True)
    places = [(record.get("location"), ashby_address(record.get("address")))]
    secondary = record.get("secondaryLocations")
    if isinstance(secondary, list):
        places.extend((item.get("location"), ashby_address(item.get("address")))
                      for item in secondary if isinstance(item, dict))
    place_names, postal_names, countries = [], [], set()
    for label, address in places:
        locality = clean_text(address.get("addressLocality"))
        region = clean_text(address.get("addressRegion"))
        country = clean_text(address.get("addressCountry"))
        place_names.append(clean_text(label) or locality or region or country)
        postal_names.extend((locality, region, country))
        if country:
            countries.add(normalize(country))
    return {
        "source_posting_id": posting_id,
        "program": clean_text(record.get("title")),
        "requisition_id": None,
        "locations": locations_for(None, place_names),
        "postal_locations": locations_for(None, postal_names),
        "country_code": "VN" if {"vn", "vnm", "viet nam", "vietnam"}.intersection(countries) else None,
        "workplace_type": clean_text(record.get("workplaceType")),
        "employment_type": clean_text(record.get("employmentType")),
        "posting_kind": "unspecified",
        "posting_language": None,
        "application_url": (apply_url if apply_id == posting_id else None) or listing_url,
        "discovery_urls": [listing_url] if listing_url else [],
        "deadline_source_text": None,
    }


def discover(provider, board, employer, terms, keyword, limit):
    url = ENDPOINTS[provider].format(board=board)
    data = fetch_json(url)
    if provider == "ashby":
        records = data.get("jobs") if isinstance(data, dict) else None
        if isinstance(records, list):
            # Ashby includes postings intended to be accessed only through a known direct link.
            records = [item for item in records if isinstance(item, dict) and item.get("isListed") is True]
        parse_job = partial(ashby_job, board=board)
    elif provider == "greenhouse":
        records = data.get("jobs") if isinstance(data, dict) else None
        parse_job = greenhouse_job
    else:
        records = data
        parse_job = partial(lever_job, board=board)
    if not isinstance(records, list):
        raise DiscoveryError("Cấu trúc danh sách của nguồn đã thay đổi hoặc bảng không còn công khai.")

    checked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    keywords = (keyword,) if isinstance(keyword, str) and keyword else (keyword or ())
    keyword_phrases = tuple(f" {normalize(term)} " for term in keywords)
    location_phrases = tuple(f" {normalize(term)} " for term in (terms or VIETNAM_PLACES))
    seen = set()
    jobs = []
    matched_postings = 0
    unusable_postings = 0
    for record in records:
        job = parse_job(record) if isinstance(record, dict) else {}
        posting_id = job.get("source_posting_id")
        if not (posting_id and job.get("program") and job.get("application_url")):
            unusable_postings += 1
            continue
        if posting_id in seen:
            continue
        seen.add(posting_id)
        match = location_match(job, location_phrases, match_vietnam_country=not terms)
        if not match:
            continue
        if keyword_phrases:
            normalized_title = f" {normalize(job['program'])} "
            if not any(phrase in normalized_title for phrase in keyword_phrases):
                continue
        matched_postings += 1
        if len(jobs) < limit:
            jobs.append({**job, "employer": employer, "location_match": match,
                         "live_state": "unverified", "checked_at": checked_at})
    return {
        "provider": provider,
        "board": board,
        "source_url": url,
        "checked_at": checked_at,
        "board_postings": len(records),
        "unusable_postings": unusable_postings,
        "matched_postings": matched_postings,
        "jobs": jobs,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=ENDPOINTS, help="Nhà cung cấp bảng tuyển dụng")
    parser.add_argument("board", type=board_slug, help="Mã bảng công khai trên trang tuyển dụng của công ty")
    parser.add_argument("--employer", type=search_text, required=True, help="Tên công ty để ghi vào kết quả")
    parser.add_argument("--location", action="append", type=search_text, default=[],
                        help="Thay bộ lọc Việt Nam mặc định. Lặp lại để khớp một trong các địa điểm")
    parser.add_argument("--keyword", action="append", type=search_text,
                        help="Khớp nguyên từ hoặc cụm từ trong chức danh. Lặp lại để khớp một trong các cụm")
    parser.add_argument("--limit", type=int, default=20, metavar="1-100", help="Số kết quả tối đa (mặc định 20)")
    parser.add_argument("--output", type=Path, metavar="PATH", help="Ghi kết quả vào tệp JSON UTF-8 mới")
    args = parser.parse_args(argv)
    if not 1 <= args.limit <= 100:
        parser.error("--limit phải từ 1 đến 100.")
    try:
        result = discover(args.provider, args.board, args.employer, args.location, args.keyword, args.limit)
    except DiscoveryError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if args.output is None:
        # Escape non-ASCII characters when the output encoding might lack Vietnamese characters.
        ensure_ascii = not (sys.stdout.encoding or "").lower().startswith("utf")
        print(json.dumps(result, ensure_ascii=ensure_ascii, indent=2))
    else:
        try:
            payload = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            with args.output.open("xb") as output:
                output.write(payload)
        except FileExistsError:
            print("Tệp đầu ra đã tồn tại. Hãy chọn đường dẫn mới.", file=sys.stderr)
            return 1
        except (OSError, UnicodeError) as exc:
            print(f"Không ghi được tệp đầu ra. {exc}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
