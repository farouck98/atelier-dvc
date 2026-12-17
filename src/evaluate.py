"""Évalue le modèle sur le jeu de test.

Sorties : metrics.json, reports/confusion_matrix.png
"""

import json
from pathlib import Path

import joblib
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    ConfusionMatrixDisplay,
    accuracy_score,
    f1_score,
    roc_auc_score,
)

ROOT = Path(__file__).resolve().parents[1]
TEST = ROOT / "data" / "processed" / "test.csv"
MODEL = ROOT / "models" / "model.pkl"
METRICS = ROOT / "metrics.json"
REPORTS = ROOT / "reports"


def main() -> None:
    df = pd.read_csv(TEST)
    X = df.drop(columns=["Churn"])
    y = df["Churn"]

    model = joblib.load(MODEL)
    pred = model.predict(X)
    proba = model.predict_proba(X)[:, 1]

    metrics = {
        "accuracy": round(accuracy_score(y, pred), 4),
        "f1": round(f1_score(y, pred), 4),
        "roc_auc": round(roc_auc_score(y, proba), 4),
    }
    METRICS.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    REPORTS.mkdir(parents=True, exist_ok=True)
    ConfusionMatrixDisplay.from_predictions(y, pred)
    plt.savefig(REPORTS / "confusion_matrix.png", dpi=120, bbox_inches="tight")
    plt.close()
    print(json.dumps(metrics))


if __name__ == "__main__":
    main()
