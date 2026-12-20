"""Bootstrap TreeSHAP and leave-one-out screening for Figures 2d, 3c, 4d, 5d and S27."""
from pathlib import Path
import argparse
import io
import subprocess
import sys
import numpy as np
import pandas as pd
import shap
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "02_Experimental_Data"
RESULTS = ROOT / "06_Results"
TETRALIN = "CatL SubC SolR Cation Anion T E"
# Column order matters for seeded forest fits.
FEATURES = {
    "S6": TETRALIN,
    "S7": TETRALIN,
    "S12": "CatL H2OL SubC EleL Anion T E",
    "S13": "Cat CatL SubC H2OL T E",
    "S14": "Cat CatB Cation SubC BasC T E",
}


def encode(data, variables):
    columns, groups = [], []
    for key in variables:
        series = data[key]
        if pd.api.types.is_numeric_dtype(series):
            columns.append(series.to_numpy(dtype=float))
            groups.append(key)
        else:
            levels = sorted(series.unique())
            for level in (levels[1:] if len(levels) == 2 else levels):
                columns.append((series == level).to_numpy(dtype=float))
                groups.append(key)
    return np.column_stack(columns), np.array(groups)


def forest(seed, p):
    return RandomForestRegressor(n_estimators=10, bootstrap=True,
        max_features=int(np.ceil(5 * p / 6)), min_samples_split=3,
        min_samples_leaf=3, random_state=seed)


def bootstrap(x, y, groups, variables):
    rng = np.random.default_rng(0)
    importance = np.empty((200, len(variables)))
    for b in range(200):
        idx = rng.integers(0, len(y), len(y))
        model = forest(b, x.shape[1]).fit(x[idx], y[idx])
        values = shap.TreeExplainer(model).shap_values(x)
        for j, key in enumerate(variables):
            importance[b, j] = np.abs(values[:, groups == key].sum(axis=1)).mean()
    draws = pd.DataFrame(importance, columns=variables)
    frame = pd.DataFrame({
        "variable": variables, "mean_abs_SHAP": importance.mean(axis=0),
        "CI2.5": np.percentile(importance, 2.5, axis=0),
        "CI97.5": np.percentile(importance, 97.5, axis=0),
    })
    return frame.sort_values("mean_abs_SHAP", ascending=False), draws


def loocv(x, y):
    mae, rho = [], []
    for seed in range(20):
        predictions = np.empty(len(y))
        for i in range(len(y)):
            keep = np.arange(len(y)) != i
            model = forest(seed, x.shape[1]).fit(x[keep], y[keep])
            predictions[i] = model.predict(x[i:i + 1])[0]
        mae.append(np.abs(y - predictions).mean())
        rho.append(spearmanr(y, predictions).correlation)
    return dict(n=len(y), MAE=np.mean(mae), MAE_sd=np.std(mae), spearman=np.mean(rho),
                spearman_sd=np.std(rho), interpreted=np.mean(rho) >= .4)


def compute(output, rank_python):
    meta = pd.read_csv(DATA / "campaigns.csv").set_index("si_table", verify_integrity=True)
    summaries, metrics, draws = [], [], []
    for table, names in FEATURES.items():
        row = meta.loc[table]
        df = pd.read_csv(DATA / "standardized" / row.standardized_file)
        if (set(df.Table) != {table} or df.Entry.tolist() != list(range(1, 31))
                or df.isna().any().any()):
            raise ValueError(f"Invalid input for {table}")
        variables = names.split()
        x, groups = encode(df, variables)
        for target in row.targets.split():
            print(table, target, flush=True)
            y = df[target].to_numpy()
            s, samples = bootstrap(x, y, groups, variables)
            samples.index.name = "refit"
            samples = samples.reset_index().melt(id_vars="refit", var_name="variable",
                                                 value_name="importance")
            draws.append(samples.assign(Table=table, objective=target))
            s.insert(0, "objective", target)
            s.insert(0, "Table", table)
            summaries.append(s)
            metrics.append(dict(Table=table, objective=target, **loocv(x, y)))
    summary = pd.concat(summaries, ignore_index=True)
    pd.concat(draws).to_csv(output / "bootstrap_refits.csv", index=False)
    # Keep the estimator stack separate from the rank sort used for exact ties.
    command = [rank_python, "-B", str(Path(__file__).with_name("rank_refits.py")),
               str(output / "bootstrap_refits.csv")]
    ranks = pd.read_csv(io.BytesIO(subprocess.check_output(command)))
    summary = summary.merge(ranks, on=["Table", "objective", "variable"],
                            how="left", validate="one_to_one")
    summary.to_csv(output / "bootstrap_SHAP_all.csv", index=False)
    pd.DataFrame(metrics).to_csv(output / "loocv_accuracy.csv", index=False)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS / "SHAP")
    parser.add_argument("--tables-only", action="store_true")
    parser.add_argument("--rank-python", type=Path, default=Path(__file__).parent /
                        ".rank-env" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python"))
    args = parser.parse_args()
    if not args.rank_python.is_file():
        parser.error("Set --rank-python to a Python interpreter with NumPy 2.1.3")
    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        parser.error("Choose an empty --output directory to protect existing results.")
    summary = compute(args.output, args.rank_python)
    if not args.tables_only:
        from plot_shap import render
        render(summary, args.output)
    from verify_shap import verify
    verify(args.output)


if __name__ == "__main__":
    main()
