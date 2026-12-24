import argparse
from collections import Counter
import csv
from datetime import datetime
import os
import numpy as np


def resolve_default_output_dir(script_dir: str) -> str:
    env_out = os.environ.get("NYC311_OUTPUT_DIR", "").strip()
    if env_out:
        return env_out

    home_dir = os.path.expanduser("~")
    my_onedrive_desktop = os.path.join(home_dir, "OneDrive", "Máy tính")
    if os.path.basename(home_dir).lower() == "nguye" and os.path.isdir(my_onedrive_desktop):
        return os.path.join(my_onedrive_desktop, "outputs")

    return os.path.join(script_dir, "outputs")


class ServiceRequest:
    """Class representing a single NYC 311 service request record."""

    DATE_FORMATS = (
        "%m/%d/%Y %I:%M:%S %p",
        "%Y-%m-%d %H:%M:%S",
        "%m/%d/%Y %H:%M:%S",
    )

    def __init__(self, row: dict):
        self.unique_key = (
            row.get("Unique Key") or row.get("Request ID") or ""
        ).strip()
        self.created_date_str = (row.get("Created Date") or "").strip()
        self.closed_date_str = (row.get("Closed Date") or "").strip()
        self.agency = (row.get("Agency") or "Unknown").strip() or "Unknown"
        raw_complaint = (
            row.get("Problem (formerly Complaint Type)")
            or row.get("Complaint Type")
            or "Unknown"
        )
        self.complaint_type = raw_complaint.strip() or "Unknown"
        self.status = (row.get("Status") or "").strip()
        self.borough = (row.get("Borough") or "Unspecified").strip() or "Unspecified"

        self.created_date = self._parse_date(self.created_date_str)
        self.closed_date = self._parse_date(self.closed_date_str)

    def _parse_date(self, date_str: str):
        if not date_str:
            return None
        for fmt in self.DATE_FORMATS:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        return "MALFORMED"

    @property
    def is_valid_created(self) -> bool:
        return isinstance(self.created_date, datetime)

    @property
    def is_valid_closed(self) -> bool:
        return isinstance(self.closed_date, datetime)

    @property
    def closure_hours(self):
        if self.is_valid_created and self.is_valid_closed:
            return (self.closed_date - self.created_date).total_seconds() / 3600.0
        return None


