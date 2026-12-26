"""
backend/scripts/train_shelf_life_model.py

Trains the shelf-life regression model on Dataset 1 (Expiry Prediction.csv)
ONLY. Dataset "Expiry Prediction V2" was investigated and found to have
unreliable Date_Received/Expiration_Date columns (many rows showed
expiration before receipt, huge inconsistent ranges for the same product),
so it is no longer used for training or catalog ingestion -- replaced by
the USDA FoodKeeper dataset instead.

Uses a log-transformed target since shelf life ranges from a few days
(Bakery) to hundreds of days (Pharmaceuticals) across categories.

Saves into backend/app/ml_models/:
    - shelf_life_model.joblib
    - category_sensitivity.joblib

Run from the backend/ directory:
    python scripts/train_shelf_life_model.py
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET_PATH = os.path.join(BASE_DIR, "datasets", "Expiry Prediction.csv")
MODEL_DIR = os.path.join(BASE_DIR, "app", "ml_models")
MODEL_PATH = os.path.join(MODEL_DIR, "shelf_life_model.joblib")
SENSITIVITY_LOOKUP_PATH = os.path.join(MODEL_DIR, "category_sensitivity.joblib")

FEATURES = ["category", "storage_temp", "spoilage_sensitivity"]
TARGET = "shelf_life_days"


def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATASET_PATH)

    needed = set(FEATURES + [TARGET])
    missing = needed - set(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing expected columns: {missing}")

    df = df[FEATURES + [TARGET]].dropna()

    df["category"] = df["category"].astype(str).str.strip().str.title()
    df["storage_temp"] = pd.to_numeric(df["storage_temp"], errors="coerce")
    df["spoilage_sensitivity"] = pd.to_numeric(df["spoilage_sensitivity"], errors="coerce")
    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
    df = df.dropna()
    df = df[df[TARGET] > 0]

    return df


def build_pipeline() -> Pipeline:
    preprocessor = ColumnTransformer(
        transformers=[
            ("category", OneHotEncoder(handle_unknown="ignore"), ["category"]),
        ],
        remainder="passthrough",
    )

    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=8,
        random_state=42,
        n_jobs=-1,
    )

    return Pipeline(steps=[("preprocess", preprocessor), ("model", model)])


def main():
    print(f"Loading dataset from: {DATASET_PATH}")
    df = load_data()
    print(f"Training on {len(df)} cleaned rows.")

    X = df[FEATURES]
    y_log = np.log1p(df[TARGET])

    X_train, X_test, y_train_log, y_test_log, _, cat_test = train_test_split(
        X, y_log, df["category"], test_size=0.2, random_state=42
    )

    pipeline = build_pipeline()
    pipeline.fit(X_train, y_train_log)

    preds_log = pipeline.predict(X_test)
    preds_days = np.expm1(preds_log)
    actual_days = np.expm1(y_test_log)

    overall_mae = mean_absolute_error(actual_days, preds_days)
    overall_r2 = r2_score(actual_days, preds_days)

    print(f"\n✅ Model trained (log-transformed target, Dataset 1 only).")
    print(f"   Overall Mean Absolute Error: {overall_mae:.2f} days")
    print(f"   Overall R² Score: {overall_r2:.3f}")

    results = pd.DataFrame({
        "category": cat_test.values,
        "actual": actual_days,
        "predicted": preds_days,
    })
    results["abs_error"] = (results["actual"] - results["predicted"]).abs()

    print("\n   Per-category average error (days):")
    per_cat = results.groupby("category")["abs_error"].mean().sort_values()
    for cat, err in per_cat.items():
        print(f"     {cat:<20} avg error: {err:.2f} days")

    category_sensitivity = (
        df.groupby("category")["spoilage_sensitivity"].mean().to_dict()
    )

    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)
    joblib.dump(category_sensitivity, SENSITIVITY_LOOKUP_PATH)

    print(f"\nSaved model to: {MODEL_PATH}")
    print(f"Saved category sensitivity lookup to: {SENSITIVITY_LOOKUP_PATH}")


if __name__ == "__main__":
    main()