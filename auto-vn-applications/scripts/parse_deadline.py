#!/usr/bin/env python3
"""Đọc ngày, giờ và múi giờ được ghi trong một trích đoạn hạn nộp."""

import argparse
from datetime import date, time
import json
import re
import sys
import unicodedata

from check_packet import is_web_url


DATE_PATTERNS = (
    re.compile(r"(?<!\d)(?<![0-9][/.])(?P<year>[0-9]{4})(?P<sep>[-/.])"
               r"(?P<month>[0-9]{2})(?P=sep)(?P<day>[0-9]{2})(?!\d|[/.]\d)"),
    re.compile(r"(?<!\d)(?<![0-9][/.])(?P<day>[0-9]{1,2})(?P<sep>[-/.])"
               r"(?P<month>[0-9]{1,2})(?P=sep)(?P<year>[0-9]{4})(?!\d|[/.]\d)"),
    re.compile(r"\bngay\s+(?P<day>[0-9]{1,2})\s+thang\s+(?P<month>[0-9]{1,2})\s+nam\s+(?P<year>[0-9]{4})\b"),
)
TIME_PATTERN = re.compile(
    r"(?<![0-9:])(?P<hour>[0-9]{1,2})(?::(?P<minute>[0-9]{2})(?::(?P<second>[0-9]{2}))?"
    r"|\s*h(?:[ \t]*(?P<hminute>[0-9]{2})(?![0-9/.-])|\b))\s*(?P<period>am\b|pm\b)?(?![0-9:])"
)
WORD_TIME_PATTERN = re.compile(r"\bluc\s+(?P<hour>[0-9]{1,2})\s+gio\b"
                               r"(?:\s+(?P<minute>[0-9]{1,2})(?![0-9/.-]))?")
WORD_TIME_BEFORE_DATE = re.compile(
    r"\b(?P<hour>[0-9]{1,2})\s+gio\b(?:\s+(?P<minute>[0-9]{1,2})(?![0-9/.-]))?"
    r"(?:\s+phut\b)?\s+(?=ngay\s+[0-9]|[0-9]{1,2}[/.][0-9])"
)
NAMED_OFFSET = re.compile(r"\b(?:utc|gmt)\s*([+-])\s*([0-9]{1,2})(?::?([0-9]{2}))?(?![0-9:])")
TIME_OFFSET = re.compile(
    r"(?:(?<=t[0-9]{2}:[0-9]{2})|(?<=t[0-9]{2}:[0-9]{2}:[0-9]{2}))"
    r"([+-])([0-9]{2}):([0-9]{2})(?![0-9:])"
)
VIETNAM_NAME = re.compile(r"\b(?:asia/(?:ho_chi_minh|saigon)|ict|gio viet nam)\b")
UTC_NAME = re.compile(r"\b(?:utc|gmt)\b(?!\s*[+-])|(?<=[0-9])z\b")
ROLLING_NOTICE = re.compile(r"\b(?:den khi tuyen du|tuyen den khi du|co the dong som|co the ket thuc som|rolling basis|until filled)\b")
VIETNAM_ZONE = "Asia/Ho_Chi_Minh"


def normalize(value):
    decomposed = unicodedata.normalize("NFKD", value.casefold().replace("đ", "d"))
    return "".join(character for character in decomposed if not unicodedata.combining(character))


def date_values(text):
    for pattern in DATE_PATTERNS:
        for match in pattern.finditer(text):
            yield date(*(int(match[name]) for name in ("year", "month", "day"))).isoformat()


def time_values(text):
    for match in TIME_PATTERN.finditer(text):
        hour = int(match["hour"])
        period = match["period"]
        if period is not None:
            if not 1 <= hour <= 12:
                raise ValueError("Invalid 12-hour time")
            hour = hour % 12 + (12 if period == "pm" else 0)
        minute = int(match["minute"] or match["hminute"] or 0)
        second = int(match["second"] or 0)
        yield time(hour, minute, second).isoformat(timespec="seconds" if match["second"] else "minutes")
    for pattern in (WORD_TIME_PATTERN, WORD_TIME_BEFORE_DATE):
        for match in pattern.finditer(text):
            yield time(int(match["hour"]), int(match["minute"] or 0)).isoformat(timespec="minutes")


