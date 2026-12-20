"""Run one family of optimizers in its own Python environment."""
import os
for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[key] = "1"
import logging
import tempfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import sys
import numpy as np
import pandas as pd
import benchmark_emulator as bench


def evaluate(job):
    model, emulator, method, seed = job
    logging.disable(logging.WARNING)
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
        tempfile.tempdir = temp
        try:
            values = bench.METHODS[method](model, seed)
        finally:
            logging.shutdown()
            tempfile.tempdir = None
    if len(values) != 30:
        raise ValueError(job[1:])
    return [(emulator,method,seed,i,y,b) for i,(y,b) in
            enumerate(zip(values,np.maximum.accumulate(values)),1)]


if __name__ == "__main__":
    family, destination, workers = sys.argv[1:]
    destination = Path(destination).resolve()
    os.chdir(destination.parent)
    models = bench.build_emulators(pd.read_csv(bench.HERE / "emulator_training_data.csv"))
    names = ["BO-RF","BO-GP"] if family == "bo" else ["GA","RS"]
    jobs = [(model,e,m,s) for e,model in models.items() for m in names for s in range(30)]
    with ProcessPoolExecutor(int(workers)) as pool, destination.open("x",encoding="utf8",newline="") as f:
        import csv
        writer = csv.writer(f)
        writer.writerow(["emulator","method","seed","evaluation","yield","best_so_far"])
        for i,rows in enumerate(pool.map(evaluate,jobs),1):
            writer.writerows(rows)
            f.flush()
            if i%10==0:
                print(family,i,flush=True)
