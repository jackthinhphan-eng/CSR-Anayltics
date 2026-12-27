# Read CSV, parse dates (step 4)
"""loader.py - Read file CSV 311, parse date and time, record errors."""
import csv
import sys
from datetime import datetime

from models import ServiceRequest

DATE_FORMAT = "%m/%d/%Y %I:%M:%S %p"

COL_KEY = "Unique Key"
COL_CREATED = "Created Date"
COL_CLOSED = "Closed Date"
COL_AGENCY = "Agency"
COL_COMPLAINT = "Complaint Type"
COL_STATUS = "Status"
COL_BOROUGH = "Borough"


def parse_date(text):
    """Convert string to datetime.
    - Empty string -> None (normal, e.g., request not closed).
    - Wrong format -> raise ValueError for caller to record error.
    """
    text = text.strip()
    if text == "":
        return None
    return datetime.strptime(text, DATE_FORMAT)


def load_requests(path):
    """Read CSV, return (requests, issues).
    requests: list of ServiceRequest
    issues:   dict containing issues detected during reading,
              used for quality report in step 5.
    """
    requests = []
    issues = {"malformed_timestamps": []}

    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for line_no, row in enumerate(reader, start=2):
            key = row.get(COL_KEY, "").strip()

            dates = {}
            for col in (COL_CREATED, COL_CLOSED):
                raw = row.get(col, "")
                try:
                    dates[col] = parse_date(raw)
                except ValueError:
                    dates[col] = None  # giữ bản ghi, chỉ bỏ ngày bị lỗi
                    issues["malformed_timestamps"].append(
                        (line_no, key, col, raw)
                    )

            requests.append(ServiceRequest(
                unique_key=key,
                created=dates[COL_CREATED],
                closed=dates[COL_CLOSED],
                agency=row.get(COL_AGENCY, "").strip(),
                complaint_type=(row.get("Problem (formerly Complaint Type)") or row.get(COL_COMPLAINT) or "").strip(),
                status=row.get(COL_STATUS, "").strip(),
                borough=row.get(COL_BOROUGH, "").strip(),
            ))

    return requests, issues


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/sample.csv"
    requests, issues = load_requests(path)

    print(f"Read {len(requests)} records")
    bad = issues["malformed_timestamps"]
    print(f"Malformed timestamps: {len(bad)}")
    for line_no, key, col, raw in bad:
        print(f"  line {line_no} | ID {key} | {col} | {raw!r}")

    for r in requests[:3]:
        hours = r.closure_hours
        shown = f"{hours:.2f} hours" if hours is not None else "not calculable"
        print(f"{r} -> {shown}")