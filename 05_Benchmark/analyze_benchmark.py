"""Summaries for the emulator benchmark (Reviewer 1, Comment 8).

Inputs (same folder): benchmark_runs.csv, emulator_maxima.csv
Outputs (same folder): TableSF_benchmark_summary.csv, TableSF_pairwise_tests.csv,
                       FigS_benchmark_draft.png, R1-8_benchmark_figure_data.xlsx
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

HERE = Path(__file__).resolve().parent
METHODS = ["BO-RF", "BO-GP", "GA", "RS"]
EMUS = ["GP", "ExtraTrees"]
LABEL = {"GP": "GP emulator (LOOCV ρ = 0.54)", "ExtraTrees": "Extra-trees emulator (LOOCV ρ = 0.61)"}
STYLE = {"BO-RF": dict(color="#2F6DB0", ls="-"), "BO-GP": dict(color="#C77A1F", ls="--"),
         "GA": dict(color="#3E8E5C", ls="-."), "RS": dict(color="#6B6B6B", ls=":")}


def holm(p):
    p = np.asarray(p, float); order = np.argsort(p); adj = np.empty_like(p); run = 0.0
    for k, i in enumerate(order):
        run = max(run, (len(p) - k) * p[i]); adj[i] = min(1.0, run)
    return adj


def summarize(runs, maxima):
    rows, tests = [], []
    for emu in EMUS:
        target = 0.9 * maxima.loc[emu, "max_yield"]
        final = {}
        for m in METHODS:
            d = runs[(runs.emulator == emu) & (runs.method == m)]
            f = d[d.evaluation == d.evaluation.max()].set_index("seed").best_so_far
            final[m] = f
            # experiments needed to reach 90% of the emulator maximum (NaN if never reached)
            hit = d[d.best_so_far >= target].groupby("seed").evaluation.min().reindex(f.index)
            rows.append(dict(emulator=emu, method=m, n_seeds=len(f), final_best_median=f.median(),
                             final_best_q1=f.quantile(.25), final_best_q3=f.quantile(.75),
                             final_best_mean=f.mean(), final_best_sd=f.std(ddof=1),
                             target_90pct=target, frac_seeds_reaching_target=hit.notna().mean(),
                             median_experiments_to_target=hit.median() if hit.notna().mean() >= .5 else np.nan))
        others = [m for m in METHODS if m != "BO-RF"]
        p = [mannwhitneyu(final["BO-RF"], final[m], alternative="two-sided").pvalue for m in others]
        for m, pv, pa in zip(others, p, holm(p)):
            tests.append(dict(emulator=emu, comparison=f"BO-RF vs {m}", p_mannwhitney=pv, p_holm=pa,
                              median_difference=final["BO-RF"].median() - final[m].median()))
    return pd.DataFrame(rows), pd.DataFrame(tests)


def curves(runs):
    g = runs.groupby(["emulator", "method", "evaluation"]).best_so_far
    return pd.DataFrame({"median": g.median(), "q1": g.quantile(.25), "q3": g.quantile(.75)}).reset_index()


def plot(cv, maxima, path):
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.8), sharey=True, gridspec_kw=dict(wspace=0.08))
    for ax, emu, letter in zip(axs, EMUS, "ab"):
        for m in METHODS:
            d = cv[(cv.emulator == emu) & (cv.method == m)]
            ax.fill_between(d.evaluation, d.q1, d.q3, color=STYLE[m]["color"], alpha=0.15, lw=0)
            ax.plot(d.evaluation, d["median"], lw=1.6, label=m, **STYLE[m])
        ax.axhline(maxima.loc[emu, "max_yield"], color="#333333", lw=0.8, ls=(0, (4, 3)))
        ax.text(1.6, maxima.loc[emu, "max_yield"] + 0.6, "emulator maximum", fontsize=7, color="#333333", va="bottom")
        ax.set_title(LABEL[emu], loc="left"); ax.set_xlabel("Experiment number"); ax.set_xlim(1, 30)
        ax.set_xticks([1, 10, 20, 30])
        ax.text(-0.12, 1.04, letter, transform=ax.transAxes, fontweight="bold", fontsize=10)
    axs[0].set_ylabel("Best yield so far (%)"); axs[0].set_ylim(50, 104); axs[1].tick_params(labelleft=False)
    axs[1].legend(frameon=False, loc="lower right")
    fig.savefig(path, dpi=400, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    runs = pd.read_csv(HERE / "benchmark_runs.csv")
    maxima = pd.read_csv(HERE / "emulator_maxima.csv", index_col=0)
    summ, tests = summarize(runs, maxima)
    summ.to_csv(HERE / "TableSF_benchmark_summary.csv", index=False)
    tests.to_csv(HERE / "TableSF_pairwise_tests.csv", index=False)
    cv = curves(runs)
    plot(cv, maxima, HERE / "FigS_benchmark_draft.png")
    with pd.ExcelWriter(HERE / "R1-8_benchmark_figure_data.xlsx") as xw:
        for emu, sheet in zip(EMUS, ["FigS_a_GP", "FigS_b_ExtraTrees"]):
            wide = cv[cv.emulator == emu].pivot(index="evaluation", columns="method", values=["median", "q1", "q3"])
            wide.columns = [f"{m} {s}" for s, m in wide.columns]
            wide = wide[[f"{m} {s}" for m in METHODS for s in ["median", "q1", "q3"]]]
            wide.insert(0, "Emulator maximum", maxima.loc[emu, "max_yield"])
            wide.rename_axis("Experiment number").to_excel(xw, sheet_name=sheet)
        summ.to_excel(xw, sheet_name="TableS_F", index=False)
        tests.to_excel(xw, sheet_name="TableS_F_tests", index=False)
