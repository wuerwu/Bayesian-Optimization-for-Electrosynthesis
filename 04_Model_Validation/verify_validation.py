"""Check all archived predictions and statistics after translating legacy identifiers."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from regression import OUT, META, RESULTS

folder = Path(sys.argv[1]) if len(sys.argv)>1 else OUT
labels = dict(zip(META.legacy_table,META.index))
labels.update({"S3_to_"+a:"S6_to_"+b for a,b in
               [("S12","S15"),("S13","S16"),("Pooled","Pooled")]})
for name in ("Fig2e_Origin","Fig2e_metrics_by_seed","Validation_summary","Metrics_by_seed","Predictions","TableS17"):
    new = pd.read_csv(folder/(name+".csv"))
    if name=="TableS17":
        ref = pd.read_csv(RESULTS/"TableSD_results.csv")
        ref["Table"] = ref.pop("campaign").str.extract(r"Fig\. (\w+)",expand=False).map(
            {"2d":"S6","3c":"S7","4d":"S12"})
        for data in (ref,new):
            data["variables_removed"] = data.variables_removed.map(lambda x:sorted(x.split(", ")))
        ref = ref[new.columns]
    else:
        ref = pd.read_csv(RESULTS/(name+".csv"))
        for key in ("split","table"):
            if key in ref:
                ref[key] = ref[key].map(labels)
    pd.testing.assert_frame_equal(new,ref,rtol=0,atol=1e-10)
    print(name,len(new),"verified")
