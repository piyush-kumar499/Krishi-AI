import json
import os
import random
import pickle
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "models")

YIELD_BASELINES_PATH = os.path.join(DATA_DIR, "yield_baselines.json")
CROP_COEFFICIENTS_PATH = os.path.join(DATA_DIR, "crop_coefficients.json")
MODEL_PATH = os.path.join(MODELS_DIR, "yield_xgb.json")
TRAINING_DATA_PATH = os.path.join(DATA_DIR, "yield_training_data.csv")

FEATURE_COLS = ["disease_probability", "water_stress_days", "temp_stress", "humidity_stress"]


def _get_model_dir():
    os.makedirs(MODELS_DIR, exist_ok=True)
    return MODELS_DIR


def _load_yield_baselines():
    with open(YIELD_BASELINES_PATH, encoding="utf-8") as f:
        return json.load(f)


def _load_crop_coefficients():
    with open(CROP_COEFFICIENTS_PATH, encoding="utf-8") as f:
        return json.load(f)


def train_model(force_retrain=False):
    import xgboost as xgb

    if os.path.exists(MODEL_PATH) and not force_retrain:
        model = xgb.XGBRegressor()
        model.load_model(MODEL_PATH)
        print("[YieldModel] Loaded existing model from disk.")
        return model

    from .data_generator import generate_yield_training_data

    print("[YieldModel] Generating synthetic yield training data...")
    df = generate_yield_training_data(crop="wheat", samples=1500)
    print(f"[YieldModel] Dataset shape: {df.shape}")

    X = df[FEATURE_COLS].values
    y = df["yield_outcome"].values

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = xgb.XGBRegressor(
        max_depth=6,
        n_estimators=100,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        objective="reg:squarederror",
    )
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False,
    )

    train_score = model.score(X_train, y_train)
    test_score = model.score(X_test, y_test)
    print(f"[YieldModel] Train R²: {train_score:.3f}, Test R²: {test_score:.3f}")

    model_path = os.path.join(_get_model_dir(), "yield_xgb.json")
    model.save_model(model_path)
    print(f"[YieldModel] Saved model to {model_path}")

    return model


def _load_model():
    import xgboost as xgb
    if os.path.exists(MODEL_PATH):
        model = xgb.XGBRegressor()
        model.load_model(MODEL_PATH)
        return model

    model = train_model()
    return model


def predict_yield_impact(
    disease_probs: dict,
    water_stress_prob: float,
    crop: str,
    district: str,
) -> dict:
    model = _load_model()
    baselines = _load_yield_baselines()
    crop_coefficients = _load_crop_coefficients()

    crop_baselines = baselines.get(crop, baselines.get("wheat", {}))
    normal_yield = crop_baselines.get(district, crop_baselines.get("default", 20))

    crop_data = crop_coefficients.get(crop, crop_coefficients.get("wheat", {}))
    msp = crop_data.get("msp_per_quintal", 2275)

    max_disease_prob = max(disease_probs.values()) if disease_probs else 0
    avg_disease_prob = sum(disease_probs.values()) / len(disease_probs) if disease_probs else 0

    water_stress_days = int(water_stress_prob * 7)

    temp_stress = random.uniform(0.1, 0.4)
    humidity_stress = random.uniform(0.1, 0.3)

    X = np.array([[
        max_disease_prob,
        water_stress_days,
        temp_stress,
        humidity_stress,
    ]])

    predicted_yield = float(model.predict(X)[0])
    predicted_yield = max(predicted_yield, normal_yield * 0.1)

    confidence = 0.90
    yield_std = normal_yield * 0.08
    yield_low = max(predicted_yield - yield_std, normal_yield * 0.1)
    yield_high = min(predicted_yield + yield_std, normal_yield * 1.1)

    potential_loss_low = max(0, normal_yield - yield_high)
    potential_loss_high = max(0, normal_yield - yield_low)

    loss_value_rs_low = round(potential_loss_low * msp, 0)
    loss_value_rs_high = round(potential_loss_high * msp, 0)

    return {
        "predicted_yield_low": round(yield_low, 1),
        "predicted_yield_high": round(yield_high, 1),
        "predicted_yield_center": round(predicted_yield, 1),
        "normal_yield": normal_yield,
        "potential_loss_low": round(potential_loss_low, 1),
        "potential_loss_high": round(potential_loss_high, 1),
        "loss_value_rs_low": loss_value_rs_low,
        "loss_value_rs_high": loss_value_rs_high,
        "confidence": confidence,
        "msp_per_quintal": msp,
        "crop": crop,
        "district": district,
        "disease_impact": round(avg_disease_prob * 100, 1),
        "water_impact": round(water_stress_prob * 100, 1),
    }


if __name__ == "__main__":
    print("[YieldModel] Training model...")
    train_model(force_retrain=True)

    sample_disease_probs = {"brown_rust": 0.73, "yellow_rust": 0.18, "powdery_mildew": 0.08}
    result = predict_yield_impact(sample_disease_probs, 0.45, "wheat", "Lucknow")
    print(f"\n[YieldModel] Sample prediction: {json.dumps(result, indent=2)}")
