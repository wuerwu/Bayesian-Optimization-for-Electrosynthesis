"""Preview a campaign or collect observations interactively using OpenBox 0.9.0."""
import argparse
import json
import math
import secrets
from dataclasses import asdict, replace
from datetime import datetime
from pathlib import Path

from campaigns import CAMPAIGNS, describe_point, settings


def make_advisor(campaign, options, folder):
    from openbox import Advisor, space as sp

    space = sp.Space()
    for key, spec in campaign.space.items():
        variable = sp.Real if len(spec) == 3 else sp.Categorical
        space.add_variable(variable(key, *spec[:-1], default_value=spec[-1]))
    advisor = Advisor(space, task_id=folder.name, output_dir=str(folder), **options)
    if advisor.initial_configurations[0] != space.get_default_configuration():
        raise RuntimeError("OpenBox did not initialize at the specified first condition.")
    return advisor


def read_value(key, bounds):
    while True:
        raw = input(f"{key} [{bounds[0]}, {bounds[1]}] (q to stop): ").strip()
        if raw.lower() == "q":
            raise SystemExit("Stopped. No incomplete observation was submitted.")
        try:
            value = float(raw)
            if math.isfinite(value) and bounds[0] <= value <= bounds[1]:
                return value
        except ValueError:
            pass
        print("Enter a finite value within the displayed range.")


def objectives(campaign, point, shared=False):
    if shared:
        return {"Yield": 12.26}, [-12.26]
    measured = {}
    values = []
    for key in campaign.objectives:
        if key == "T":
            value = point[key]
        elif key == "E":
            value = read_value("Applied E (V vs Ag/AgCl)", campaign.space[key][:2])
            if not math.isclose(value, point[key], abs_tol=.005):
                print("Applied E differs from the proposal. Both values will be recorded.")
        else:
            bounds = (0, math.inf) if key == "Rate" else (0, 100)
            value = read_value(key if key == "Rate" else key + " (%)", bounds)
        measured[key] = value
        values.append(value if key in ("T", "E") else -value)
    return measured, values


def run(name, campaign, sequence, options, metadata):
    from openbox import Observation

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder = Path(__file__).resolve().parent / "runs" / f"{name}-{sequence or 0}-{stamp}"
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "settings.json").write_text(metadata, encoding="utf-8")
    print("Output:", folder)
    advisor = make_advisor(campaign, options, folder)
    with (folder / "observations.jsonl").open("x", encoding="utf-8") as stream:
        for trial in range(1, campaign.budget + 1):
            config = advisor.get_suggestion()
            point = dict(config)
            labels = describe_point(campaign, point)
            shared = sequence is not None and trial == 1
            print(f"Trial {trial}/{campaign.budget}", point, labels)
            if shared:
                print("Loading the shared S11 starting observation. Do not repeat it.")
            measured, losses = objectives(campaign, point, shared)
            record = dict(trial=trial, sequence=sequence, shared=shared, proposal=point,
                          labels=labels, measured=measured, objectives=losses)
            stream.write(json.dumps(record, default=float) + "\n")
            stream.flush()
            advisor.update_observation(Observation(config=config, objectives=losses))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", choices=CAMPAIGNS)
    parser.add_argument("--sequence", type=int, choices=range(1, 7))
    parser.add_argument("--wide", action="store_true", help="S15/S16 only: assume 1.5-2.5 V")
    parser.add_argument("--seed", type=int, help="Seed for this campaign or individual sequence")
    parser.add_argument("--run", action="store_true", help="Start interactive data collection")
    args = parser.parse_args()
    if (args.campaign == "parallel") != (args.sequence is not None):
        parser.error("--sequence is required for parallel and invalid otherwise")
    c = CAMPAIGNS[args.campaign]
    if args.wide:
        if c.source not in ("S15", "S16"):
            parser.error("--wide is restricted to S15 and S16")
        c = replace(c, space=dict(c.space, E=(1.5, 2.5, c.space["E"][-1])))
    seed = args.seed
    if seed is None:
        seed = 1 if len(c.objectives) > 1 else secrets.randbelow(2**31 - 1)
    if not 0 <= seed < 2**31:
        parser.error("Seed must be in [0, 2147483647]")
    options = settings(c, seed)
    metadata = json.dumps(dict(campaign=args.campaign, sequence=args.sequence,
                               wide=args.wide, advisor=options, **asdict(c)), indent=2)
    print(metadata)
    if args.run:
        run(args.campaign, c, args.sequence, options, metadata)


if __name__ == "__main__":
    main()
