"""Read the sibling CSV, compute mean/sample SD/SEM, and plot every raw value.

The numbers are synthetic implementation fixtures, not experimental observations.
"""
import csv
import math
import statistics
from pathlib import Path

import matplotlib.pyplot as plt

DATA_FILE = Path(__file__).resolve().with_name("raw_data.csv")


def read_raw_data(path=DATA_FILE):
    with Path(path).open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("raw_data.csv is empty")
    parsed = []
    for row in rows:
        value = float(row["response_au"])
        time = float(row["time_h"])
        if not math.isfinite(value) or not math.isfinite(time):
            raise ValueError("all time and response values must be finite")
        parsed.append({"condition": row["condition"], "time_h": time,
                       "replicate": int(row["replicate"]), "response_au": value})
    return parsed


def compute_statistics(rows):
    groups = {}
    for row in rows:
        groups.setdefault((row["condition"], row["time_h"]), []).append(row["response_au"])
    result = []
    for (condition, time), values in sorted(groups.items()):
        if len(values) < 2:
            raise ValueError("SEM requires at least two replicates per group")
        sd = statistics.stdev(values)  # sample SD, ddof=1
        result.append({"condition": condition, "time_h": time, "n": len(values),
                       "mean": statistics.fmean(values), "sample_sd": sd,
                       "sem": sd / math.sqrt(len(values))})
    return result


def make_figure():
    raw = read_raw_data()
    stats = compute_statistics(raw)
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    colors = {"Control": "#3465a4", "Treatment": "#cc5500"}
    for condition in ("Control", "Treatment"):
        raw_group = [row for row in raw if row["condition"] == condition]
        stat_group = [row for row in stats if row["condition"] == condition]
        ax.plot([row["time_h"] for row in raw_group],
                [row["response_au"] for row in raw_group],
                linestyle="none", marker="o", markersize=4, markeredgewidth=1.5, alpha=0.30,
                color=colors[condition], label="raw " + condition)
        errorbar = ax.errorbar([row["time_h"] for row in stat_group],
                               [row["mean"] for row in stat_group],
                               yerr=[row["sem"] for row in stat_group],
                               fmt="-o", linewidth=1.5, elinewidth=1.5, capthick=1.5,
                               markersize=5, markeredgewidth=1.5, capsize=4,
                               color=colors[condition], label="_nolegend_")
        errorbar.lines[0].set_label("mean " + condition)
    ax.set_title("Representative input: mean ± SEM")
    ax.set_xlabel("Time (h)")
    ax.set_ylabel("Response (a.u.)")
    ax.set_xticks([0, 1, 2, 3])
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, fontsize=8, ncol=2)
    fig.subplots_adjust(left=0.12, right=0.97, bottom=0.18, top=0.86)
    # export_artwork.py persists these exact computed rows; it does not recalculate them.
    fig.derived_statistics = stats
    return fig
