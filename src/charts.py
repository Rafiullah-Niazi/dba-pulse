"""Charts for DBA-Pulse: tablespace usage over the last 7 days (matplotlib).

Reads data/tablespace.csv (columns: date, name, total_gb, used_gb, pct_used)
and draws data/tablespace_trend.png, which the HTML report and the PDF report include.
"""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # draw to a file, no window needed
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "data" / "tablespace.csv"
CHART_PATH = ROOT / "data" / "tablespace_trend.png"
DAYS = 7
PALETTE = ["#2563eb", "#ea580c", "#16a34a", "#9333ea", "#0891b2", "#d97706"]


def read_history(path=CSV_PATH, days=DAYS):
    """Return {tablespace name: [(date, pct_used), ...]} for the last `days` dates in the file."""
    path = Path(path)
    if not path.exists():
        return {}
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                rows.append((row["date"].strip(), row["name"].strip(), float(row["pct_used"])))
            except (KeyError, ValueError, AttributeError):
                continue  # skip broken rows instead of stopping
    dates = set(sorted({d for d, _, _ in rows})[-days:])
    history = defaultdict(list)
    for date, name, pct in sorted(rows):
        if date in dates:
            history[name].append((date, pct))
    return dict(history)


def draw_trend(history, out_path=CHART_PATH):
    """Draw one line per tablespace. Returns the PNG path, or None when there is no data."""
    if not history:
        return None
    all_dates = sorted({d for points in history.values() for d, _ in points})
    position = {d: i for i, d in enumerate(all_dates)}

    fig, ax = plt.subplots(figsize=(10, 4), dpi=110)
    for i, (name, points) in enumerate(sorted(history.items())):
        color = PALETTE[i % len(PALETTE)]
        xs = [position[d] for d, _ in points]
        ys = [v for _, v in points]
        ax.plot(xs, ys, marker="o", markersize=5, linewidth=2.2, color=color, label=name)
        ax.annotate(f"{ys[-1]:.0f}%", (xs[-1], ys[-1]), textcoords="offset points", xytext=(7, -3),
                    fontsize=8.5, fontweight="bold", color=color)
    ax.set_xticks(range(len(all_dates)))
    ax.set_xticklabels([d[5:] if len(d) >= 10 else d for d in all_dates], fontsize=9)  # "11-04"
    ax.set_xlim(-0.3, len(all_dates) - 1 + 0.7)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Used space (%)", fontsize=9)
    ax.set_title(f"Tablespace usage, last {len(all_dates)} days", loc="left", fontsize=12, fontweight="bold", color="#0f172a")
    ax.grid(axis="y", alpha=0.25)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(ncol=min(len(history), 4), frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    fig.tight_layout()

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, facecolor="white")
    plt.close(fig)
    return out_path


def main():
    history = read_history()
    path = draw_trend(history)
    if path is None:
        print("No tablespace history found, chart skipped.")
    else:
        print(f"Chart saved to {path}")


if __name__ == "__main__":
    main()
