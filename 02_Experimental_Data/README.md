# Experimental optimization data

Use the seven CSV files in [standardized](standardized/) for the revised SI.
They contain 210 experiments in reported order. Identify each row by
`(Table, Entry)`. Entry numbers restart at 1 in each campaign.

| SI | Campaign | Responses |
|---|---|---|
| [S6](standardized/S6_tetralin.csv) | Tetralin, main RF | Yield |
| [S7](standardized/S7_tetralin_multi.csv) | Tetralin, joint optimization | Yield, FE |
| [S12](standardized/S12_styrene.csv) | Styrene epoxidation | Yield, FE |
| [S13](standardized/S13_cleavage.csv) | Oxidative C–C cleavage | Yield, FE |
| [S14](standardized/S14_amine.csv) | Amine oxidation | Yield, FE, Rate |
| [S15](standardized/S15_tetralin_gp.csv) | Tetralin, GP | Yield |
| [S16](standardized/S16_tetralin_rf2.csv) | Tetralin, second RF | Yield |

See the [data dictionary](data_dictionary.csv) for field definitions and units.
Only fields marked `input` are model features. Responses retain their measured
sign and scale. For example, 85 means 85%. Category labels describe the
experiments directly and do not encode an optimizer index.

## Provenance

The six files named `TableS*.csv` in this directory retain their legacy numbers.
[campaigns.csv](campaigns.csv) maps those numbers to revised SI tables and
the command arguments in [01_Optimization](../01_Optimization/README.md).
Use S6 from the Origin export to retain precision beyond the printed table.
The other five files are transcriptions. These are experimental condition
and response tables, not instrument traces or optimizer logs.

Standardization adds or updates the table identifier and splits the combined
legacy S12/S13 file into S15 and S16. All other fields and their order within
each experiment are preserved. Do not concatenate the source and standardized
files. They describe the same observations.

## Analysis notes

- S6, S7 and S12–S14 supply the ten SHAP targets. S15 and S16 provide
  separate tetralin comparisons. S8–S11 are outside this release subset.
- Keep the catalyst-free S15 entry 1 in the deposited data. The archived
  external validation and emulator training sets omit that entry.
- S15 entry 22 (1.69 V) and S16 entry 6 (2.43 V) retain the source flag
  `E`. It refers to the main RF script bounds and does not invalidate
  either observation. No clipping or adjustment was applied.
- S12 stores water content as a percentage. The archived optimization
  parameter and its uncertain bounds do not affect these measurements.

## Verification

Run `python standardize.py` from this directory with Python 3.8 or later.
The check compares every field with its source after remapping the table
identifier. It also checks entry order, schema, response ranges and flags.
Use `python standardize.py --build` to create missing standardized CSVs.
Existing files are always checked and never overwritten.
