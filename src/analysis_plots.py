import os
import sys
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from analysis_oop import (
    ServiceReportManager,
    build_cli_parser,
    resolve_default_output_dir,
)


def _format_date_range_label(manager: ServiceReportManager) -> str:
    start = (manager.active_filters or {}).get("start_date", "").strip()
    end = (manager.active_filters or {}).get("end_date", "").strip()
    if start or end:
        return f"{start or 'Start'} - {end or 'End'}"

    days = sorted(manager.daily_counts.keys())
    if len(days) >= 2:
        return f"{days[0]} - {days[-1]}"
    if len(days) == 1:
        return days[0]
    return "All Dates"


def _top_boroughs(manager: ServiceReportManager, limit: int = 5):
    items = [
        (k, v)
        for k, v in manager.borough_counts.most_common()
        if k.lower() != "unspecified"
    ][:limit]
    return items or manager.borough_counts.most_common(limit)


def _plot_horizontal_bar(items, title, xlabel, output_path, color="skyblue") -> bool:
    if not items:
        return False
    labels, vals = zip(*items)
    plt.figure(figsize=(10, 5))
    plt.barh(labels[::-1], vals[::-1], color=color)
    plt.title(title)
    plt.xlabel(xlabel)
    max_val = max(vals)
    if max_val > 0:
        plt.xlim(0, max_val * 1.12)
    plt.tight_layout()
    plt.savefig(output_path, dpi=200)
    plt.close()
    return True


def _plot_vertical_bar(items, title, ylabel, output_path, color="salmon") -> bool:
    if not items:
        return False
    labels, vals = zip(*items)
    plt.figure(figsize=(8, 5))
    plt.bar(labels, vals, color=color)
    plt.title(title)
    plt.ylabel(ylabel)
    plt.xticks(rotation=15)
    plt.tight_layout()
    plt.savefig(output_path, dpi=200)
    plt.close()
    return True