def offset_value(sign, hours, minutes):
    hours, minutes = int(hours), int(minutes or 0)
    if hours > 23 or minutes > 59:
        raise ValueError("Invalid UTC offset")
    if sign == "+" and hours == 7 and minutes == 0:
        return VIETNAM_ZONE
    if hours == minutes == 0:
        return "UTC"
    return f"{sign}{hours:02d}:{minutes:02d}"


def read_zones(text):
    zones = set()
    for pattern in (NAMED_OFFSET, TIME_OFFSET):
        for match in pattern.finditer(text):
            zones.add(offset_value(*match.groups()))
        text = pattern.sub(" ", text)
    if VIETNAM_NAME.search(text):
        zones.add(VIETNAM_ZONE)
    if UTC_NAME.search(text):
        zones.add("UTC")
    return zones, text


def declared_zone(value):
    plain = normalize(value).strip()
    if VIETNAM_NAME.fullmatch(plain):
        return VIETNAM_ZONE
    if plain in ("utc", "gmt"):
        return "UTC"
    offset = NAMED_OFFSET.fullmatch(plain) or re.fullmatch(r"([+-])([0-9]{2}):([0-9]{2})", plain)
    if offset:
        return offset_value(*offset.groups())
    if re.fullmatch(r"[A-Za-z_]+(?:/[A-Za-z0-9_+-]+)+", value):
        return value
    raise ValueError("Expected an IANA zone name or a numeric UTC offset")


def parse_deadline(text, source_url, source_timezone=None):
    plain = normalize(text)
    issues = []

    def unique(values, label, required=False):
        try:
            parsed = set(values)
        except ValueError:
            issues.append(f"invalid_{label}")
            return None
        if len(parsed) > 1:
            issues.append(f"multiple_{label}_values")
        elif parsed:
            return parsed.pop()
        elif required:
            issues.append(f"{label}_not_explicit")
        return None

    try:
        zones, without_offsets = read_zones(plain)
    except ValueError:
        zones, without_offsets = set(), NAMED_OFFSET.sub(" ", TIME_OFFSET.sub(" ", plain))
        issues.append("invalid_timezone")
    if source_timezone:
        zones.add(declared_zone(source_timezone))
    zone = None if "invalid_timezone" in issues else unique(zones, "timezone", required=True)
    closing_date = unique(date_values(plain), "date", required=True)
    closing_time = unique(time_values(without_offsets), "time")

    return {
        "deadline": {
            "original_text": text,
            "date": closing_date,
            "time": closing_time,
            "timezone": zone,
            "source_url": source_url,
            "rolling_or_early_close": True if ROLLING_NOTICE.search(plain) else None,
        },
        "issues": issues,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", help="Trích đoạn mô tả hạn nộp, có thể gồm nhiều dòng")
    parser.add_argument("--source-url", required=True, help="Link HTTP(S) của tin hoặc thông báo đã đọc")
    parser.add_argument("--source-timezone", help="Múi giờ nếu nguồn xác nhận riêng, ví dụ Asia/Ho_Chi_Minh")
    args = parser.parse_args(argv)
    if not args.text.strip() or len(args.text) > 4000:
        parser.error("Cần trích đoạn từ 1 đến 4.000 ký tự.")
    if not is_web_url(args.source_url):
        parser.error("--source-url cần là link HTTP(S) hợp lệ.")
    try:
        result = parse_deadline(args.text, args.source_url, args.source_timezone)
    except ValueError:
        parser.error("--source-timezone cần tên múi giờ IANA hoặc độ lệch UTC hợp lệ.")
    encoding = (sys.stdout.encoding or "").lower()
    print(json.dumps(result, ensure_ascii=not encoding.startswith("utf"), indent=2))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
