from pathlib import Path
import numpy as np,pandas as pd,sklearn
from sklearn.ensemble import RandomForestRegressor
from scipy.stats import spearmanr
import math
out=Path(__file__).resolve().parent
t=out.parent
r2=t/'R1-2_TableSD'
r5=t/'R1-5_SHAP'
ref=pd.read_csv(r5/'TableSE_model_accuracy.csv')
base=['CatL','SubC','SolR','Cation','Anion','T','E']
spec=[('S3',r2/'TableS3_tetralin_mono_OriginExport.csv',base,['Yield']),
 ('S4',r2/'TableS4_tetralin_multi_transcribed.csv',base,['Yield','FE']),
 ('S9',r2/'TableS9_epoxidation_transcribed.csv',['CatL','H2OL','SubC','EleL','Anion','T','E'],['Yield','FE']),
 ('S10',r5/'TableS10_CCcleavage_transcribed.csv',['Cat','CatL','SubC','H2OL','T','E'],['Yield','FE']),
 ('S11',r5/'TableS11_AOR_transcribed.csv',['Cat','CatB','Cation','SubC','BasC','T','E'],['Yield','FE','Rate'])]
def encode(train,test,cols):
    def one(df):
        xs=[]
        for c in cols:
            if train[c].dtype=='object':
                lev=sorted(train[c].unique())
                assert set(df[c])<=set(lev)
                for opt in (lev[1:] if len(lev)==2 else lev):
                    xs.append((df[c]==opt).to_numpy(float))
            else:xs.append(df[c].to_numpy(float))
        return np.array(xs).T
    return one(train),one(test)
rows=[]; points=[]; metrics=[]
def assess(label,train,test,cols,obj):
    x,z=encode(train,test,cols)
    assert np.isfinite(x).all() and np.isfinite(z).all()
    assert not set(map(tuple,x)).intersection(map(tuple,z)),label
    y=train[obj].to_numpy(); w=test[obj].to_numpy()
    assert np.isfinite(y).all() and np.isfinite(w).all()
    hold=np.median(y)
    mae=[];rho=[];ps=[]
    for seed in range(20):
        model=RandomForestRegressor(n_estimators=10,bootstrap=True,max_features=math.ceil(5*x.shape[1]/6),min_samples_split=3,min_samples_leaf=3,random_state=seed)
        pred=model.fit(x,y).predict(z)
        ps.append(pred); mae.append(np.abs(w-pred).mean());rho.append(spearmanr(w,pred).correlation)
        metrics.append([label,obj,seed,mae[-1],rho[-1]])
    ps=np.asarray(ps)
    for i,(_,a) in enumerate(test.iterrows()):
        points.append([label,obj,a.get('Table',label),a.Entry,w[i],ps[:,i].mean(),ps[:,i].std(),hold,np.abs(ps[:,i]-w[i]).mean(),abs(hold-w[i]),*ps[:,i]])
    rows.append([label,obj,len(y),len(w),np.mean(mae),np.std(mae),np.mean(rho),np.std(rho),np.abs(hold-w).mean()])
for k,path,cols,objs in spec:
    df=pd.read_csv(path)
    assert list(df.Entry)==list(range(1,31))
    for obj in objs:assess(k,df.iloc[:24],df.iloc[24:],cols,obj)
a=pd.read_csv(spec[0][1])
b=pd.read_csv(t/'R1-8_benchmark/TableS12_S13_transcribed.csv')
assert len(b)==60 and b.groupby('Table').size().tolist()==[30,30]
b=b.loc[~((b.Table=='S12')&(b.Entry==1))].copy()
assert not b.duplicated(base).any()
for table in ['S12','S13','Pooled']:
    test=b if table=='Pooled' else b[b.Table==table]
    assess('S3_to_'+table,a,test,base,'Yield')
summary=pd.DataFrame(rows,columns=['split','objective','n_train','n_test','MAE','SD_MAE','rho','SD_rho','median_MAE'])
assert list(summary.objective[:10])==list(ref.objective)
summary['LOO_MAE']=ref.MAE
summary['LOO_rho']=ref.spearman
summary['LOO_MAE_sd']=ref.MAE_sd
summary['LOO_rho_sd']=ref.spearman_sd
assert np.isfinite(summary.rho).all()
print(sklearn.__version__,summary.iloc[:,:9].round(4).to_string(index=False),sep='\n')
summary.to_csv(out/'Validation_summary.csv',index=False)
pd.DataFrame(points,columns=['split','objective','table','entry','observed','predicted_mean','predicted_sd','median_train','RF_absolute_error_seed_mean','baseline_error']+['seed_'+str(i) for i in range(20)]).to_csv(out/'Predictions.csv',index=False)
pd.DataFrame(metrics,columns=['split','objective','seed','MAE','rho']).to_csv(out/'Metrics_by_seed.csv',index=False)
