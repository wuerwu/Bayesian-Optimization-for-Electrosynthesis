# Bootstrap SHAP importance, leave-one-out accuracy (Table S_E) and draft SHAP panels
# for Figs 2d, 3c, 4d, 5d and the SI importance figure (R1-5 / R1-2 of the CS2 revision).
# Inputs (CSV, one row per experiment) are read from this folder and from ../R1-2_TableSD:
#   ../R1-2_TableSD/TableS3_tetralin_mono_OriginExport.csv, TableS4_tetralin_multi_transcribed.csv,
#   TableS9_epoxidation_transcribed.csv; ./TableS10_CCcleavage_transcribed.csv; ./TableS11_AOR_transcribed.csv
# Requires: numpy, pandas, scipy, scikit-learn, shap (0.46), matplotlib, openpyxl.
from pathlib import Path
import numpy as np, pandas as pd, shap, warnings, matplotlib.pyplot as plt
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor
warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
R12 = HERE.parent / "R1-2_TableSD"


def load(path):
    return pd.read_csv(path).drop(columns="Entry")


d3 = load(R12 / "TableS3_tetralin_mono_OriginExport.csv")
d4 = load(R12 / "TableS4_tetralin_multi_transcribed.csv")
d9 = load(R12 / "TableS9_epoxidation_transcribed.csv")
d10 = load(HERE / "TableS10_CCcleavage_transcribed.csv")
d11 = load(HERE / "TableS11_AOR_transcribed.csv")
V3 = ["CatL", "SubC", "SolR", "Cation", "Anion", "T", "E"]
V9 = ["CatL", "H2OL", "SubC", "EleL", "Anion", "T", "E"]
V10 = ["Cat", "CatL", "SubC", "H2OL", "T", "E"]
V11 = ["Cat", "CatB", "Cation", "SubC", "BasC", "T", "E"]
TASKS = [("Tetralin, single-objective", d3, V3, "Yield"), ("Tetralin, multi-objective", d4, V3, "Yield"),
         ("Tetralin, multi-objective", d4, V3, "FE"), ("Olefin epoxidation", d9, V9, "Yield"),
         ("Olefin epoxidation", d9, V9, "FE"), ("C–C cleavage", d10, V10, "Yield"), ("C–C cleavage", d10, V10, "FE"),
         ("Amine oxidation", d11, V11, "Yield"), ("Amine oxidation", d11, V11, "FE"), ("Amine oxidation", d11, V11, "Rate")]


def encode(df, variables):
    """Two-level categoricals -> 0/1, more levels -> one-hot; returns X and the variable of each column."""
    cols, groups = [], []
    for v in variables:
        if df[v].dtype == object:
            levels = sorted(df[v].unique())
            if len(levels) == 2:
                cols.append((df[v] == levels[1]).astype(float).rename(v)); groups.append(v)
            else:
                for lv in levels:
                    cols.append((df[v] == lv).astype(float).rename(f"{v}={lv}")); groups.append(v)
        else:
            cols.append(df[v].astype(float)); groups.append(v)
    return pd.concat(cols, axis=1), np.array(groups)


def rf(seed, n_features):
    # Same hyperparameters as OpenBox's probabilistic random forest surrogate
    return RandomForestRegressor(n_estimators=10, bootstrap=True, max_features=max(1, int(np.ceil(n_features * 5 / 6))),
                                 min_samples_split=3, min_samples_leaf=3, random_state=seed)


def bootstrap_shap(df, variables, y, B=200):
    X, g = encode(df, variables); Y = df[y].values; n = len(Y)
    rng = np.random.default_rng(0); M = np.zeros((B, len(variables)))
    for b in range(B):
        idx = rng.integers(0, n, n)
        sv = shap.TreeExplainer(rf(b, X.shape[1]).fit(X.values[idx], Y[idx])).shap_values(X.values)
        for j, v in enumerate(variables):
            M[b, j] = np.abs(sv[:, g == v].sum(1)).mean()
    ranks = (-M).argsort(1).argsort(1) + 1
    return pd.DataFrame({"variable": variables, "mean_abs_SHAP": M.mean(0), "CI2.5": np.percentile(M, 2.5, 0),
                         "CI97.5": np.percentile(M, 97.5, 0), "P(top)": (ranks == 1).mean(0),
                         "P(bottom two)": (ranks >= len(variables) - 1).mean(0)}).sort_values("mean_abs_SHAP", ascending=False)


