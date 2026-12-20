"""Emulator benchmark for Reviewer 1, Comment 8 (CS2 revision).

Builds two yield emulators (GP and extra-trees) from the tetralin mono-objective data
(Tables S3, S12, S13) and runs four optimizers on each, 30 seeds x 30 evaluations:
  BO-RF  OpenBox 0.9.0, probabilistic random forest + EI (same settings as the experiment)
  BO-GP  OpenBox 0.9.0, Gaussian process + EI
  RS     uniform random search
  GA     pymoo MixedVariableGA, population 6 (5 generations within 30 evaluations)
Every seed starts from its own random initial points.

Inputs (same folder): emulator_training_data.csv
Outputs (same folder): benchmark_runs.csv (one row per seed, method, emulator and evaluation)
Run: python benchmark_emulator.py
"""
from pathlib import Path
import tempfile
import time
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel as C, Matern, WhiteKernel

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent

# Search space of Tetralin_Mono.py
LO = dict(CatL=0.0, SubC=0.01, SolR=4.0, T=4.0, E=1.8)
HI = dict(CatL=1.0, SubC=0.05, SolR=14.0, T=10.0, E=2.4)
CONT = ["CatL", "SubC", "SolR", "T", "E"]
CATIONS, ANIONS = ["Li", "Bu4N"], ["ClO4", "BF4"]
N_SEEDS, BUDGET, N_INIT = 30, 30, 3


def encode_rows(cont, cation, anion):
    """cont: (n, 5) array in original units; cation/anion: sequences of labels -> (n, 7) in [0, 1]."""
    cont = np.atleast_2d(np.asarray(cont, float))
    z = (cont - np.array([LO[v] for v in CONT])) / np.array([HI[v] - LO[v] for v in CONT])
    return np.column_stack([z, np.asarray([c == "Bu4N" for c in cation], float),
                            np.asarray([a == "BF4" for a in anion], float)])


def encode_df(df):
    return encode_rows(df[CONT].values, df.Cation.values, df.Anion.values)


def make_gp():
    k = (C(1.0, (1e-2, 1e2)) * Matern(length_scale=np.ones(7), length_scale_bounds=(5e-2, 2e1), nu=2.5)
         + WhiteKernel(0.1, (1e-4, 1e0)))
    return GaussianProcessRegressor(kernel=k, normalize_y=True, n_restarts_optimizer=5, random_state=0)


def make_et(seed=0):
    # n_jobs=1: single-point predictions are much faster without thread start-up; results are identical
    return ExtraTreesRegressor(n_estimators=500, min_samples_leaf=2, random_state=seed, n_jobs=1)


def build_emulators(data):
    X, y = encode_df(data), data.Yield.values.astype(float)
    return {"GP": make_gp().fit(X, y), "ExtraTrees": make_et().fit(X, y)}


def emulate(model, cont, cation, anion):
    return np.clip(model.predict(encode_rows(cont, cation, anion)), 0, 100)


