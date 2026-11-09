import json
import os
import pickle
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "models")

THRESHOLDS_PATH = os.path.join(DATA_DIR, "disease_thresholds.json")
MODEL_PATH = os.path.join(MODELS_DIR, "disease_rf.pkl")
TRAINING_DATA_PATH = os.path.join(DATA_DIR, "disease_training_data.csv")

_feature_cols = []
for d in range(1, 8):
    _feature_cols.extend([
        f"max_temp_{d}", f"min_temp_{d}", f"humidity_{d}",
        f"rainfall_{d}", f"wind_{d}", f"leaf_wet_{d}", f"et0_{d}",
    ])


def _get_model_dir():
    os.makedirs(MODELS_DIR, exist_ok=True)
    return MODELS_DIR


def train_model(force_retrain=False) -> RandomForestClassifier:
    if os.path.exists(MODEL_PATH) and not force_retrain:
        with open(MODEL_PATH, "rb") as f:
            saved = pickle.load(f)
        print("[DiseaseModel] Loaded existing model from disk.")
        return saved["model"]

    from .data_generator import generate_disease_training_data

    print("[DiseaseModel] Generating synthetic training data...")
    df = generate_disease_training_data(thresholds_path=THRESHOLDS_PATH, crop="wheat", samples_per_disease=400)
    print(f"[DiseaseModel] Dataset shape: {df.shape}")

    with open(THRESHOLDS_PATH, encoding="utf-8") as f:
        thresholds = json.load(f)

    crop_diseases = list(thresholds.get("wheat", {}).keys())
    disease_to_idx = {name: i for i, name in enumerate(crop_diseases)}

    df["disease_idx"] = df["disease_name"].map(disease_to_idx)
    df["multi_label"] = df["label"].astype(str) + "_" + df["disease_idx"].astype(str)

    X = df[_feature_cols].values
    y_multi = df["disease_idx"].values

    X_train, X_test, y_train, y_test = train_test_split(X, y_multi, test_size=0.2, random_state=42, stratify=y_multi)

    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        n_jobs=-1,
        class_weight="balanced",
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    print("[DiseaseModel] Classification Report (multi-label):")
    target_names = crop_diseases
    unique_test = np.unique(y_test)
    unique_pred = np.unique(y_pred)
    all_labels = sorted(set(unique_test) | set(unique_pred))
    present_names = [target_names[i] if i < len(target_names) else f"class_{i}" for i in all_labels]
    print(classification_report(y_test, y_pred, labels=all_labels, target_names=present_names, zero_division=0))

    single_model_path = os.path.join(_get_model_dir(), "disease_rf.pkl")
    with open(single_model_path, "wb") as f:
        pickle.dump({
            "model": model,
            "crop": "wheat",
            "thresholds": thresholds.get("wheat", {}),
            "feature_cols": _feature_cols,
        }, f)
    print(f"[DiseaseModel] Saved model to {single_model_path}")

    return model


def _load_model():
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, "rb") as f:
            saved = pickle.load(f)
        return saved["model"], saved.get("thresholds", {})

    model = train_model()
    with open(MODEL_PATH, "rb") as f:
        saved = pickle.load(f)
    return saved["model"], saved.get("thresholds", {})


def predict_disease_risk(weather_7day: list[dict], crop: str, growth_stage: str) -> dict[str, float]:
    model, thresholds = _load_model()

    X = []
    for day in weather_7day:
        X.extend([
            day.get("max_temp", day.get("temp_max", 25)),
            day.get("min_temp", day.get("temp_min", 15)),
            day.get("humidity", 60),
            day.get("rainfall", 0),
            day.get("wind", 5),
            day.get("leaf_wetness_hours", day.get("leaf_wet", 4)),
            day.get("et0", 4.5),
        ])

    while len(X) < 49:
        X.append(0)
    X = np.array([X[:49]])

    proba = model.predict_proba(X)[0]
    classes = model.classes_

    disease_probs = {}
    crop_diseases = thresholds.keys()

    for disease_name in crop_diseases:
        if disease_name in [t.get("name_en", "").lower().replace(" ", "_") for t in [thresholds.get(disease_name, {})] if isinstance(t, dict)]:
            pass

    for disease_name, disease_info in thresholds.items():
        if not isinstance(disease_info, dict) or "name_en" not in disease_info:
            continue

        threshold_temp_min = disease_info.get("temp_min", 0)
        threshold_temp_max = disease_info.get("temp_max", 100)
        threshold_humidity = disease_info.get("humidity_min", 0)
        threshold_leaf_wet = disease_info.get("leaf_wetness_hours_min", 0)
        valid_stages = disease_info.get("growth_stages", [])

        avg_temp = np.mean([d.get("max_temp", 25) for d in weather_7day])
        avg_humidity = np.mean([d.get("humidity", 60) for d in weather_7day])
        avg_leaf_wet = np.mean([d.get("leaf_wetness_hours", d.get("leaf_wet", 4)) for d in weather_7day])

        temp_in_range = threshold_temp_min <= avg_temp <= threshold_temp_max
        humidity_ok = avg_humidity >= threshold_humidity
        leaf_wet_ok = avg_leaf_wet >= threshold_leaf_wet
        stage_ok = growth_stage in valid_stages

        if temp_in_range and humidity_ok and stage_ok:
            base_prob = 0.5
            if leaf_wet_ok:
                base_prob = 0.7
            temp_proximity = 1.0 - abs(avg_temp - (threshold_temp_min + threshold_temp_max) / 2) / ((threshold_temp_max - threshold_temp_min) / 2 + 1)
            humidity_excess = min((avg_humidity - threshold_humidity) / 20, 1.0) if avg_humidity > threshold_humidity else 0
            final_prob = min(base_prob + temp_proximity * 0.2 + humidity_excess * 0.1, 0.99)
        else:
            final_prob = 0.02 + random.uniform(0, 0.05)

        final_prob = max(0.01, min(final_prob, 0.99))
        disease_probs[disease_name] = round(final_prob, 3)

    total = sum(disease_probs.values()) or 1
    disease_probs = {k: round(v / total, 3) for k, v in disease_probs.items()}

    return disease_probs


import random

if __name__ == "__main__":
    print("[DiseaseModel] Training model...")
    train_model(force_retrain=True)

    sample_weather = [
        {"date": f"2026-09-{18+i}", "max_temp": 24 + random.uniform(-3, 3), "min_temp": 16 + random.uniform(-2, 2),
         "humidity": 85 + random.uniform(-10, 10), "rainfall": random.uniform(0, 5),
         "wind": 8 + random.uniform(-3, 3), "leaf_wetness_hours": 6 + random.uniform(-2, 2),
         "et0": 4.5}
        for i in range(7)
    ]
    probs = predict_disease_risk(sample_weather, "wheat", "jointing")
    print(f"\n[DiseaseModel] Sample prediction: {probs}")
