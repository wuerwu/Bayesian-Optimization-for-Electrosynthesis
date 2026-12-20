"""Offline checks. No experiment or acquisition optimization is performed."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import run
from campaigns import CAMPAIGNS, describe_point, settings


def preview(*args):
    with patch.object(sys, "argv", ["run.py", *args]), contextlib.redirect_stdout(io.StringIO()) as out:
        run.main()
    return json.loads(out.getvalue())


class Checks(unittest.TestCase):
    def test_initialization(self):
        import openbox
        print("OpenBox", openbox.__version__)
        self.assertEqual(len(CAMPAIGNS), 11)
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            for name, c in CAMPAIGNS.items():
                with self.subTest(name=name):
                    opts = settings(c, 1)
                    opts["logger_kwargs"] = {"logdir": None, "level": "ERROR"}
                    advisor = run.make_advisor(c, opts, Path(tmp))
                    self.assertEqual(len(advisor.initial_configurations), opts["initial_trials"])
                    point = dict(advisor.initial_configurations[0])
                    for k, v in c.space.items():
                        self.assertAlmostEqual(point[k], v[-1])

    def test_inputs(self):
        for name, raw, expected in [
            ("indane", ["-85", "nan", "85"], [-85]),
            ("amine", ["90", "71", ".2"], [-90, -71, -.2]),
            ("potential", ["2.1", "60"], [2.1, -60]),
            ("time", ["60"], [6, -60]),
            ("styrene", ["75", "30"], [-75, -30]),
        ]:
            with patch("builtins.input", side_effect=raw):
                self.assertEqual(run.objectives(CAMPAIGNS[name], {"T": 6, "E": 2.1})[1], expected)
        self.assertEqual(describe_point(CAMPAIGNS["styrene"], {"Anion": 4, "H2OL": 10}),
                         {"Anion": "I", "ACN_to_water": 9})
        self.assertEqual(describe_point(CAMPAIGNS["cleavage"], {"CatT": 2}), {"CatT": "Ni-Fe"})

    def test_ranges(self):
        for name in ("tetralin_gp", "tetralin_rf2"):
            self.assertEqual(preview(name, "--wide")["space"]["E"][:2], [1.5, 2.5])
            self.assertEqual(preview(name)["space"]["E"][:2], [1.8, 2.4])
        self.assertEqual(preview("indane")["budget"], 10)
        self.assertEqual(preview("tetralin_multi")["space"]["E"][-1], 2)

    def test_sequences(self):
        c = CAMPAIGNS["parallel"]
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp, \
                patch.object(run, "__file__", str(Path(tmp) / "run.py")), \
                patch.object(run, "make_advisor") as factory, \
                patch("openbox.Observation"), contextlib.redirect_stdout(io.StringIO()):
            factory.return_value.get_suggestion.return_value = {k: v[-1] for k, v in c.space.items()}
            for i in range(1, 7):
                with patch("builtins.input", side_effect=[str(i)] * 4):
                    run.run("parallel", c, i, settings(c, i), "{}")
            paths = list(Path(tmp).glob("runs/*/observations.jsonl"))
            self.assertEqual(len(paths), 6)
            self.assertEqual(factory.call_count, 6)
            for path in paths:
                rows = [json.loads(line) for line in path.read_text().splitlines()]
                self.assertEqual([row["objectives"][0] for row in rows],
                                 [-12.26] + [-rows[0]["sequence"]] * 4)


if __name__ == "__main__":
    unittest.main()
