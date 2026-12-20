from pathlib import Path
import numpy as np, pandas as pd, sklearn, scipy
from sklearn.ensemble import RandomForestRegressor
from scipy.stats import spearmanr
import os
out=Path(__file__).resolve().parent
t=out.parent
data=pd.read_csv(t/'R1-2_TableSD/TableS3_tetralin_mono_OriginExport.csv')
assert list(data.Entry)==list(range(1,31))
X=data[['CatL','SubC','SolR','Cation','Anion','T','E']].copy()
for col in ['Cation','Anion']:
    levels=sorted(X[col].unique())
    assert len(levels)==2
    X[col]=(X[col]==levels[1]).astype(float)
X=X.to_numpy(dtype=float)
Y=data.Yield.to_numpy()
assert X.shape==(30,7) and np.isfinite(X).all() and np.isfinite(Y).all()
assert np.unique(X,axis=0).shape[0]==30
pred=np.empty((30,20))
for seed in range(20):
    for i in range(len(Y)):
        train=np.arange(len(Y))!=i
        assert train.sum()==29 and not train[i]
        rf=RandomForestRegressor(n_estimators=10,bootstrap=True,max_features=6,min_samples_split=3,min_samples_leaf=3,random_state=seed)
        pred[i,seed]=rf.fit(X[train],Y[train]).predict(X[i:i+1])[0]
mae=np.abs(pred-Y[:,None]).mean(axis=0)
rho=np.array([spearmanr(Y,y).correlation for y in pred.T])
check=np.array([mae.mean(),mae.std(),rho.mean(),rho.std()])
ref=pd.read_csv(t/'R1-5_SHAP/TableSE_model_accuracy.csv').iloc[0]
assert ref.campaign=='Tetralin, single-objective' and ref.objective=='Yield'
print(sklearn.__version__,scipy.__version__,np.__version__,check,flush=True)
np.testing.assert_allclose(check,ref[['MAE','MAE_sd','spearman','spearman_sd']].to_numpy(dtype=float),rtol=0,atol=1e-10)
p=pred.mean(axis=1)
sd=pred.std(axis=1)
print("mean predictions only",abs(Y-p).mean(),spearmanr(Y,p).correlation, np.min(p),np.max(p))
df=pd.DataFrame({'Entry':data.Entry,'Observed_yield_pct':Y,'LOO_mean_pct':p,'SD_seeds_pp':sd})
for k in range(20):df[f'LOO_seed_{k:02d}_pct']=pred[:,k]
df.to_csv(out/'Fig2e_Origin.csv',index=False)
pd.DataFrame({'seed':range(20),'MAE_pp':mae,'Spearman_rho':rho}).to_csv(out/'Fig2e_metrics_by_seed.csv',index=False)
