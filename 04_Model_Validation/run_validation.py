"""Figure 2e, Table S3 and the supplementary pooled comparison."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from regression import BASE, FEATURES, META, OUT, encode, load, loo, predict, save


def calculate(folder):
    rows, points, metrics, folds = [], [], [], []

    def assess(label, train, test, columns, obj, cv=None):
        x,z = encode(train,test,columns)
        if set(map(tuple,x)).intersection(map(tuple,z)):
            raise ValueError(f"Training and test overlap in {label}")
        y,w = train[obj].to_numpy(), test[obj].to_numpy()
        baseline = np.median(y)
        ps = np.array([predict(x,y,z,s) for s in range(20)])
        mae = np.abs(ps-w).mean(axis=1)
        rho = np.array([spearmanr(w,p).correlation for p in ps])
        metrics.extend([label,obj,s,mae[s],rho[s]] for s in range(20))
        for i,r in enumerate(test.itertuples()):
            p = ps[:,i]
            points.append([label,obj,r.Table,r.Entry,w[i],p.mean(),p.std(),baseline,
                           np.abs(p-w[i]).mean(),abs(baseline-w[i]),*p])
        rows.append([label,obj,len(y),len(w),mae.mean(),mae.std(),rho.mean(),rho.std(),
                     np.abs(baseline-w).mean(),*(cv or [np.nan]*4)])

    for table, names in FEATURES.items():
        data = load(table)
        for target in META.loc[table,"targets"].split():
            print(table, target, flush=True)
            ps, mae, rho = loo(data,names.split(),target)
            folds.extend([table,target,s,mae[s],rho[s]] for s in range(20))
            if table == "S6":
                fig = pd.DataFrame(dict(Entry=data.Entry, Observed_yield_pct=data.Yield,
                    LOO_mean_pct=ps.mean(axis=0), SD_seeds_pp=ps.std(axis=0)))
                for s,p in enumerate(ps):
                    fig[f"LOO_seed_{s:02d}_pct"] = p
                save(fig,folder,"Fig2e_Origin.csv")
                save(pd.DataFrame(dict(seed=range(20), MAE_pp=mae, Spearman_rho=rho)),
                     folder,"Fig2e_metrics_by_seed.csv")
            assess(table,data.iloc[:24],data.iloc[24:],names.split(),target,
                   [mae.mean(),rho.mean(),mae.std(),rho.std()])

    train = load("S6")
    external = pd.concat([load("S15").iloc[1:],load("S16")],ignore_index=True)
    if external.duplicated(BASE.split()).any():
        raise ValueError("Duplicate external conditions")
    for name in ("S15","S16","Pooled"):
        test = external if name=="Pooled" else external[external.Table==name]
        assess("S6_to_"+name,train,test,BASE.split(),"Yield")
    summary = pd.DataFrame(rows,columns="split objective n_train n_test MAE SD_MAE rho SD_rho median_MAE LOO_MAE LOO_rho LOO_MAE_sd LOO_rho_sd".split())
    save(summary,folder,"Validation_summary.csv")
    save(pd.DataFrame(points,columns="split objective table entry observed predicted_mean predicted_sd median_train RF_absolute_error_seed_mean baseline_error".split()+[f"seed_{i}" for i in range(20)]),folder,"Predictions.csv")
    for records,file in [(metrics,"Metrics_by_seed.csv"),(folds,"LOO_by_seed.csv")]:
        save(pd.DataFrame(records,columns="split objective seed MAE rho".split()),folder,file)
    save(summary.iloc[:10],folder,"TableS3a.csv")
    save(summary.iloc[10:12,:9],folder,"TableS3b.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUT)
    folder = parser.parse_args().output
    folder.mkdir(parents=True, exist_ok=True)
    calculate(folder)
