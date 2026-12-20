# Yield emulator benchmark

Use [run_benchmark.py](run_benchmark.py) from the repository root. The default
analysis validates the 89 training observations against S6, S15 and S16,
excluding the shared S15 control. The archived training file uses legacy
labels S3, S12 and S13. All observations are retained even if their potential
lies outside the simulated search domain of 1.8–2.4 V.

## Reproduce the paper from stored evaluations

```powershell
.\.venv-analysis\Scripts\python.exe 05_Benchmark\run_benchmark.py --output output\benchmark
```

The script checks each seed and evaluation, cumulative best yield, eight
summaries and six pairwise tests against archived CSVs. See the
[results](../06_Results/Benchmark/). Figure S28 displays the median and
interquartile range of cumulative best yield. Table S18 uses the last
evaluation of each run, two-sided Mann–Whitney U tests against BO-RF
and Holm correction within each emulator. Multiply the fraction reaching
90% of the stored maximum by 30 to recover the count.

## Run new simulations

Use the environments from the [repository guide](../README.md).
Choose a new output folder. The default is four worker processes.

```powershell
.\.venv-analysis\Scripts\python.exe 05_Benchmark\run_benchmark.py --fresh --bo-python .\.venv-bo\Scripts\python.exe --output output\fresh
```

The two environments independently fit a Gaussian process and a 500-tree
ExtraTrees model. The OpenBox environment runs BO-RF and BO-GP with expected
improvement and three random starting points. The analysis environment runs
uniform random search and pymoo MixedVariableGA with population six.
Each method evaluates 30 conditions for each seed from 0 to 29 on each
emulator. The two raw CSVs are checked before analysis. Use `--collect`
instead of `--fresh` to analyze a folder containing only bo.csv and other.csv.

The archived maxima and plot-title LOOCV correlations are held fixed.
The new run does not re-estimate those quantities. The comparison file
reports maximum absolute differences from the archive by method and
emulator. Small numerical changes can alter later adaptive proposals.
Use the archived evaluation route for the published results.

The historical scripts are dependencies of the runner. Do not execute
benchmark_emulator.py directly in this folder because its original main
block writes to benchmark_runs.csv.

## Independent simulation check

The [fresh run](../06_Results/Benchmark_fresh/) used Python 3.8.20 for
OpenBox and Python 3.12.7 for GA and RS. The two families were run separately
with eight and four workers respectively, then combined using `--collect`.
All 7,200 evaluations were present. GA and RS agreed with the archive to
within 2e-12 percentage points. All three initial simulated responses in
each BO run agreed to within 1e-6. The earliest divergence occurred at
evaluation 4 for BO-GP. The archived logs contain responses, not proposed
coordinates or complete random states, so the cause remains unresolved.

| Emulator | Comparison | Archived Holm p | Fresh Holm p |
|---|---|---:|---:|
| GP | BO-RF vs BO-GP | 0.07837 | 0.00288 |
| GP | BO-RF vs RS | 0.02293 | 0.16238 |

These two comparisons change significance at 0.05. The GP comparison with
GA and all three ExtraTrees comparisons remain below 0.05. The deposited
Table S18 and Figure S28 are reproducible from the archived trajectories.
The independent simulation does not establish exact BO trajectory replay.
