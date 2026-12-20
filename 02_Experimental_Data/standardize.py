"""Check the standardized tables or create missing copies with --build."""
import argparse
import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "standardized"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        fields = reader.fieldnames
        rows = list(reader)
    if not fields or len(fields) != len(set(fields)) or any(
        None in row or None in row.values() for row in rows
    ):
        raise ValueError(f"Malformed CSV: {path}")
    return fields, rows


def check(condition, message):
    if not condition:
        raise ValueError(message)


def main(build=False):
    _, meta = read(ROOT / "campaigns.csv")
    _, schema = read(ROOT / "data_dictionary.csv")
    check([m["si_table"] for m in meta] == ["S6", "S7", "S12", "S13", "S14", "S15", "S16"],
          "Unexpected SI table list")
    tables = []
    for m in meta:
        si, old = m["si_table"], m["legacy_table"]
        fields, source = read(ROOT / m["source_file"])
        if "Table" in fields:
            check({r["Table"] for r in source} == {"S12", "S13"} and len(source) == 60, si)
            source = [r for r in source if r["Table"] == old]
        else:
            fields.insert(0, "Table")
        rows = [dict(r, Table=si) for r in source]
        spec = {v["field"]: v for v in schema if v["tables"] == "all" or si in v["tables"].split()}
        check(set(fields) == set(spec), f"{si} schema mismatch")
        check([k for k in fields if spec[k]["role"] == "response"] == m["targets"].split(), si)
        check(len(rows) == int(m["rows"]) == 30, si)
        for i, row in enumerate(rows, 1):
            key = f"{si} entry {i}"
            check(row["Entry"] == str(i), key)
            for k, v in row.items():
                check(v.strip() or k == "OutOfScriptRange", f"{key} missing {k}")
                if spec[k]["type"] == "decimal":
                    check(math.isfinite(float(v)), f"{key} invalid {k}")
                if k in ("Yield", "FE"):
                    check(0 <= float(v) <= 100, f"{key} invalid {k}")
            if "OutOfScriptRange" in row:
                flag = "" if 1.8 <= float(row["E"]) <= 2.4 else "E"
                check(row["OutOfScriptRange"] == flag, f"{key} unexpected flag")
        dest = OUT / m["standardized_file"]
        check(dest.parent == OUT and dest.suffix == ".csv", si)
        tables.append((dest, fields, rows))
    if build:
        OUT.mkdir(exist_ok=True)
    for dest, fields, rows in tables:
        if build and not dest.exists():
            with dest.open("x", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fields, lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
        check(read(dest) == (fields, rows), f"Source mismatch: {dest.name}")
        print(f"{dest.name}: {len(rows)} entries verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="Create missing tables without overwriting")
    main(parser.parse_args().build)
