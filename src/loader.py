"""loader.py - Read 311 CSV, parse timestamps, and record malformed dates."""
import csv
import os
import sys
from datetime import datetime

from models import ServiceRequest

DATE_FORMAT = "%m/%d/%Y %I:%M:%S %p"

COL_KEY = "Unique Key"
COL_CREATED = "Created Date"
COL_CLOSED = "Closed Date"
COL_AGENCY = "Agency"
COL_COMPLAINT = "Complaint Type"
COL_COMPLAINT_ALT = "Problem (formerly Complaint Type)"
COL_STATUS = "Status"
COL_BOROUGH = "Borough"


def parse_date(text: str | None) -> datetime | None:
    """Convert string to datetime.
    - Empty/None -> None (e.g., request not yet closed).
    - Wrong format -> raise ValueError for caller to record.
    """
    cleaned = (text or "").strip()
    if not cleaned:
        return None
    return datetime.strptime(cleaned, DATE_FORMAT)


def iter_requests(path: str):
    """Stream CSV rows as (line_no, ServiceRequest, row_malformed_timestamps)."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, restval="")
        if not reader.fieldnames:
            raise ValueError(f"CSV file is empty or missing header: {path}")

        field_set = set(reader.fieldnames)
        missing_core = [c for c in (COL_KEY, COL_CREATED) if c not in field_set]
        if missing_core:
            raise ValueError(
                f"CSV missing required columns {missing_core}. Found: {reader.fieldnames}"
            )

        for line_no, row in enumerate(reader, start=2):
            key = (row.get(COL_KEY) or "").strip()
            dates: dict[str, datetime | None] = {}
            row_bad_dates: list[tuple[int, str, str, str]] = []

            for col in (COL_CREATED, COL_CLOSED):
                raw = row.get(col) or ""
                try:
                    dates[col] = parse_date(raw)
                except ValueError:
                    dates[col] = None
                    row_bad_dates.append((line_no, key, col, raw))

            complaint = (
                row.get(COL_COMPLAINT_ALT) or row.get(COL_COMPLAINT) or ""
            ).strip()

            req = ServiceRequest(
                unique_key=key,
                created=dates[COL_CREATED],
                closed=dates[COL_CLOSED],
                agency=(row.get(COL_AGENCY) or "").strip(),
                complaint_type=complaint,
                status=(row.get(COL_STATUS) or "").strip(),
                borough=(row.get(COL_BOROUGH) or "").strip(),
            )
            yield line_no, req, row_bad_dates


def load_requests(path: str):
    """Read entire CSV, return (requests, issues)."""
    requests: list[ServiceRequest] = []
    issues: dict[str, list[tuple[int, str, str, str]]] = {"malformed_timestamps": []}

    for _, req, row_bad_dates in iter_requests(path):
        requests.append(req)
        if row_bad_dates:
            issues["malformed_timestamps"].extend(row_bad_dates)

    return requests, issues


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/sample.csv"
    if not os.path.exists(path):
        sys.exit(f"File not found: {path}")

    requests, issues = load_requests(path)
    print(f"Read {len(requests)} records")
    bad = issues["malformed_timestamps"]
    print(f"Malformed timestamps: {len(bad)}")
    for line_no, key, col, raw in bad[:10]:
        print(f"  line {line_no} | ID {key} | {col} | {raw!r}")

    for r in requests[:3]:
        hours = r.closure_hours
        shown = f"{hours:.2f} hours" if hours is not None else "not calculable"
        print(f"{r} -> {shown}")