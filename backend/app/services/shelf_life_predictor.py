import os
import numpy as np
import joblib

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, "ml_models", "shelf_life_model.joblib")
SENSITIVITY_LOOKUP_PATH = os.path.join(BASE_DIR, "ml_models", "category_sensitivity.joblib")

# Rough real-world temperature mapping for each storage location.
# These are the numbers we feed the model in place of the dataset's raw storage_temp.
STORAGE_TEMP_MAP = {
    "Pantry": 21.0,   # room temperature
    "Fridge": 4.0,    # standard refrigerator temp
    "Freezer": -18.0, # standard freezer temp
}

_model = None
_category_sensitivity = None
_DEFAULT_SENSITIVITY = 0.5  # used if a category was never seen during training


def _load():
    global _model, _category_sensitivity
    if _model is None:
        _model = joblib.load(MODEL_PATH)
        _category_sensitivity = joblib.load(SENSITIVITY_LOOKUP_PATH)
    return _model, _category_sensitivity


def predict_shelf_life_days(category: str, storage_status: str) -> int:
    """
    Predicts shelf life in days for a given product category and storage location.
    Falls back to sensible defaults if the category or storage location is unrecognized.
    """
    model, category_sensitivity = _load()

    category = (category or "").strip().title()
    storage_temp = STORAGE_TEMP_MAP.get(storage_status, STORAGE_TEMP_MAP["Pantry"])
    sensitivity = category_sensitivity.get(category, _DEFAULT_SENSITIVITY)

    import pandas as pd
    X = pd.DataFrame([{
        "category": category,
        "storage_temp": storage_temp,
        "spoilage_sensitivity": sensitivity,
    }])

    pred_log_days = model.predict(X)[0]
    pred_days = np.expm1(pred_log_days)

    # Keep predictions sane: minimum 1 day, round to a whole number
    return max(1, round(pred_days))