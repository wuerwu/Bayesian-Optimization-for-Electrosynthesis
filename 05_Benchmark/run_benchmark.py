"""Reproduce S28 and S18 from archived runs, or generate a separate simulation."""
import argparse
from pathlib import Path
import subprocess
import sys
import numpy as np
import pandas as pd
from analyze_benchmark import EMUS, METHODS, summarize, curves, plot

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = ROOT / "06_Results"
KEYS = ["emulator","method","seed","evaluation"]


def validate(runs):
    runs = runs.sort_values(KEYS).reset_index(drop=True)
    expected = pd.MultiIndex.from_product([EMUS,METHODS,range(30),range(1,31)],names=KEYS)
    if not runs.set_index(KEYS).index.equals(expected.sort_values()):
        raise ValueError("Expected 240 complete runs of 30 evaluations each")
    if not runs["yield"].between(0,100).all():
        raise ValueError("Invalid simulated yield")
    np.testing.assert_allclose(runs.best_so_far, runs.groupby(KEYS[:3])["yield"].cummax(),
                               atol=1e-10,rtol=0)
    return runs


def check_training():
    data = ROOT / "02_Experimental_Data"
    batches = []
    for row in pd.read_csv(data / "campaigns.csv").itertuples():
        if row.si_table in ("S6","S15","S16"):
            df = pd.read_csv(data / "standardized" / row.standardized_file)
            if row.si_table == "S15":
                df = df[df.Entry != 1]
            batches.append(df.assign(Table=row.legacy_table))
    actual = pd.read_csv(HERE / "emulator_training_data.csv")
    expected = pd.concat(batches,ignore_index=True)[actual.columns]
    pd.testing.assert_frame_equal(actual,expected,check_exact=True)


def report(runs, folder, archived):
    maxima = pd.read_csv(HERE / "emulator_maxima.csv",index_col=0)
    summary, tests = summarize(runs, maxima)
    for frame, name in [(summary,"benchmark_summary"),(tests,"pairwise_tests")]:
        if archived:
            ref = pd.read_csv(RESULTS / f"TableSF_{name}.csv")
            pd.testing.assert_frame_equal(frame,ref,atol=1e-12,rtol=0)
        frame.to_csv(folder / f"TableS18_{name}.csv",index=False,mode="x")
    cv = curves(runs)
    cv.to_csv(folder / "FigS28_curves.csv",index=False,mode="x")
    for ext in ("pdf","png"):
        plot(cv,maxima,folder / f"FigS28.{ext}")
    print(summary[["emulator","method","final_best_median","frac_seeds_reaching_target"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=RESULTS/"Benchmark")
    parser.add_argument("--fresh",action="store_true")
    parser.add_argument("--bo-python",type=Path)
    parser.add_argument("--workers",type=int,default=4)
    parser.add_argument("--collect",action="store_true",help="Analyze existing bo.csv and other.csv")
    args = parser.parse_args()
    folder = args.output.resolve()
    if args.fresh and (args.collect or not args.bo_python or not args.bo_python.is_file()):
        parser.error("Supply --bo-python for a fresh simulation without --collect")
    check_training()
    ref = validate(pd.read_csv(HERE / "benchmark_runs.csv"))
    if not args.collect:
        folder.mkdir(parents=True, exist_ok=False)
    if args.fresh:
        for exe, group in [(args.bo_python,"bo"), (sys.executable,"other")]:
            subprocess.run([str(exe),"-B",str(HERE/"simulate.py"),group,
                            str(folder / (group+".csv")),str(args.workers)],check=True)
    if args.fresh or args.collect:
        runs = validate(pd.concat([pd.read_csv(folder / (k+".csv")) for k in ("bo","other")]))
        comparison = ref[KEYS].copy()
        for field in ["yield","best_so_far"]:
            comparison[field+"_abs_error"] = (runs[field]-ref[field]).abs()
        comparison.groupby(KEYS[:2]).max(numeric_only=True).filter(like="error").to_csv(
            folder / "comparison.csv",mode="x")
        report(runs,folder,False)
    else:
        report(ref,folder,True)


if __name__ == "__main__":
    main()
