"""Entraîne le modèle Telco et trace l'expérience dans MLflow.

Prérequis :
- avoir lancé src/prepare.py (data/processed/train.csv et test.csv)
- un serveur MLflow joignable : MLFLOW_TRACKING_URI,
  par défaut http://127.0.0.1:5000

À chaque exécution :
- crée un run dans l'expérience churn-classification
- logge les hyperparamètres, le commit Git et le hash DVC du dataset
- logge les métriques, la matrice de confusion et la courbe ROC
- enregistre le modèle dans le registre sous churn-model
- pose l'alias @staging sur la nouvelle version
"""

import os
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import mlflow  # noqa: E402
import mlflow.sklearn  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from mlflow.tracking import MlflowClient  # noqa: E402
from sklearn.compose import ColumnTransformer  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    ConfusionMatrixDisplay,
    RocCurveDisplay,
    accuracy_score,
    f1_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline  # noqa: E402
from sklearn.preprocessing import OneHotEncoder  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "data" / "processed" / "train.csv"
TEST = ROOT / "data" / "processed" / "test.csv"
DVC_FILE = ROOT / "data" / "Telco-Customer-Churn.csv.dvc" #/ "raw" / "telco_churn.csv.dvc"
REPORTS = ROOT / "reports"

EXPERIMENT = "churn-classification"
REGISTERED_MODEL = "churn-model"
ALIAS = "staging"


def load_params() -> dict:
    with open(ROOT / "params.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)["train"]


def git_commit() -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
    ).strip()


def dvc_data_hash() -> str:
    with open(DVC_FILE, encoding="utf-8") as f:
        meta = yaml.safe_load(f)
        print("DVC", meta)
    return meta["outs"][0]["md5"]


def build_model(params: dict, X: pd.DataFrame) -> Pipeline:
    numeric = X.select_dtypes(include="number").columns.tolist()
    categorical = X.select_dtypes(exclude="number").columns.tolist()
    return Pipeline(
        [
            (
                "preprocess",
                ColumnTransformer(
                    [
                        ("num", "passthrough", numeric),
                        ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
                    ]
                ),
            ),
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


def main() -> None:
    params = load_params()
    train = pd.read_csv(TRAIN)
    test = pd.read_csv(TEST)
    X_train, y_train = train.drop(columns=["Churn"]), train["Churn"]
    X_test, y_test = test.drop(columns=["Churn"]), test["Churn"]

    model = build_model(params, X_train)
    model.fit(X_train, y_train)

    pred = model.predict(X_test)
    proba = model.predict_proba(X_test)[:, 1]
    metrics = {
        "accuracy": round(accuracy_score(y_test, pred), 4),
        "f1": round(f1_score(y_test, pred), 4),
        "roc_auc": round(roc_auc_score(y_test, proba), 4),
    }

    REPORTS.mkdir(parents=True, exist_ok=True)
    ConfusionMatrixDisplay.from_predictions(y_test, pred)
    plt.savefig(REPORTS / "confusion_matrix.png", dpi=120, bbox_inches="tight")
    plt.close()
    RocCurveDisplay.from_predictions(y_test, proba)
    plt.savefig(REPORTS / "roc_curve.png", dpi=120, bbox_inches="tight")
    plt.close()

    mlflow.set_tracking_uri(
        os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
    )
    mlflow.set_experiment(EXPERIMENT)

    run_name = f"rf-n{params['n_estimators']}-d{params['max_depth']}"
    with mlflow.start_run(run_name=run_name):
        mlflow.log_params(
            {
                "n_estimators": params["n_estimators"],
                "max_depth": params["max_depth"],
                "random_state": params["random_state"],
                "git_commit": git_commit(),
                "dvc_data_hash": dvc_data_hash(),
            }
        )
        mlflow.set_tags({"dataset": "telco-churn", "env": "dev"})
        mlflow.log_metrics(metrics)
        mlflow.log_artifact(str(REPORTS / "confusion_matrix.png"), "plots")
        mlflow.log_artifact(str(REPORTS / "roc_curve.png"), "plots")
        info = mlflow.sklearn.log_model(
            model,
            name="model",
            input_example=X_test.iloc[:5],
            registered_model_name=REGISTERED_MODEL,
            # MLflow 3 sérialise les modèles sklearn avec skops : le type Tree
            # d'un RandomForest doit être déclaré comme de confiance.
            skops_trusted_types=["sklearn.tree._tree.Tree"],
        )

    client = MlflowClient()
    client.set_registered_model_alias(
        REGISTERED_MODEL, ALIAS, str(info.registered_model_version)
    )
    print(f"run : {run_name}")
    print(f"métriques : {metrics}")
    print(f"modèle : {REGISTERED_MODEL} v{info.registered_model_version} @{ALIAS}")


if __name__ == "__main__":
    main()
