"""Compute rank frequencies from refits in an isolated NumPy environment."""
import csv
import sys
from collections import defaultdict
import numpy as np


def rank(path):
    tasks = defaultdict(dict)
    with open(path, newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            group = tasks[row["Table"], row["objective"]]
            values = group.setdefault(row["variable"], [])
            if int(row["refit"]) != len(values):
                raise ValueError("Missing or unordered refit")
            values.append(float(row["importance"]))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["Table", "objective", "variable", "P(top)", "P(bottom two)"])
    for (table, target), group in tasks.items():
        matrix = np.array(list(group.values())).T.copy()
        if matrix.shape[0] != 200 or not np.isfinite(matrix).all():
            raise ValueError("Expected 200 finite importance values per variable")
        ranks = (-matrix).argsort(axis=1).argsort(axis=1) + 1
        for j, name in enumerate(group):
            writer.writerow([table, target, name, (ranks[:, j] == 1).mean(),
                             (ranks[:, j] >= len(group) - 1).mean()])


if __name__ == "__main__":
    if np.__version__ != "2.1.3":
        raise RuntimeError("Use NumPy 2.1.3 for ranking. See README.md.")
    rank(sys.argv[1])