class ServiceReportManager:
    """Class managing loading, filtering, validation, analytics, and exports."""

    DEFAULT_FILENAMES = (
        "311_Service_Requests_from_2020_to_Present_20261219.csv",
        "NYC_311.csv",
        "nyc_311.csv",
    )

    def __init__(self, csv_filepath: str):
        self.csv_filepath = csv_filepath
        self.records: list[ServiceRequest] = []
        self.duplicate_ids: list[tuple[int, str]] = []
        self.malformed_timestamps: list[tuple[int, str, str, str]] = []
        self.negative_closures: list[tuple[int, str, float]] = []
        self.status_counts = Counter()
        self.status_raw_counts = Counter()
        self.complaint_counts = Counter()
        self.agency_counts = Counter()
        self.borough_counts = Counter()
        self.daily_counts = Counter()
        self.valid_closure_hours: list[float] = []
        self.is_filtered_run = False
        self.active_filters: dict[str, str] = {}

    @classmethod
    def resolve_input_csv(cls, script_dir: str, explicit_input: str | None = None) -> str:
        if explicit_input:
            return explicit_input
        for name in cls.DEFAULT_FILENAMES:
            candidate = os.path.join(script_dir, name)
            if os.path.exists(candidate):
                return candidate
        desktop_candidate = os.path.join(
            os.path.expanduser("~"), "Desktop", "NYC_311.csv"
        )
        if os.path.exists(desktop_candidate):
            return desktop_candidate
        return os.path.join(script_dir, cls.DEFAULT_FILENAMES[0])

    @staticmethod
    def _normalize_status_bucket(status: str) -> str:
        s = status.strip().lower()
        if not s:
            return "Missing"
        if s == "closed" or s.startswith("closed"):
            return "Closed"
        if s == "open" or s.startswith("open"):
            return "Open"
        return "Other"

    @staticmethod
    def _parse_cli_date(date_str: str, is_end: bool = False):
        if not date_str:
            return None
        s = date_str.strip()
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d", "%m/%d/%Y"):
            try:
                dt = datetime.strptime(s, fmt)
                if fmt == "%Y-%m-%d" and is_end:
                    dt = dt.replace(hour=23, minute=59, second=59)
                return dt
            except ValueError:
                continue
        raise ValueError(f"Unsupported date format: {date_str}")

    def load_data(
        self,
        limit=None,
        complaint_filter: str = "",
        agency_filter: str = "",
        start_date: str = "",
        end_date: str = "",
    ):
        if not os.path.exists(self.csv_filepath):
            raise FileNotFoundError(
                f"File not found: {self.csv_filepath}. Pass --input <path-to-csv>."
            )

        self.records.clear()
        self.duplicate_ids.clear()
        self.malformed_timestamps.clear()
        self.negative_closures.clear()
        self.status_counts.clear()
        self.status_raw_counts.clear()
        self.complaint_counts.clear()
        self.agency_counts.clear()
        self.borough_counts.clear()
        self.daily_counts.clear()
        self.valid_closure_hours.clear()

        c_filter = complaint_filter.strip().lower()
        a_filter = agency_filter.strip().lower()
        start_dt = self._parse_cli_date(start_date, is_end=False)
        end_dt = self._parse_cli_date(end_date, is_end=True)

        self.is_filtered_run = bool(
            c_filter or a_filter or start_dt or end_dt or limit is not None
        )
        self.active_filters = {
            "complaint_type": complaint_filter.strip(),
            "agency": agency_filter.strip(),
            "start_date": start_date.strip(),
            "end_date": end_date.strip(),
            "limit": str(limit) if limit is not None else "",
        }

        seen_keys = set()

        with open(self.csv_filepath, mode="r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader, start=2):
                if limit is not None and len(self.records) >= limit:
                    break

                req = ServiceRequest(row)
                if c_filter and c_filter not in req.complaint_type.lower():
                    continue
                if a_filter and a_filter not in req.agency.lower():
                    continue
                if start_dt and req.is_valid_created and req.created_date < start_dt:
                    continue
                if end_dt and req.is_valid_created and req.created_date > end_dt:
                    continue

                self.records.append(req)
                self.complaint_counts[req.complaint_type] += 1
                self.agency_counts[req.agency] += 1
                self.borough_counts[req.borough] += 1
                if req.is_valid_created:
                    self.daily_counts[req.created_date.strftime("%Y-%m-%d")] += 1

                bucket = self._normalize_status_bucket(req.status)
                self.status_counts[bucket] += 1
                raw_label = req.status if req.status else "(Missing)"
                self.status_raw_counts[f"{bucket}: {raw_label}"] += 1

                if req.unique_key:
                    if req.unique_key in seen_keys:
                        self.duplicate_ids.append((idx, req.unique_key))
                    else:
                        seen_keys.add(req.unique_key)

                if req.created_date == "MALFORMED":
                    self.malformed_timestamps.append(
                        (idx, req.unique_key, "Created Date", req.created_date_str)
                    )
                if req.closed_date == "MALFORMED":
                    self.malformed_timestamps.append(
                        (idx, req.unique_key, "Closed Date", req.closed_date_str)
                    )

                hours = req.closure_hours
                if hours is not None:
                    if hours >= 0:
                        self.valid_closure_hours.append(hours)
                    else:
                        self.negative_closures.append((idx, req.unique_key, hours))

        print(f"Successfully loaded {len(self.records)} records from {self.csv_filepath}.")

    def _closure_stats_dict(self):
        if not self.valid_closure_hours:
            return None
        arr = np.array(self.valid_closure_hours, dtype=float)
        return {
            "count": int(arr.size),
            "mean": float(np.mean(arr)),
            "median": float(np.median(arr)),
            "std": float(np.std(arr)),
            "p90": float(np.percentile(arr, 90)),
            "min": float(np.min(arr)),
            "max": float(np.max(arr)),
        }

    def generate_quality_report(self):
        total = len(self.records)
        print("\n=== DATA QUALITY REPORT ===")
        if self.is_filtered_run:
            print("Note: Duplicate/quality counts reflect the CLI-filtered slice.")
        print(f"- Total records read: {total}")
        print(f"- Number of duplicate Unique IDs: {len(self.duplicate_ids)}")
        print(f"- Number of malformed timestamps: {len(self.malformed_timestamps)}")
        print(f"- Negative closure durations: {len(self.negative_closures)}")
        print("\n- Request status breakdown (normalized):")
        for status in ("Closed", "Open", "Missing", "Other"):
            print(f"  + {status}: {self.status_counts[status]}")
        print(
            f"- Cross-check (status sum == total): {sum(self.status_counts.values())} == {total}"
        )

    def generate_analytics_summary(self):
        print("\n=== TOP 5 COMPLAINT TYPES ===")
        for k, v in self.complaint_counts.most_common(5):
            print(f"  - {k}: {v}")

        print("\n=== TOP 5 RESPONDING AGENCIES ===")
        for k, v in self.agency_counts.most_common(5):
            print(f"  - {k}: {v}")

        print("\n=== BOROUGH COMPARISON ===")
        total = len(self.records)
        for k, v in self.borough_counts.most_common():
            pct = (v / total * 100) if total else 0.0
            print(f"  - {k}: {v} ({pct:.1f}%)")

        stats = self._closure_stats_dict()
        print("\n=== CLOSURE TIME STATISTICS (HOURS) ===")
        if stats:
            print(f"  - Valid pairs: {stats['count']}")
            print(
                f"  - Mean: {stats['mean']:.2f} | Median: {stats['median']:.2f} | Std: {stats['std']:.2f}"
            )
            print(
                f"  - P90: {stats['p90']:.2f} | Min: {stats['min']:.2f} | Max: {stats['max']:.2f}"
            )
        else:
            print("  - No valid closure pairs available.")

    def export_csvs(self, output_dir: str):
        oop_dir = os.path.join(output_dir, "oop")
        os.makedirs(oop_dir, exist_ok=True)

        summary_path = os.path.join(oop_dir, "summary_metrics.csv")
        with open(summary_path, mode="w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["category", "name", "count"])
            for k, v in self.complaint_counts.most_common():
                writer.writerow(["complaint_type", k, v])
            for k, v in self.agency_counts.most_common():
                writer.writerow(["agency", k, v])
            for k, v in self.borough_counts.most_common():
                writer.writerow(["borough", k, v])
            for day, v in sorted(self.daily_counts.items()):
                writer.writerow(["daily_created", day, v])
            for k in ("Closed", "Open", "Missing", "Other"):
                writer.writerow(["status_bucket", k, self.status_counts[k]])
            for k, v in self.status_raw_counts.most_common():
                writer.writerow(["status_detail", k, v])

        quality_path = os.path.join(oop_dir, "data_quality_issues.csv")
        with open(quality_path, mode="w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["issue_type", "row_number", "record_id", "detail"])
            for row_num, req_id in self.duplicate_ids:
                writer.writerow(["duplicate_id", row_num, req_id, "Duplicate ID"])
            for row_num, req_id, col_name, raw_val in self.malformed_timestamps:
                writer.writerow(
                    ["malformed_timestamp", row_num, req_id, f"{col_name}: {raw_val}"]
                )
            for row_num, req_id, diff_h in self.negative_closures:
                writer.writerow(
                    ["negative_closure_hours", row_num, req_id, f"{diff_h:.2f} hours"]
                )

        report_path = os.path.join(oop_dir, "summary_report.md")
        total = len(self.records)
        stats = self._closure_stats_dict()
        with open(report_path, mode="w", encoding="utf-8", newline="\n") as f:
            f.write("# NYC 311 Summary Report\n\n")
            f.write(f"- **Input file:** `{os.path.basename(self.csv_filepath)}`\n")
            f.write(f"- **Total records analyzed:** {total}\n")
            if self.is_filtered_run:
                f.write(f"- **Active CLI filters:** `{self.active_filters}`\n")
            f.write(f"- **Duplicate Unique IDs:** {len(self.duplicate_ids)}\n")
            f.write(f"- **Malformed timestamps:** {len(self.malformed_timestamps)}\n")
            f.write(f"- **Negative closure durations:** {len(self.negative_closures)}\n")
            f.write(
                f"- **Status cross-check:** {sum(self.status_counts.values())} == {total}\n\n"
            )

            f.write("## Status Breakdown\n")
            for k in ("Closed", "Open", "Missing", "Other"):
                f.write(f"- {k}: {self.status_counts[k]}\n")

            f.write("\n## Daily Counts\n")
            for day, v in sorted(self.daily_counts.items()):
                f.write(f"- {day}: {v}\n")

            f.write("\n## Top 5 Complaint Types\n")
            for k, v in self.complaint_counts.most_common(5):
                f.write(f"- {k}: {v}\n")

            f.write("\n## Top 5 Responding Agencies\n")
            for k, v in self.agency_counts.most_common(5):
                f.write(f"- {k}: {v}\n")

            f.write("\n## Closure Time Statistics (Hours)\n")
            if stats:
                f.write(
                    f"- Valid pairs: {stats['count']} | Mean: {stats['mean']:.2f} | "
                    f"Median: {stats['median']:.2f} | Std: {stats['std']:.2f} | "
                    f"P90: {stats['p90']:.2f} | Min: {stats['min']:.2f} | Max: {stats['max']:.2f}\n"
                )
            else:
                f.write("- No valid closure pairs available.\n")

            f.write("\n## Sample Records (First 10 for Manual Verification)\n")
            f.write("| Unique Key | Agency | Complaint Type | Borough | Status | Closure (h) |\n")
            f.write("|---|---|---|---|---|---|\n")
            for r in self.records[:10]:
                ch = (
                    f"{r.closure_hours:.2f}"
                    if (r.closure_hours is not None and r.closure_hours >= 0)
                    else "N/A"
                )
                f.write(
                    f"| {r.unique_key} | {r.agency} | {r.complaint_type} | "
                    f"{r.borough} | {r.status or 'Missing'} | {ch} |\n"
                )

        print(f"\nExported CSVs and report to: {oop_dir}")


def parse_cli_args(argv=None):
    parser = argparse.ArgumentParser(description="NYC 311 OOP Analytics CLI")
    parser.add_argument(
        "--input",
        default=None,
        help="Path to input CSV (auto-detects NYC_311.csv or full export)",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help=(
            r"Directory for CSVs, report, and plots "
            r"(default: OneDrive\Máy tính\outputs on 'nguye', else <script_dir>\outputs)"
        ),
    )
    parser.add_argument("--limit", type=int, default=None, help="Optional row limit")
    parser.add_argument("--complaint-type", default="", help="Filter by complaint substring")
    parser.add_argument("--agency", default="", help="Filter by agency substring")
    parser.add_argument("--start-date", default="", help="Start date (YYYY-MM-DD or MM/DD/YYYY)")
    parser.add_argument("--end-date", default="", help="End date (YYYY-MM-DD or MM/DD/YYYY)")
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = parse_cli_args()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_file = ServiceReportManager.resolve_input_csv(script_dir, args.input)
    out_dir = args.output_dir or resolve_default_output_dir(script_dir)

    manager = ServiceReportManager(csv_file)
    manager.load_data(
        limit=args.limit,
        complaint_filter=args.complaint_type,
        agency_filter=args.agency,
        start_date=args.start_date,
        end_date=args.end_date,
    )
    manager.generate_quality_report()
    manager.generate_analytics_summary()
    manager.export_csvs(out_dir)