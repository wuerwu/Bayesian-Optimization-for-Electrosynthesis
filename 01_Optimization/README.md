# Bayesian optimization campaigns

## Original implementation

The eight archived scripts retain the saved source bytes. These snapshots include
earlier bounds and run limits. Historically, operators entered **negative**
values for responses to maximize. 

## Standardized implementation

Run the following commands inside `Standardized implementation`. Previewing
settings needs only Python. Interactive use and offline checks target Python
3.8.20 and OpenBox 0.9.0. See the [OpenBox interface](https://open-box.readthedocs.io/en/stable/developers_guide/extend_openbox.html).

```console
python run.py --help
python run.py tetralin --seed 17
python run.py tetralin_gp --wide
python run.py parallel --sequence 1
python test_campaigns.py
```

Add `--run` only to start a new interactive campaign. Each invocation starts
fresh. Use `q` at a prompt to stop. A run cannot resume from the log.
The time-stamped folder under `runs/` stores settings, proposed conditions,
decoded labels, measured values and signed OpenBox objectives. Keep these
files separate from the deposited experimental data.

Enter yield and FE as **nonnegative percentages**, e.g. 85 for 85%, and rate
in Table S14 units. The program negates each once. Time is taken from the
proposal. For the potential objective, enter the applied positive potential
in V vs Ag/AgCl and then the yield. The model uses the proposed conditions as
features. A warning flags discrepancies between proposed and entered voltage.
Only enter results corresponding to the displayed experiment.

| Command argument | SI | Original script or reconstruction | Budget and changes |
|---|---|---|---|
| tetralin | S6 | Tetralin_Mono.py | 30, starting at the catalyst-free control |
| tetralin_multi | S7 | Tetralin_Multi.py | 30, first E manually set to 2.00 V |
| indane | S8 | Indane.py | 10 performed, archived limit 30 |
| parallel | S11 | 2,3-dihydrobenzofuran.py | Six independent processes, AddL 0–1 mmol, starting CatL 0.30 mg |
| styrene | S12 | Styrene_Multi.py | 30, E 1.0–1.8 V, first E 1.20 V |
| cleavage | S13 | Phenylethyl alcohol_Multi.py | 30, E 1.6–2.4 V, first E 1.60 V |
| time | Fig. S13 | Multiple Objective-Time.py (June 2023) | 30 maximum, minimize time and maximize yield |
| potential | Fig. S14 | Multiple Objective-Potential.py (November 2023) | 30 maximum, minimize potential and maximize yield |
| amine | S14 | Reconstructed from Table S14 | 30, maximize yield, FE and rate |
| tetralin_gp | S15 | Reconstructed from Tables S2 and S15 | 30, GP, first SolR 5.61 |
| tetralin_rf2 | S16 | Reconstructed from Tables S2 and S16 | 30, PRF, first CatL 0.94 mg and Bu4NBF4 |

For S11 launch one process per sequence with `--sequence 1` through
`--sequence 6` and `--run`. Each process loads the same published starting
yield of 12.26% once. Enter four new responses per process, one per round.
Only that process receives those responses. Count the shared observation
once across all logs (1 + 6 × 4 = 25). The historical coordination was manual.
Time and Potential used fixed Bu4NClO4 and were stopped manually at about
22 experiments. 

### Interpretation and limitations

- Real variables in `campaigns.py` specify minimum, maximum and starting value.
  Categorical variables specify choices and starting value. For S7, indices
  below 2 select Li or ClO4 and all others select Bu4N or BF4. S12 uses
  Br, Cl, I and S13 uses Ni, Ni-Fe, Ni-Co, Ni-Mn in successive unit intervals
  starting at 1, with the last endpoint included. These last two orders are
  standardized conventions. The historical orders were not retained.
- S12 uses water volume percent directly with assumed bounds 10–80 and
  starting value 10. The displayed ACN/water ratio is (100 − water%)/water%.
  The archived 1–20 ratio cannot account for all reported percentages under
  this conversion. The standardized parameterization changes the sampling
  distribution. Historical observations are unchanged.
- Single objectives use EI with three initial points. Multiple objectives
  use EHVI and a seed of 1 by default. The original two-objective designs
  use a starting point plus 11 Sobol points. The sampler warns that 11 is
  not a power of two. Preserve the reported budget of 12. Single-objective
  seeds are generated per launch unless specified. Use distinct seeds for
  separate parallel sequences and record them for repeat runs.
- No original S14–S16 scripts were located. These entries are reconstructions
  within the standardized implementation. S14 uses observed continuous extrema,
  explicit categories, the first row followed by 11 random initial points,
  PRF, EHVI and an assumed reference point [5, 5, 5]. OpenBox 0.9.0 Sobol
  sampling does not support these categorical inputs. S15 and S16 use the
  main campaign initialization strategy and the first row of each table.
- S15 and S16 use the S6 potential interval 1.8–2.4 V by default. S15 entry
  22 (1.69 V) and S16 entry 6 (2.43 V) fall outside it. The optional
  `--wide` interval 1.5–2.5 V includes all observations, but its historical
  use is unverified. Neither choice modifies the CSV files or benchmark.
- These commands support new experiments. They do not replay the published
  sequence. Changing bounds, encodings, random seeds or software versions
  can change proposals. Historical table numbers in CSV filenames predate
  the revision. The SI references above use revised numbering.
