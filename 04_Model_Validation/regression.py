"""Shared regression and data routines for the revised SI."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "02_Experimental_Data"
RESULTS = ROOT / "06_Results"
OUT = RESULTS / "Validation"
META = pd.read_csv(DATA / "campaigns.csv").set_index("si_table", verify_integrity=True)
BASE = "CatL SubC SolR Cation Anion T E"
FEATURES = {"S6": BASE, "S7": BASE, "S12": "CatL H2OL SubC EleL Anion T E",
            "S13": "Cat CatL SubC H2OL T E", "S14": "Cat CatB Cation SubC BasC T E"}


def load(table):
    df = pd.read_csv(DATA / "standardized" / META.loc[table, "standardized_file"])
    if set(df.Table) != {table} or list(df.Entry) != list(range(1, 31)):
        raise ValueError(table)
    return df


def encode(train, test, columns):
    def matrix(df):
        xs = []
        for key in columns:
            if train[key].dtype == object:
                levels = sorted(train[key].unique())
                if not set(df[key]) <= set(levels):
                    raise ValueError(f"Unseen category in {key}")
                for level in (levels[1:] if len(levels) == 2 else levels):
                    xs.append((df[key] == level).to_numpy(float))
            else:
                xs.append(df[key].to_numpy(float))
        x = np.array(xs).T
        if not np.isfinite(x).all():
            raise ValueError("Missing or invalid features")
        return x
    return matrix(train), matrix(test)


def predict(x, y, z, seed):
    model = RandomForestRegressor(n_estimators=10, bootstrap=True, random_state=seed,
        min_samples_split=3, min_samples_leaf=3, max_features=int(np.ceil(5*x.shape[1]/6)))
    return model.fit(x, y).predict(z)


def loo(df, columns, target):
    x, _ = encode(df, df, columns)
    y = df[target].to_numpy()
    predictions = np.empty((20, len(y)))
    for seed in range(20):
        for i in range(len(y)):
            mask = np.arange(len(y)) != i
            predictions[seed, i] = predict(x[mask], y[mask], x[i:i+1], seed)[0]
    mae = np.abs(predictions - y).mean(axis=1)
    rho = np.array([spearmanr(y, p).correlation for p in predictions])
    return predictions, mae, rho


def save(df, folder, name):
    df.to_csv(folder / name, index=False, mode="x")
