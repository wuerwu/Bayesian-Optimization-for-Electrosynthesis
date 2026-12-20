"""Render bootstrap mean absolute SHAP importance for the main and SI figures."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


FEATURE_NAMES = {
    "CatL": "Catalyst loading",
    "SubC": "Substrate conc.",
    "SolR": "MeCN/H$_2$O ratio",
    "Cation": "Cation",
    "Anion": "Anion",
    "T": "Time",
    "E": "Potential",
    "H2OL": "Water fraction",
    "EleL": "Electrolyte conc.",
    "Cat": "Catalyst",
    "CatB": "Support",
    "BasC": "Base conc.",
}
COLORS = {"Yield": "#2764A5", "FE": "#C07829", "Rate": "#328364"}
X_LABELS = {
    "Yield": "Mean |SHAP| (percentage points)",
    "FE": "Mean |SHAP| (percentage points)",
    "Rate": "Mean |SHAP| (mmol cm$^{-2}$ h$^{-1}$)",
}
SI_PANELS = (
    ("S6", "Yield", "Tetralin · single objective"),
    ("S7", "Yield", "Tetralin · multi objective"),
    ("S7", "FE", "Tetralin · multi objective"),
    ("S12", "Yield", "Olefin epoxidation"),
    ("S12", "FE", "Olefin epoxidation"),
    ("S13", "Yield", "C–C cleavage"),
    ("S13", "FE", "C–C cleavage"),
    ("S14", "Yield", "Amine oxidation"),
    ("S14", "FE", "Amine oxidation"),
    ("S14", "Rate", "Amine oxidation"),
)


def _subset(summary, table, objective):
    frame = summary.loc[(summary["Table"] == table) &
                        (summary["objective"] == objective)].copy()
    if frame.empty:
        raise ValueError(f"Missing SHAP summary for {table} {objective}")
    return frame.set_index("variable", verify_integrity=True)


def _draw(ax, frame, objective, order=None, *, show_labels=True, hatch=False):
    if order is None:
        order = frame.sort_values("mean_abs_SHAP", ascending=False).index.tolist()
    frame = frame.loc[order]
    y = np.arange(len(frame))[::-1]
    mean = frame["mean_abs_SHAP"].to_numpy(dtype=float)
    low = frame["CI2.5"].to_numpy(dtype=float)
    high = frame["CI97.5"].to_numpy(dtype=float)
    color = COLORS[objective]

    ax.barh(y, mean, height=0.61, color=color, edgecolor="white",
            linewidth=0.35, hatch="///" if hatch else None, zorder=2)
    # Draw the interval itself so its endpoints remain visible over short bars.
    ax.errorbar(mean, y, xerr=np.vstack((np.maximum(0, mean - low),
                                         np.maximum(0, high - mean))),
                fmt="none", ecolor="#202B36", elinewidth=0.9,
                capsize=2.2, capthick=0.9, zorder=4)
    ax.set_yticks(y)
    ax.set_yticklabels([FEATURE_NAMES.get(v, v) for v in order] if show_labels
                       else [""] * len(order))
    ax.tick_params(axis="y", length=0, pad=4)
    ax.tick_params(axis="x", labelsize=7.4, length=2.5, colors="#384553")
    ax.set_xlabel(X_LABELS[objective], fontsize=8, labelpad=5)
    ax.set_xlim(0, max(float(np.max(high)) * 1.08, 0.01))
    ax.set_ylim(-0.6, len(frame) - 0.4)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#E8ECF0", linewidth=0.6)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#ABB5C0")


def _save(fig, output, stem):
    for suffix in ("png", "pdf"):
        fig.savefig(output / f"{stem}.{suffix}", dpi=400,
                    bbox_inches="tight", facecolor="white")
    plt.close(fig)


def render(summary, output):
    """Write Fig2d, Fig3c, Fig4d, Fig5d, and FigS27 as PNG and PDF.

    ``output`` must already exist. Each plotted interval is the bootstrap
    2.5th–97.5th percentile of mean absolute SHAP importance.
    """
    output = Path(output)
    required = {"Table", "objective", "variable", "mean_abs_SHAP", "CI2.5",
                "CI97.5", "P(top)", "P(bottom two)"}
    missing = required.difference(summary.columns)
    if missing:
        raise ValueError(f"SHAP summary is missing columns: {sorted(missing)}")

    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 8,
                         "axes.labelsize": 8, "xtick.labelsize": 7.4,
                         "ytick.labelsize": 7.8, "pdf.fonttype": 42}):
        for table, stem in (("S6", "Fig2d"), ("S7", "Fig3c")):
            fig, ax = plt.subplots(figsize=(3.9, 2.65), layout="constrained")
            _draw(ax, _subset(summary, table, "Yield"), "Yield")
            _save(fig, output, stem)

        for table, objectives, stem in (
            ("S12", ("Yield", "FE"), "Fig4d"),
            ("S14", ("Yield", "FE", "Rate"), "Fig5d"),
        ):
            frames = {obj: _subset(summary, table, obj) for obj in objectives}
            order = frames["Yield"].sort_values(
                "mean_abs_SHAP", ascending=False).index.tolist()
            width = 6.5 if len(objectives) == 2 else 9.3
            fig, axes = plt.subplots(1, len(objectives), figsize=(width, 2.8),
                                     layout="constrained")
            for i, (ax, obj) in enumerate(zip(axes, objectives)):
                _draw(ax, frames[obj], obj, order, show_labels=(i == 0))
                ax.set_title("Reaction rate" if obj == "Rate" else obj,
                             color=COLORS[obj], fontsize=9, fontweight="bold", pad=7)
            _save(fig, output, stem)

        fig, axes = plt.subplots(5, 2, figsize=(8.5, 13.4),
                                 layout="constrained")
        for i, (ax, (table, obj, campaign)) in enumerate(
                zip(axes.flat, SI_PANELS)):
            _draw(ax, _subset(summary, table, obj), obj, hatch=(i == 2))
            ax.set_title(f"{chr(97 + i)}  {campaign} · {obj}", loc="left",
                         fontsize=8.6, fontweight="bold", pad=7)
        fig.text(0.5, -0.008,
                 "Bars: bootstrap mean  |  Whiskers: 95% interval  |  "
                 "Hatching in c: LOOCV Spearman $\\rho$ < 0.4",
                 ha="center", fontsize=8, color="#46515D")
        _save(fig, output, "FigS27")
