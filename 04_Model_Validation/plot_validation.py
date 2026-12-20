"""Render the validation figures from the exported, seed-aggregated CSV files.

The input directory must contain Fig2e_Origin.csv and Validation_summary.csv.
No models are fitted or predictions recomputed here.
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np


TEAL = "#006D70"
ORANGE = "#B4490B"
INK = "#183749"
GRID = "#DCE4E7"


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def _number(row: dict[str, str], key: str) -> float:
    value = row.get(key, "")
    return float(value) if value else float("nan")


def _save(fig: plt.Figure, out: Path, stem: str) -> None:
    for extension in ("png", "pdf"):
        fig.savefig(out / f"{stem}.{extension}", dpi=400, facecolor="white")
    plt.close(fig)


def _figure_2e(out: Path) -> None:
    rows = _read_csv(out / "Fig2e_Origin.csv")
    if len(rows) != 30:
        raise ValueError("Fig2e_Origin.csv must contain the 30 tetralin experiments")

    observed = np.array([_number(row, "Observed_yield_pct") for row in rows])
    predicted = np.array([_number(row, "LOO_mean_pct") for row in rows])
    sd = np.array([_number(row, "SD_seeds_pp") for row in rows])
    if not np.isfinite(np.concatenate((observed, predicted, sd))).all():
        raise ValueError("Figure 2e requires finite observed yields, predictions, and SDs")

    fig, ax = plt.subplots(figsize=(3.65, 3.48))
    fig.subplots_adjust(left=0.18, right=0.97, bottom=0.17, top=0.96)
    ax.plot([0, 100], [0, 100], color="#838B90", linestyle=(0, (4, 3)),
            linewidth=0.9, zorder=1)
    ax.errorbar(observed, predicted, yerr=sd, fmt="none", ecolor=ORANGE,
                elinewidth=0.8, capsize=1.6, capthick=0.8, alpha=0.82, zorder=2)
    ax.scatter(observed, predicted, s=25, facecolors="#FFD09E",
               edgecolors=ORANGE, linewidths=0.85, zorder=3)
    ax.set(xlim=(-4, 104), ylim=(-4, 104),
           xticks=np.arange(0, 101, 20), yticks=np.arange(0, 101, 20),
           xlabel="Observed yield (%)", ylabel="LOO predicted yield (%)")
    ax.set_aspect("equal", adjustable="box")
    ax.tick_params(length=3, width=0.8)
    _save(fig, out, "Fig2e_LOOCV")


def _figure_s5(out: Path) -> None:
    rows = _read_csv(out / "Validation_summary.csv")
    campaigns = ("S6", "S7", "S12", "S13", "S14")
    internal = [row for campaign in campaigns for row in rows
                if row["split"] == campaign]
    external = [row for row in rows
                if "_to_" in row["split"] and "pooled" not in row["split"].lower()]
    if not internal or not external:
        raise ValueError("Validation_summary.csv requires internal and external splits")

    displayed = internal + external
    n = len(displayed)
    positions = np.arange(n)
    labels = []
    for row in displayed:
        split = row["split"].replace("_to_", " → ")
        labels.append(f"{split}  ·  {row['objective']}")

    fig, (ax_rho, ax_mae) = plt.subplots(
        1, 2, figsize=(9.0, max(5.8, 0.43 * n + 1.45)),
        sharey=True, gridspec_kw={"width_ratios": [1.08, 1.0]})
    fig.subplots_adjust(left=0.205, right=0.98, bottom=0.16, top=0.86, wspace=0.14)
    for ax in (ax_rho, ax_mae):
        ax.set_yticks(positions, labels)
        ax.invert_yaxis()
        ax.tick_params(axis="y", length=0, labelsize=8.8, pad=6)
        ax.tick_params(axis="x", length=3)
        ax.grid(axis="x", color=GRID, linewidth=0.7, zorder=0)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.axhline(len(internal) - 0.5, color="#9DAEB5", linewidth=1.0)
    ax_mae.tick_params(axis="y", labelleft=False)

    for i, row in enumerate(displayed):
        external_row = i >= len(internal)
        if not external_row:
            ax_rho.errorbar(_number(row, "LOO_rho"), i - 0.14,
                            xerr=_number(row, "LOO_rho_sd"), fmt="o", color=TEAL,
                            markersize=4.3, elinewidth=0.9, capsize=1.8, zorder=3)
            baseline = _number(row, "median_MAE")
            ax_mae.errorbar(_number(row, "LOO_MAE") / baseline, i - 0.14,
                            xerr=_number(row, "LOO_MAE_sd") / baseline,
                            fmt="o", color=TEAL, markersize=4.3,
                            elinewidth=0.9, capsize=1.8, zorder=3)
        ax_rho.errorbar(_number(row, "rho"), i + 0.14,
                        xerr=_number(row, "SD_rho"), fmt="s", color=ORANGE,
                        markersize=4.2, elinewidth=0.9, capsize=1.8, zorder=3)
        baseline = _number(row, "median_MAE")
        if baseline <= 0 or not np.isfinite(baseline):
            raise ValueError(f"Invalid median baseline MAE for {row['split']}")
        ax_mae.errorbar(_number(row, "MAE") / baseline, i + 0.14,
                        xerr=_number(row, "SD_MAE") / baseline,
                        fmt="s", color=ORANGE, markersize=4.2,
                        elinewidth=0.9, capsize=1.8, zorder=3)

    ax_rho.set(xlim=(-1.05, 1.05), xticks=[-1, -0.5, 0, 0.5, 1],
               xlabel="Spearman rank correlation (ρ)")
    ax_rho.axvline(0, color="#8F9BA1", linestyle="--", linewidth=0.8)
    ax_mae.axvline(1, color="#8F9BA1", linestyle="--", linewidth=0.8)
    ax_mae.set_xlabel("MAE / median baseline MAE")
    ax_mae.set_xlim(left=0)

    fig.suptitle("Random forest validation across campaigns", x=0.205, y=0.965,
                 ha="left", fontsize=12, fontweight="bold", color=INK)
    handles = [Line2D([], [], color=TEAL, marker="o", linestyle="none", markersize=5),
               Line2D([], [], color=ORANGE, marker="s", linestyle="none", markersize=5)]
    fig.legend(handles, ["Leave-one-out (30 entries)", "Held-out (6 entries) / external"],
               loc="upper left", bbox_to_anchor=(0.205, 0.923), ncol=2,
               frameon=False, fontsize=8.7, columnspacing=1.8, handletextpad=0.4)
    fig.text(0.205, 0.06,
             "Points are means across 20 seeds; error bars show 1 SD. "
             "External tests use all 30 S6 entries for training.",
             fontsize=8, color="#52646D")
    _save(fig, out, "Validation_overview")


def render(out: Path) -> None:
    """Write Fig2e_LOOCV and Validation_overview as PNG and PDF in *out*."""
    out = Path(out)
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9,
        "pdf.fonttype": 42, "axes.linewidth": 0.8,
        "xtick.direction": "out", "ytick.direction": "out",
    })
    _figure_2e(out)
    _figure_s5(out)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="Directory containing the two input CSV files")
    render(parser.parse_args().out)
