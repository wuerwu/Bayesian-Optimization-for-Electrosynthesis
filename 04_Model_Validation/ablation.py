"""Reconstruction of Table S17. The original ablation program was unavailable."""
import argparse
from pathlib import Path
import pandas as pd
from regression import OUT, RESULTS, FEATURES, META, load, loo, save


def calculate(folder):
    importance = pd.read_csv(RESULTS / "SHAP/bootstrap_SHAP_all.csv")
    rows, scores = [], []
    for table in ("S6", "S7", "S12"):
        data = load(table)
        full = FEATURES[table].split()
        for target in META.loc[table, "targets"].split():
            print("S17", table, target, flush=True)
            subset = importance[(importance.Table == table) & (importance.objective == target)]
            if sorted(subset.variable) != sorted(full) or subset.mean_abs_SHAP.isna().any():
                raise ValueError("Incomplete importance table")
            removed = subset.nsmallest(2, "mean_abs_SHAP").variable.tolist()
            reduced = [k for k in full if k not in removed]
            a = loo(data, full, target)[1]
            b = loo(data, reduced, target)[1]
            rows.append([table, target, ", ".join(removed), a.mean(), a.std(),
                         b.mean(), b.std(), b.mean()-a.mean()])
            scores.extend([table, target, seed, x, y, y-x] for seed, (x, y) in enumerate(zip(a,b)))
    save(pd.DataFrame(rows, columns=["Table","objective","variables_removed","MAE_all",
         "MAE_all_sd","MAE_reduced","MAE_reduced_sd","dMAE"]), folder, "TableS17.csv")
    save(pd.DataFrame(scores, columns=["Table","objective","seed","MAE_all","MAE_reduced",
         "dMAE"]), folder, "TableS17_by_seed.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT)
    folder = parser.parse_args().output
    folder.mkdir(parents=True, exist_ok=True)
    calculate(folder)