def emulator_max(model, n_random=100000, n_refine=20, seed=0):
    """Highest emulated yield in the search space: random sampling per (cation, anion), then a
    vectorised coordinate pattern search from the best n_refine points."""
    rng = np.random.default_rng(seed)
    lo = np.array([LO[v] for v in CONT]); hi = np.array([HI[v] for v in CONT])
    cands = []
    for ca in CATIONS:
        for an in ANIONS:
            cont = lo + rng.random((n_random, 5)) * (hi - lo)
            yv = emulate(model, cont, [ca] * n_random, [an] * n_random)
            cands += [(yv[i], cont[i].copy(), ca, an) for i in np.argsort(-yv)[:n_refine // 4 + 1]]
    out = []
    for y0, x, ca, an in cands:
        step = (hi - lo) * 0.05
        for _ in range(40):
            nb = np.repeat(x[None], 10, 0)
            for j in range(5):
                nb[2 * j, j] += step[j]; nb[2 * j + 1, j] -= step[j]
            nb = np.clip(nb, lo, hi)
            yn = emulate(model, nb, [ca] * 10, [an] * 10)
            k = int(np.argmax(yn))
            if yn[k] > y0 + 1e-9:
                x, y0 = nb[k], yn[k]
            else:
                step /= 2
        out.append((y0, x, ca, an))
    return max(out, key=lambda c: c[0])


# ---------------- optimizers: each returns the list of yields in evaluation order ----------------
def run_openbox(model, seed, surrogate):
    from openbox import Optimizer, space as sp
    space = sp.Space()
    space.add_variables([sp.Real(v, LO[v], HI[v]) for v in CONT]
                        + [sp.Categorical("Cation", CATIONS), sp.Categorical("Anion", ANIONS)])
    ys = []

    def obj(cfg):
        yv = float(emulate(model, [[cfg[v] for v in CONT]], [cfg["Cation"]], [cfg["Anion"]])[0])
        ys.append(yv)
        return {"objectives": [-yv]}

    opt = Optimizer(obj, space, max_runs=BUDGET, surrogate_type=surrogate, acq_type="ei",
                    acq_optimizer_type="local_random", initial_runs=N_INIT, init_strategy="random",
                    random_state=seed, task_id=f"bench_{surrogate}_{seed}",  # random-sampling prob. = advisor default 0.1
                    logging_dir=tempfile.gettempdir())
    opt.run()
    return ys[:BUDGET]


def run_rs(model, seed):
    rng = np.random.default_rng(seed)
    cont = np.column_stack([rng.uniform(LO[v], HI[v], BUDGET) for v in CONT])
    return list(emulate(model, cont, rng.choice(CATIONS, BUDGET), rng.choice(ANIONS, BUDGET)))


def run_ga(model, seed):
    from pymoo.core.mixed import MixedVariableGA
    from pymoo.core.problem import ElementwiseProblem
    from pymoo.core.variable import Choice, Real
    from pymoo.optimize import minimize
    ys = []

    class Prob(ElementwiseProblem):
        def __init__(self):
            vars_ = {v: Real(bounds=(LO[v], HI[v])) for v in CONT}
            vars_.update(Cation=Choice(options=CATIONS), Anion=Choice(options=ANIONS))
            super().__init__(vars=vars_, n_obj=1)

        def _evaluate(self, x, out, *args, **kwargs):
            yv = float(emulate(model, [[x[v] for v in CONT]], [x["Cation"]], [x["Anion"]])[0])
            ys.append(yv)
            out["F"] = -yv

    minimize(Prob(), MixedVariableGA(pop_size=6), ("n_evals", BUDGET), seed=seed, verbose=False)
    return ys[:BUDGET]


METHODS = {"BO-RF": lambda m, s: run_openbox(m, s, "prf"),
           "BO-GP": lambda m, s: run_openbox(m, s, "gp"),
           "RS": run_rs, "GA": run_ga}


def run_all(emulators, seeds=range(N_SEEDS), methods=METHODS, out_csv=None):
    rows = []
    for emu_name, model in emulators.items():
        for meth, fn in methods.items():
            t0 = time.time()
            for s in seeds:
                ys = fn(model, s)
                best = np.maximum.accumulate(ys)
                rows += [dict(emulator=emu_name, method=meth, seed=s, evaluation=i + 1, yield_=ys[i], best_so_far=best[i])
                         for i in range(len(ys))]
            print(f"{emu_name:10s} {meth:6s} {len(list(seeds))} seeds in {time.time() - t0:.0f} s", flush=True)
            if out_csv is not None:  # save after every method so that a lost run keeps what is done
                pd.DataFrame(rows).rename(columns={"yield_": "yield"}).to_csv(out_csv, index=False)
    return pd.DataFrame(rows).rename(columns={"yield_": "yield"})


if __name__ == "__main__":
    import logging
    logging.disable(logging.WARNING)
    data = pd.read_csv(HERE / "emulator_training_data.csv")
    run_all(build_emulators(data), out_csv=HERE / "benchmark_runs.csv")
