"""Entraîne un RandomForest sur les données préparées.

Entrée : data/processed/train.csv
Sortie : models/model.pkl
"""

from pathlib import Path

import joblib
import pandas as pd
import yaml
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "data" / "processed" / "train.csv"
MODEL = ROOT / "models" / "model.pkl"


def load_params() -> dict:
    with open(ROOT / "params.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)["train"]


def main() -> None:
    params = load_params()
    df = pd.read_csv(TRAIN)
    X = df.drop(columns=["Churn"])
    y = df["Churn"]

    numeric = X.select_dtypes(include="number").columns.tolist()
    categorical = X.select_dtypes(exclude="number").columns.tolist()

    preprocess = ColumnTransformer(
        [
            ("num", "passthrough", numeric),
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
        ]
    )
    model = Pipeline(
        [
            ("preprocess", preprocess),
            (
                "clf",
                RandomForestClassifier(
                    n_estimators=params["n_estimators"],
                    max_depth=params["max_depth"],
                    random_state=params["random_state"],
                    n_jobs=-1,
                ),
            ),
        ]
    )
    model.fit(X, y)

    MODEL.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL)
    print(f"modèle entraîné sur {len(df)} lignes -> {MODEL}")


if __name__ == "__main__":
    main()
