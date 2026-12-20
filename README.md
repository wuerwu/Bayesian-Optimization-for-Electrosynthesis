# Bayesian optimization for electrochemical synthesis

This repository contains code, tabulated experimental data, and derived results for the paper's Bayesian optimization campaigns. The deposited tables and analysis outputs are a record of the reported experiments. Use the standardized optimizer to start new campaigns.

## Repository map

| Directory | Contents |
| --- | --- |
| [01_Optimization](01_Optimization/README.md) | Archived optimizer scripts and a documented, interactive OpenBox implementation. |
| [02_Experimental_Data](02_Experimental_Data/README.md) | Source transcriptions, seven standardized campaign CSVs, a campaign index, and field definitions. |
| [03_SHAP_Analysis](03_SHAP_Analysis/README.md) | Bootstrap SHAP analysis and leave-one-out screening for Figures 2d, 3c, 4d, 5d, and S27. |
| [04_Model_Validation](04_Model_Validation/README.md) | Model validation, Figure 2e, and the Table S17 variable-removal reconstruction. |
| [05_Benchmark](05_Benchmark/README.md) | Archived emulator inputs and optimizer runs, plus benchmark analysis. |
| [06_Results](06_Results/) | Deposited CSV summaries and figures. |

The standardized experimental tables cover 210 reported observations in S6, S7, and S12–S16. See the [data dictionary](02_Experimental_Data/data_dictionary.csv) for units and feature roles. Benchmark evaluations are simulations on fitted yield emulators. The original scripts preserve older settings and paths. Some standardized campaign settings and the Table S17 program are documented reconstructions where the historical implementation is unavailable.

## Set up

Run these commands from the repository root (`GitHub/`). The examples below use Windows PowerShell. Use Python 3.12 for analysis, Python 3.8 for OpenBox campaigns, and a separate Python 3.12 environment with NumPy 2.1.3 for SHAP ranking.

```powershell
py -3.12 -m venv .venv-analysis
.\.venv-analysis\Scripts\python.exe -m pip install -r requirements.txt
py -3.12 -m venv .venv-rank
.\.venv-rank\Scripts\python.exe -m pip install -r requirements-rank.txt
py -3.8 -m venv .venv-bo
.\.venv-bo\Scripts\python.exe -m pip install -r requirements-bo.txt
```

## Check the deposited data and results

These commands check the standardized data against the source tables and compare the deposited analysis CSVs with their archived references. They do not refit models.

```powershell
.\.venv-analysis\Scripts\python.exe 02_Experimental_Data\standardize.py
.\.venv-analysis\Scripts\python.exe 03_SHAP_Analysis\verify_shap.py
.\.venv-analysis\Scripts\python.exe 04_Model_Validation\verify_validation.py
```

## Recompute analyses

Choose new output directories so the deposited results stay available for comparison. The SHAP runner verifies its new output after fitting. The validation verification command checks the new CSVs against the archive.

```powershell
.\.venv-analysis\Scripts\python.exe 03_SHAP_Analysis\run_shap.py --output output\SHAP --rank-python .\.venv-rank\Scripts\python.exe
.\.venv-analysis\Scripts\python.exe 04_Model_Validation\run_validation.py --output output\Validation
.\.venv-analysis\Scripts\python.exe 04_Model_Validation\ablation.py --output output\Validation
.\.venv-analysis\Scripts\python.exe 04_Model_Validation\plot_validation.py output\Validation
.\.venv-analysis\Scripts\python.exe 04_Model_Validation\verify_validation.py output\Validation
.\.venv-analysis\Scripts\python.exe 05_Benchmark\run_benchmark.py --output output\benchmark
```

The benchmark command uses the archived optimizer runs by default. An independent rerun changed two GP-emulator significance decisions. See the [comparison](05_Benchmark/README.md#independent-simulation-check). A fresh emulator optimization requires the OpenBox environment and is substantially more expensive; see the [benchmark guide](05_Benchmark/README.md) for details.

For a new interactive optimization campaign, see the [campaign guide](01_Optimization/README.md). Running `run.py` without `--run` previews settings; `--run` begins a new campaign and prompts for measured responses. The original observation sequence cannot be reconstructed simply by rerunning the optimizer.