def generate_plots(
    manager: ServiceReportManager,
    output_dir: str,
    cap_hours: float = 200.0,
):
    if cap_hours <= 0:
        raise ValueError(f"cap_hours must be > 0, got {cap_hours}")

    plots_dir = os.path.join(output_dir, "plots")
    os.makedirs(plots_dir, exist_ok=True)
    date_label = _format_date_range_label(manager)

    top_c_items = manager.complaint_counts.most_common(5)
    top_a_items = manager.agency_counts.most_common(5)
    top_b_items = _top_boroughs(manager, limit=5)

    arr_times = (
        np.array(manager.valid_closure_hours, dtype=float)
        if manager.valid_closure_hours
        else np.array([], dtype=float)
    )
    cap_hours_f = float(cap_hours)
    clipped_count = int(np.sum(arr_times > cap_hours_f)) if arr_times.size > 0 else 0
    cap_int = int(cap_hours_f) if cap_hours_f.is_integer() else cap_hours_f

    # 1. Top 5 Complaint Types
    if not _plot_horizontal_bar(
        top_c_items,
        title=f"Top 5 Complaint Types ({date_label})",
        xlabel="Number of Requests",
        output_path=os.path.join(plots_dir, "plot_top_complaints.png"),
        color="skyblue",
    ):
        print("Warning: No complaint data; skipped plot_top_complaints.png.")

    # 2. Top 5 Responding Agencies
    if not _plot_vertical_bar(
        top_a_items,
        title=f"Top 5 Responding Agencies ({date_label})",
        ylabel="Number of Requests",
        output_path=os.path.join(plots_dir, "plot_top_agencies.png"),
        color="salmon",
    ):
        print("Warning: No agency data; skipped plot_top_agencies.png.")

    # 3. Closure Time Distribution (Histogram)
    if arr_times.size > 0:
        plt.figure(figsize=(9, 5))
        plt.hist(
            np.clip(arr_times, 0, cap_hours_f),
            bins=30,
            color="lightgreen",
            edgecolor="black",
        )
        plt.title(f"Closure Time Distribution ({date_label})")
        plt.xlabel(
            f"Hours (capped at {cap_int}h; {clipped_count} records > {cap_int}h)"
        )
        plt.ylabel("Number of Requests")
        plt.tight_layout()
        plt.savefig(os.path.join(plots_dir, "plot_closure_time.png"), dpi=200)
        plt.close()
    else:
        print("Warning: No valid closure hours; skipped plot_closure_time.png.")

    # 4. Requests by Borough
    if not _plot_vertical_bar(
        top_b_items,
        title=f"Requests by Borough ({date_label})",
        ylabel="Number of Requests",
        output_path=os.path.join(plots_dir, "plot_by_borough.png"),
        color="mediumpurple",
    ):
        print("Warning: No borough data; skipped plot_by_borough.png.")

    # 5. Median Closure Time by Borough
    all_medians = manager.median_closure_by_borough()
    median_items = [
        (borough, median)
        for borough, _, median in all_medians
        if borough.lower() != "unspecified"
    ] or [(borough, median) for borough, _, median in all_medians]

    if not _plot_vertical_bar(
        median_items,
        title=f"Median Closure Time by Borough ({date_label})",
        ylabel="Median Hours",
        output_path=os.path.join(plots_dir, "plot_closure_by_borough.png"),
        color="goldenrod",
    ):
        print("Warning: No borough closure data; skipped plot_closure_by_borough.png.")

    # 6. Daily Trend
    if manager.daily_counts:
        days_sorted = sorted(manager.daily_counts.keys())
        vals_d = [manager.daily_counts[d] for d in days_sorted]
        plt.figure(figsize=(9, 4.5))
        plt.plot(days_sorted, vals_d, marker="o", color="#1d4ed8", linewidth=2)
        plt.title(f"Daily Service Requests ({date_label})")
        plt.xlabel("Date")
        plt.ylabel("Number of Requests")
        step = max(1, len(days_sorted) // 10)
        plt.xticks(
            range(0, len(days_sorted), step),
            days_sorted[::step],
            rotation=45,
            ha="right",
        )
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(os.path.join(plots_dir, "plot_daily_trend.png"), dpi=200)
        plt.close()
    else:
        print("Warning: No daily request data; skipped plot_daily_trend.png.")

    # 7. Combined 2x2 overview figure
    fig, axs = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle(f"NYC 311 Overview ({date_label})", fontsize=14, y=0.98)

    if top_c_items:
        labels_c, vals_c = zip(*top_c_items)
        axs[0, 0].barh(labels_c[::-1], vals_c[::-1], color="skyblue")
        axs[0, 0].set_title("Top 5 Complaint Types")
        axs[0, 0].set_xlabel("Number of Requests")
        max_c = max(vals_c)
        if max_c > 0:
            axs[0, 0].set_xlim(0, max_c * 1.12)
    else:
        axs[0, 0].text(0.5, 0.5, "No complaint data", ha="center", va="center")
        axs[0, 0].set_title("Top 5 Complaint Types")

    if top_a_items:
        labels_a, vals_a = zip(*top_a_items)
        axs[0, 1].bar(labels_a, vals_a, color="salmon")
        axs[0, 1].set_title("Top 5 Responding Agencies")
        axs[0, 1].set_ylabel("Number of Requests")
        axs[0, 1].tick_params(axis="x", rotation=15)
    else:
        axs[0, 1].text(0.5, 0.5, "No agency data", ha="center", va="center")
        axs[0, 1].set_title("Top 5 Responding Agencies")

    if arr_times.size > 0:
        axs[1, 0].hist(
            np.clip(arr_times, 0, cap_hours_f),
            bins=30,
            color="lightgreen",
            edgecolor="black",
        )
        axs[1, 0].set_title("Closure Time Distribution (Hours)")
        axs[1, 0].set_xlabel(
            f"Hours (capped at {cap_int}h; >{cap_int}h: {clipped_count})"
        )
        axs[1, 0].set_ylabel("Number of Requests")
    else:
        axs[1, 0].text(0.5, 0.5, "No valid closure data", ha="center", va="center")
        axs[1, 0].set_title("Closure Time Distribution (Hours)")

    if top_b_items:
        labels_b, vals_b = zip(*top_b_items)
        axs[1, 1].bar(labels_b, vals_b, color="mediumpurple")
        axs[1, 1].set_title("Requests by Borough")
        axs[1, 1].set_ylabel("Number of Requests")
        axs[1, 1].tick_params(axis="x", rotation=15)
    else:
        axs[1, 1].text(0.5, 0.5, "No borough data", ha="center", va="center")
        axs[1, 1].set_title("Requests by Borough")

    plt.tight_layout(rect=[0, 0, 1, 0.95], pad=2.5)
    plt.savefig(os.path.join(plots_dir, "nyc_311_analysis_plots.png"), dpi=200)
    plt.close(fig)
    print("\nSuccessfully saved plots to:", plots_dir)


def parse_plot_args(argv=None):
    parser = build_cli_parser(description="NYC 311 Analytics & Plots CLI")
    parser.add_argument(
        "--cap-hours",
        type=float,
        default=200.0,
        help="Upper bound (> 0) for clipping closure time histogram (default: 200.0)",
    )
    args = parser.parse_args(argv)
    if args.cap_hours <= 0:
        parser.error("--cap-hours must be greater than 0")
    return args


def main():
    args = parse_plot_args()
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
    generate_plots(manager, out_dir, cap_hours=args.cap_hours)


if __name__ == "__main__":
    main()