"""Standardized implementation. See ../README.md for evidence and assumptions."""
from dataclasses import dataclass, field
from typing import Dict, Tuple


@dataclass
class Campaign:
    source: str
    space: Dict
    objectives: Tuple[str, ...] = ("Yield",)
    budget: int = 30
    model: str = "prf"
    indices: Dict = field(default_factory=dict)
    note: str = ""


# Real: (lower, upper, default). Categorical: (choices, default).
LI = (("Li", "Bu4N"), "Li")
CLO = (("ClO4", "BF4"), "ClO4")
BASE = dict(CatL=(0, 1, 0), SubC=(.01, .05, .026), SolR=(4, 14, 9),
            T=(4, 10, 6), E=(1.8, 2.4, 2.16))
MONO = dict(BASE, SubC=(.01, .05, .038), SolR=(4, 14, 5.6),
            T=(4, 10, 5.1), E=(1.8, 2.4, 1.91), Cation=LI, Anion=CLO)
EXPANDED = dict(BASE, AddL=(0, 1, 0), Cation=(LI[0], "Bu4N"), Anion=CLO)
PAIR = ("Yield", "FE")
FIXED = "Fixed electrolyte: Bu4NClO4. Stop manually if needed."
REBUILT = "Reconstructed from published conditions; historical script unavailable."
CAMPAIGNS = {
    "tetralin": Campaign("S6", MONO),
    "tetralin_multi": Campaign("S7", dict(BASE, CatL=(0, 1, .3), E=(1.8, 2.4, 2),
        Cation=(1, 3, 3), Anion=(1, 3, 1)), PAIR,
        indices={"Cation": LI[0], "Anion": CLO[0]}),
    "indane": Campaign("S8", EXPANDED, budget=10),
    "parallel": Campaign("S11", dict(EXPANDED, CatL=(0, 1, .3)), budget=5,
        note="Shared entry 1 (12.26% yield), followed by four independent trials per sequence."),
    "styrene": Campaign("S12", dict(CatL=(0, 1, .5), H2OL=(10, 80, 10),
        SubC=(.01, .1, .05), EleL=(0, .2, .1), Anion=(1, 4, 1),
        T=(4, 10, 6), E=(1, 1.8, 1.2)), PAIR, indices={"Anion": ("Br", "Cl", "I")},
        note="H2OL is water vol% (assumed bounds). Halide order is a convention."),
    "cleavage": Campaign("S13", dict(CatT=(1, 5, 1), CatL=(0, 2, 2),
        SubC=(.01, .05, .015), H2OL=(1, 20, 10), T=(12, 20, 20),
        E=(1.6, 2.4, 1.6)), PAIR, indices={"CatT": ("Ni", "Ni-Fe", "Ni-Co", "Ni-Mn")},
        note="Catalyst order is a convention."),
    "time": Campaign("Fig. S13", BASE, ("T", "Yield"), note=FIXED),
    "potential": Campaign("Fig. S14", BASE, ("E", "Yield"), note=FIXED),
    # The following three entries are reconstructions within the standardized version.
    "amine": Campaign("S14", dict(Cat=(("Ni", "Ni-Fe", "Ni-Co", "Ni-Mn"), "Ni-Mn"),
        CatB=(("Carbon", "Ni foam"), "Ni foam"), Cation=(("Na", "K"), "K"),
        SubC=(.032, .287, .033), BasC=(.28, 1, 1), T=(.59, 3.78, 3), E=(.51, .88, .6)),
        ("Yield", "FE", "Rate"), note=REBUILT + " Bounds are observed extrema."),
    "tetralin_gp": Campaign("S15", dict(MONO, SolR=(4, 14, 5.61)), model="gp", note=REBUILT),
    "tetralin_rf2": Campaign("S16", dict(MONO, CatL=(0, 1, .94), SubC=(.01, .05, .021),
        SolR=(4, 14, 12.6), Cation=(LI[0], "Bu4N"), Anion=(CLO[0], "BF4"),
        T=(4, 10, 8.2), E=(1.8, 2.4, 2.32)), note=REBUILT),
}


def settings(campaign, seed):
    count = len(campaign.objectives)
    options = dict(num_objectives=count, num_constraints=0, surrogate_type=campaign.model,
                   acq_optimizer_type="local_random", random_state=seed, rand_prob=.1)
    if count == 1:
        return dict(options, acq_type="ei", initial_trials=3, init_strategy="random_explore_first")
    reference = {"T": [10, 0], "E": [2.4, 0]}.get(campaign.objectives[0], [5] * count)
    return dict(options, acq_type="ehvi", initial_trials=12, init_strategy="default" if campaign.source == "S14" else "sobol",
                ref_point=reference)


def describe_point(campaign, point):
    labels = {}
    for key, choices in campaign.indices.items():
        # Left-closed intervals with the upper endpoint in the last interval.
        labels[key] = choices[min(int(point[key]), len(choices)) - 1]
    if campaign.source == "S12":
        labels["ACN_to_water"] = (100 - point["H2OL"]) / point["H2OL"]
    return labels