def loocv(df, variables, y, seeds=20):
    X, _ = encode(df, variables); Y = df[y].values; n = len(Y); mae, rho = [], []
    for s in range(seeds):
        p = np.array([rf(s, X.shape[1]).fit(X.values[np.arange(n) != i], Y[np.arange(n) != i]).predict(X.values[i:i + 1])[0]
                      for i in range(n)])
        mae.append(np.abs(Y - p).mean()); rho.append(spearmanr(Y, p).correlation)
    return np.mean(mae), np.std(mae), np.mean(rho), np.std(rho)


shap_rows, acc_rows = [], []
for name, df, V, y in TASKS:
    s = bootstrap_shap(df, V, y); s.insert(0, "objective", y); s.insert(0, "campaign", name); shap_rows.append(s)
    m, ms, r, rs = loocv(df, V, y)
    acc_rows.append(dict(campaign=name, objective=y, n=len(df), MAE=m, MAE_sd=ms, spearman=r, spearman_sd=rs, interpreted=r >= 0.4))
S = pd.concat(shap_rows); S.to_csv(HERE / "bootstrap_SHAP_all_rerun.csv", index=False)
pd.DataFrame(acc_rows).to_csv(HERE / "TableSE_model_accuracy_rerun.csv", index=False)

# ---- figures (plain matplotlib) ----
plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 400, "savefig.bbox": "tight"})
NAME = {"CatL": "Catalyst loading", "SubC": "Substrate conc.", "SolR": "MeCN/H$_2$O ratio", "T": "Time", "E": "Potential",
        "Cation": "Cation", "Anion": "Anion", "H2OL": "Water fraction", "EleL": "Electrolyte conc.", "Cat": "Catalyst",
        "CatB": "Support", "BasC": "Base conc."}
COL = {"Yield": "#2F6DB0", "FE": "#C77A1F", "Rate": "#3E8E5C"}
UNIT = {"Yield": "mean |SHAP|, yield (%)", "FE": "mean |SHAP|, FE (%)", "Rate": "mean |SHAP|, rate\n(mmol cm$^{-2}$ h$^{-1}$)"}


def sub(c, o):
    return S[(S.campaign == c) & (S.objective == o)].set_index("variable")


def hbars(ax, d, order, obj, show_y=True):
    d = d.loc[order]; yy = np.arange(len(order))[::-1]
    ax.barh(yy, d.mean_abs_SHAP, color=COL[obj], height=0.62, linewidth=0)
    ax.errorbar(d.mean_abs_SHAP, yy, xerr=[d.mean_abs_SHAP - d["CI2.5"], d["CI97.5"] - d.mean_abs_SHAP],
                fmt="none", ecolor="#333333", elinewidth=0.8, capsize=2)
    ax.set_yticks(yy); ax.set_yticklabels([NAME[v] for v in order]); ax.tick_params(axis="y", labelleft=show_y)
    ax.set_xlim(0, None); ax.margins(y=0.04); ax.set_xlabel(UNIT[obj])


for camp, title, fname in [("Tetralin, single-objective", "Tetralin oxidation, single-objective: yield", "Fig2d_SHAP_draft.png"),
                           ("Tetralin, multi-objective", "Tetralin oxidation, multi-objective: yield", "Fig3c_SHAP_draft.png")]:
    d = sub(camp, "Yield"); order = list(d.sort_values("mean_abs_SHAP", ascending=False).index)
    fig, ax = plt.subplots(figsize=(3.05, 2.3)); hbars(ax, d, order, "Yield"); ax.set_title(title, fontsize=8)
    fig.savefig(HERE / fname); plt.close(fig)
for camp, objs, w, fname in [("Olefin epoxidation", ["Yield", "FE"], 4.4, "Fig4d_SHAP_draft.png"),
                             ("Amine oxidation", ["Yield", "FE", "Rate"], 6.6, "Fig5d_SHAP_draft.png")]:
    order = list(sub(camp, objs[0]).sort_values("mean_abs_SHAP", ascending=False).index)
    fig, axs = plt.subplots(1, len(objs), figsize=(w, 2.4), sharey=True, gridspec_kw=dict(wspace=0.12))
    for i, (ax, o) in enumerate(zip(axs, objs)):
        hbars(ax, sub(camp, o), order, o, show_y=(i == 0)); ax.set_title("Reaction rate" if o == "Rate" else o)
    fig.savefig(HERE / fname); plt.close(fig)
print("done:", HERE)
