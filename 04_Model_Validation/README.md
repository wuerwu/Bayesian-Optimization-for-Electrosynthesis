# Model validation and variable removal

The [deposited results](../06_Results/Validation/) use revised SI identifiers.
The archived Fig2e_LOOCV.py and validate.py preserve the earlier paths and labels.
The new programs read the [standardized data](../02_Experimental_Data/standardized/).
Use Python 3.12 and the Step 4 model environment. The separate ranking environment
is unnecessary here. Run from this directory with a fresh output folder.

```console
python -m pip install -r ../03_SHAP_Analysis/requirements.txt
python run_validation.py --output ../06_Results/Validation_new
python ablation.py --output ../06_Results/Validation_new
python plot_validation.py ../06_Results/Validation_new
python verify_validation.py ../06_Results/Validation_new
```

Run `python verify_validation.py` alone to check the deposited results.
It maps archived S3, S4, S9, S10, S11, S12 and S13 to S6, S7, S12, S13,
S14, S15 and S16 respectively. Numeric checks use absolute tolerance 1e-10.
The fitting scripts create new CSV files exclusively. Plotting regenerates
PNG and PDF files in the selected folder.

## Figure 2e and Table S3

Each seed (0–19) produces 30 leave-one-out predictions per response.
Figure 2e plots S6 mean predictions against observed yields with one standard
deviation across seeds. MAE and Spearman correlation are computed per seed
before averaging. SD uses the population convention. The bars describe seed
variability, not prediction intervals.

TableS3a.csv compares leave-one-out results with training on entries 1–24 and
testing on 25–30 without updates. The baseline predicts the training median.
TableS3b.csv trains on all S6 entries and tests on S15 and S16 separately.
S15 entry 1 is excluded only from evaluation as the shared catalyst-free
control. Validation_summary.csv also retains the archived pooled comparison.
Predictions.csv includes separate and pooled records for the same external
observations. Validation_overview is an additional plot.

## Table S17

ablation.py is an independent reconstruction within the standardized code.
It needs regression.py, standardized data and the Step 4 summary
[bootstrap_SHAP_all.csv](../06_Results/SHAP/bootstrap_SHAP_all.csv).
It does not read archived MAEs to choose variables or calculate errors.
For each of five responses it removes the two lowest mean absolute SHAP
variables, including all indicator columns for a removed factor. The full
and reduced forests use the same splits and seeds. Each uses ten trees,
bootstrap sampling, minimum split and leaf sizes of three, and ceil(5p/6)
candidate features for its own encoded dimension p.

TableS17_by_seed.csv reports paired errors. dMAE is reduced minus full MAE
in percentage points. Selection uses the full campaign's SHAP summary,
so this is a retrospective sensitivity analysis, not nested validation.
