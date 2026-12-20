# Bootstrap SHAP and leave-one-out screening

Use `run_shap.py` for Figures 2d, 3c, 4d, 5d and S27. The archived
`shap_bootstrap_figures.py` retains its original paths and draft plotting code.

## Reproduce

From this directory, use a fresh Python 3.12 environment. Fit models in this environment and keep the ranking dependency in a
second environment. On Windows, from the active model environment, run

```console
python -m pip install -r requirements.txt
python -m venv .rank-env
.\.rank-env\Scripts\python.exe -m pip install numpy==2.1.3
python ../02_Experimental_Data/standardize.py
python run_shap.py --output ../06_Results/SHAP_new
python verify_shap.py --output ../06_Results/SHAP_new
```

On Linux or macOS use `.rank-env/bin/python` in the installation
command. To reuse an existing rank environment, pass its interpreter path
via `--rank-python`. Choose a new or empty output directory. The default points to the
[deposited run](../06_Results/SHAP/), so use a different directory to rerun.
Add `--tables-only` to skip plotting. Run `python verify_shap.py` alone to check
the deposited results without refitting. The analysis reads standardized
data relative to the scripts. No optimization or instrument access is needed.

## Data and figures

| SI data | Main panel | S27 | Responses in S27 |
|---|---|---|---|
| S6 | 2d | a | Yield |
| S7 | 3c (yield only) | b–c | Yield, FE |
| S12 | 4d | d–e | Yield, FE |
| S13 | — | f–g | Yield, FE |
| S14 | 5d | h–j | Yield, FE, rate |

The revised SI table captions and [campaign index](../02_Experimental_Data/campaigns.csv)
identify C–C cleavage as S13. S6 uses the Origin export. Each campaign has
30 experiments. Fit a separate post hoc forest per response. Table and entry
identifiers are excluded. Binary factors use 0/1 in sorted order. Factors
with more levels use one indicator per level. Within each observation, sum
the signed contributions of a factor's columns before taking the absolute value.

## Computation

- Ten trees per forest, bootstrap sampling, minimum split size 3, minimum
  leaf size 3, unlimited depth and ceil(5p/6) features per split after encoding.
- Restart NumPy's default generator at seed 0 per response. Each of 200 refits
  samples 30 rows with replacement and uses the refit index as forest seed.
  Evaluate TreeSHAP on all 30 original rows. Report mean absolute importance,
  its 2.5th and 97.5th percentiles across refits and rank frequencies.
- For leave-one-out cross-validation, refit 30 times per seed (0–19).
  Compute MAE and Spearman correlation across the 30 predictions for each
  seed, then report the mean and population standard deviation across seeds.
  Only S7 FE falls below the descriptive 0.4 correlation threshold. S27c
  is hatched and excluded from interpretation. Importance describes fitted
  predictions and does not establish causality.

## Files

- `bootstrap_refits.csv` contains each refit's mean absolute importance.
- `bootstrap_SHAP_all.csv` contains 68 variable–response summaries.
- `loocv_accuracy.csv` contains ten screening summaries. Full model
  validation and external testing are separate analyses.
- PNG and PDF files present the same statistics in a standalone layout.

## Reproducibility check

The archived script assigns ordinal ranks with two NumPy argsort calls.
Equal importance values can receive different ranks across NumPy builds.
On the tested Windows system, NumPy 1.26.4 changed six bottom-two
frequencies by 1/200 relative to the archive. These involved zero-valued
ties in S7 yield, S7 FE and S14 FE. The isolated NumPy 2.1.3 ranking step
reproduced all archived frequencies from the same refits. It reads only
the new refit values. The historical NumPy build is unknown.

The deposited run used Python 3.12.7 and the versions in requirements.txt
for modeling. The verification script aligns legacy campaign labels with
revised table IDs, objectives and variables. It requires exact agreement
for sample counts, interpretation flags and both rank frequencies.
The absolute tolerance for continuous statistics is 1e-10.
All 68 SHAP rows and 10 screening rows passed. The largest absolute
difference relative to the archived CSVs was 3.56e-15 or less.
