"""Compare every archived SHAP and screening statistic using unique semantic keys."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

RESULTS = Path(__file__).resolve().parents[1] / "06_Results"
SHAP_NAMES = {"Fig2d tetralin mono": "S6", "Fig3c tetralin multi": "S7",
              "Fig4d epoxidation": "S12", "FigS C–C cleavage": "S13", "Fig5d AOR": "S14"}
ACCURACY_NAMES = {"Tetralin, single-objective": "S6", "Tetralin, multi-objective": "S7",
                  "Olefin epoxidation": "S12", "C–C cleavage": "S13", "Amine oxidation": "S14"}


def verify(output):
    report = []
    for archived, current, mapping, count in [
        ("bootstrap_SHAP_all.csv", "bootstrap_SHAP_all.csv", SHAP_NAMES, 68),
        ("TableSE_model_accuracy.csv", "loocv_accuracy.csv", ACCURACY_NAMES, 10),
    ]:
        ref = pd.read_csv(RESULTS / archived, float_precision="round_trip")
        new = pd.read_csv(output / current, float_precision="round_trip")
        ref["Table"] = ref.pop("campaign").map(mapping)
        keys = ["Table", "objective"] + (["variable"] if "variable" in ref else [])
        ref = ref.set_index(keys, verify_integrity=True).sort_index()
        new = new.set_index(keys, verify_integrity=True).sort_index()
        if len(new) != count or not ref.index.equals(new.index) or set(ref) != set(new):
            raise ValueError(f"{current}: inconsistent table, target or variable keys")
        for col in ref:
            diff = (new[col].astype(float) - ref[col].astype(float)).abs()
            tol = 0 if col in ("interpreted", "n", "P(top)", "P(bottom two)") else 1e-10
            failed = diff.isna() | (diff > tol)
            report.append(dict(file=current, statistic=col, rows=count, max_abs_error=diff.max(),
                               tolerance=tol, mismatches=int(failed.sum())))
            if failed.any():
                print(col, diff[failed].to_string())
    results = pd.DataFrame(report)
    print(results.to_string(index=False))
    if results.mismatches.sum():
        raise ValueError("Archived results differ. Inspect the rows listed above.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS / "SHAP")
    verify(parser.parse_args().output)
