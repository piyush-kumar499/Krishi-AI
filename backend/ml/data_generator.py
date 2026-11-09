import json
import os
import random
import pandas as pd
import numpy as np

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "models")


def generate_disease_training_data(
    thresholds_path=None,
    crop="wheat",
    samples_per_disease=400,
) -> pd.DataFrame:
    if thresholds_path is None:
        thresholds_path = os.path.join(DATA_DIR, "disease_thresholds.json")

    with open(thresholds_path, encoding="utf-8") as f:
        all_thresholds = json.load(f)

    crop_thresholds = all_thresholds.get(crop, {})
    if not crop_thresholds:
        raise ValueError(f"No disease thresholds found for crop: {crop}")

    rows = []
    stages = ["sowing", "tillering", "jointing", "flowering", "grain_filling"]

    for disease_name, dt in crop_thresholds.items():
        half = samples_per_disease // 2

        for _ in range(half):
            day_data = _generate_trigger_day(dt, stages)
            day_data["disease_name"] = disease_name
            day_data["label"] = 1
            rows.append(day_data)

        for _ in range(half):
            day_data = _generate_non_trigger_day(dt, stages)
            day_data["disease_name"] = disease_name
            day_data["label"] = 0
            rows.append(day_data)

    df = pd.DataFrame(rows)

    noise_idx = df.sample(frac=0.10, random_state=42).index
    df.loc[noise_idx, "label"] = 1 - df.loc[noise_idx, "label"]

    return df


def _generate_trigger_day(dt, stages):
    temp_min_range = dt["temp_min"]
    temp_max_range = dt["temp_max"]
    temp_center = (temp_min_range + temp_max_range) / 2

    max_temp = temp_center + random.uniform(-2, 4)
    min_temp = max_temp - random.uniform(5, 10)
    humidity = random.uniform(dt["humidity_min"], min(dt["humidity_min"] + 20, 100))
    rainfall = random.uniform(0, 8) if humidity > 75 else random.uniform(0, 2)
    wind = random.uniform(2, 15)
    leaf_wetness = random.uniform(dt["leaf_wetness_hours_min"], dt["leaf_wetness_hours_min"] + 6)
    et0 = round(0.408 * (0.0023 * ((max_temp + min_temp) / 2 + 17.8) * (max_temp - min_temp) ** 0.5), 2)

    return {
        "max_temp_1": round(max_temp + random.uniform(-1, 1), 1),
        "min_temp_1": round(min_temp + random.uniform(-1, 1), 1),
        "humidity_1": round(min(humidity + random.uniform(-5, 5), 100), 1),
        "rainfall_1": round(max(rainfall + random.uniform(-1, 1), 0), 1),
        "wind_1": round(max(wind + random.uniform(-2, 2), 0), 1),
        "leaf_wet_1": round(max(leaf_wetness + random.uniform(-1, 1), 0), 1),
        "et0_1": round(et0 + random.uniform(-0.3, 0.3), 2),
        "max_temp_2": round(max_temp + random.uniform(-2, 2), 1),
        "min_temp_2": round(min_temp + random.uniform(-2, 2), 1),
        "humidity_2": round(min(humidity + random.uniform(-8, 8), 100), 1),
        "rainfall_2": round(max(rainfall + random.uniform(-1.5, 1.5), 0), 1),
        "wind_2": round(max(wind + random.uniform(-3, 3), 0), 1),
        "leaf_wet_2": round(max(leaf_wetness + random.uniform(-2, 2), 0), 1),
        "et0_2": round(et0 + random.uniform(-0.4, 0.4), 2),
        "max_temp_3": round(max_temp + random.uniform(-2, 2), 1),
        "min_temp_3": round(min_temp + random.uniform(-2, 2), 1),
        "humidity_3": round(min(humidity + random.uniform(-8, 8), 100), 1),
        "rainfall_3": round(max(rainfall + random.uniform(-1.5, 1.5), 0), 1),
        "wind_3": round(max(wind + random.uniform(-3, 3), 0), 1),
        "leaf_wet_3": round(max(leaf_wetness + random.uniform(-2, 2), 0), 1),
        "et0_3": round(et0 + random.uniform(-0.4, 0.4), 2),
        "max_temp_4": round(max_temp + random.uniform(-2, 3), 1),
        "min_temp_4": round(min_temp + random.uniform(-2, 3), 1),
        "humidity_4": round(min(humidity + random.uniform(-6, 6), 100), 1),
        "rainfall_4": round(max(rainfall + random.uniform(-1, 1), 0), 1),
        "wind_4": round(max(wind + random.uniform(-2, 2), 0), 1),
        "leaf_wet_4": round(max(leaf_wetness + random.uniform(-2, 2), 0), 1),
        "et0_4": round(et0 + random.uniform(-0.3, 0.3), 2),
        "max_temp_5": round(max_temp + random.uniform(-3, 2), 1),
        "min_temp_5": round(min_temp + random.uniform(-3, 2), 1),
        "humidity_5": round(min(humidity + random.uniform(-6, 6), 100), 1),
        "rainfall_5": round(max(rainfall + random.uniform(-1, 1), 0), 1),
        "wind_5": round(max(wind + random.uniform(-2, 2), 0), 1),
        "leaf_wet_5": round(max(leaf_wetness + random.uniform(-1, 1), 0), 1),
        "et0_5": round(et0 + random.uniform(-0.3, 0.3), 2),
        "max_temp_6": round(max_temp + random.uniform(-2, 2), 1),
        "min_temp_6": round(min_temp + random.uniform(-2, 2), 1),
        "humidity_6": round(min(humidity + random.uniform(-5, 5), 100), 1),
        "rainfall_6": round(max(rainfall + random.uniform(-1, 1), 0), 1),
        "wind_6": round(max(wind + random.uniform(-2, 2), 0), 1),
        "leaf_wet_6": round(max(leaf_wetness + random.uniform(-1, 1), 0), 1),
        "et0_6": round(et0 + random.uniform(-0.3, 0.3), 2),
        "max_temp_7": round(max_temp + random.uniform(-2, 3), 1),
        "min_temp_7": round(min_temp + random.uniform(-2, 3), 1),
        "humidity_7": round(min(humidity + random.uniform(-5, 5), 100), 1),
        "rainfall_7": round(max(rainfall + random.uniform(-1, 1), 0), 1),
        "wind_7": round(max(wind + random.uniform(-2, 2), 0), 1),
        "leaf_wet_7": round(max(leaf_wetness + random.uniform(-1, 1), 0), 1),
        "et0_7": round(et0 + random.uniform(-0.3, 0.3), 2),
        "growth_stage": random.choice(stages),
    }


def _generate_non_trigger_day(dt, stages):
    cold_crops = ["yellow_rust"]
    hot_crops = ["brown_rust", "loose_smut"]

    if dt["temp_min"] > 18:
        max_temp = random.choice([
            random.uniform(0, dt["temp_min"] - 5),
            random.uniform(dt["temp_max"] + 5, 45),
        ])
    else:
        max_temp = random.uniform(dt["temp_max"] + 3, 40)

    min_temp = max_temp - random.uniform(6, 12)
    humidity = random.uniform(25, max(dt["humidity_min"] - 15, 40))
    rainfall = random.uniform(0, 1)
    wind = random.uniform(5, 25)
    leaf_wetness = random.uniform(0, max(dt["leaf_wetness_hours_min"] - 2, 1))
    et0 = round(0.408 * (0.0023 * ((max_temp + min_temp) / 2 + 17.8) * (max_temp - min_temp) ** 0.5), 2)

    stage_pool = [s for s in stages if s not in dt.get("growth_stages", stages)]
    if not stage_pool:
        stage_pool = ["sowing"]

    return {
        "max_temp_1": round(max_temp + random.uniform(-2, 2), 1),
        "min_temp_1": round(min_temp + random.uniform(-2, 2), 1),
        "humidity_1": round(humidity + random.uniform(-5, 5), 1),
        "rainfall_1": round(max(rainfall + random.uniform(-0.5, 0.5), 0), 1),
        "wind_1": round(wind + random.uniform(-3, 3), 1),
        "leaf_wet_1": round(max(leaf_wetness + random.uniform(-1, 1), 0), 1),
        "et0_1": round(et0 + random.uniform(-0.3, 0.3), 2),
        "max_temp_2": round(max_temp + random.uniform(-3, 3), 1),
        "min_temp_2": round(min_temp + random.uniform(-3, 3), 1),
        "humidity_2": round(humidity + random.uniform(-8, 8), 1),
        "rainfall_2": round(max(rainfall + random.uniform(-0.5, 0.5), 0), 1),
        "wind_2": round(wind + random.uniform(-4, 4), 1),
        "leaf_wet_2": round(max(leaf_wetness + random.uniform(-1, 1), 0), 1),
        "et0_2": round(et0 + random.uniform(-0.4, 0.4), 2),
        "max_temp_3": round(max_temp + random.uniform(-3, 3), 1),
        "min_temp_3": round(min_temp + random.uniform(-3, 3), 1),
        "humidity_3": round(humidity + random.uniform(-8, 8), 1),
        "rainfall_3": round(max(rainfall + random.uniform(-0.5, 0.5), 0), 1),
        "wind_3": round(wind + random.uniform(-4, 4), 1),
        "leaf_wet_3": round(max(leaf_wetness + random.uniform(-1, 1), 0), 1),
        "et0_3": round(et0 + random.uniform(-0.4, 0.4), 2),
        "max_temp_4": round(max_temp + random.uniform(-2, 2), 1),
        "min_temp_4": round(min_temp + random.uniform(-2, 2), 1),
        "humidity_4": round(humidity + random.uniform(-6, 6), 1),
        "rainfall_4": round(max(rainfall + random.uniform(-0.5, 0.5), 0), 1),
        "wind_4": round(wind + random.uniform(-3, 3), 1),
        "leaf_wet_4": round(max(leaf_wetness + random.uniform(-1, 1), 0), 1),
        "et0_4": round(et0 + random.uniform(-0.3, 0.3), 2),
        "max_temp_5": round(max_temp + random.uniform(-2, 2), 1),
        "min_temp_5": round(min_temp + random.uniform(-2, 2), 1),
        "humidity_5": round(humidity + random.uniform(-6, 6), 1),
        "rainfall_5": round(max(rainfall + random.uniform(-0.5, 0.5), 0), 1),
        "wind_5": round(wind + random.uniform(-3, 3), 1),
        "leaf_wet_5": round(max(leaf_wetness + random.uniform(-1, 1), 0), 1),
        "et0_5": round(et0 + random.uniform(-0.3, 0.3), 2),
        "max_temp_6": round(max_temp + random.uniform(-2, 2), 1),
        "min_temp_6": round(min_temp + random.uniform(-2, 2), 1),
        "humidity_6": round(humidity + random.uniform(-5, 5), 1),
        "rainfall_6": round(max(rainfall + random.uniform(-0.5, 0.5), 0), 1),
        "wind_6": round(wind + random.uniform(-3, 3), 1),
        "leaf_wet_6": round(max(leaf_wetness + random.uniform(-1, 1), 0), 1),
        "et0_6": round(et0 + random.uniform(-0.3, 0.3), 2),
        "max_temp_7": round(max_temp + random.uniform(-2, 2), 1),
        "min_temp_7": round(min_temp + random.uniform(-2, 2), 1),
        "humidity_7": round(humidity + random.uniform(-5, 5), 1),
        "rainfall_7": round(max(rainfall + random.uniform(-0.5, 0.5), 0), 1),
        "wind_7": round(wind + random.uniform(-3, 3), 1),
        "leaf_wet_7": round(max(leaf_wetness + random.uniform(-1, 1), 0), 1),
        "et0_7": round(et0 + random.uniform(-0.3, 0.3), 2),
        "growth_stage": random.choice(stage_pool),
    }


def generate_yield_training_data(
    crop_coefficients_path=None,
    crop="wheat",
    samples=1500,
) -> pd.DataFrame:
    if crop_coefficients_path is None:
        crop_coefficients_path = os.path.join(DATA_DIR, "crop_coefficients.json")

    with open(crop_coefficients_path, encoding="utf-8") as f:
        all_coefficients = json.load(f)

    crop_data = all_coefficients.get(crop, all_coefficients.get("wheat", {}))
    normal_yield = crop_data.get("normal_yield_qt_per_acre", 20)
    msp = crop_data.get("msp_per_quintal", 2275)

    rows = []
    for _ in range(samples):
        disease_prob = random.uniform(0, 1)
        water_stress_days = random.randint(0, 7)
        temp_stress = random.uniform(0, 1)
        humidity_stress = random.uniform(0, 1)

        disease_penalty = disease_prob * 0.35
        water_penalty = (water_stress_days / 7) * 0.30
        temp_penalty = temp_stress * 0.20
        humidity_penalty = humidity_stress * 0.15

        total_penalty = disease_penalty + water_penalty + temp_penalty + humidity_penalty
        total_penalty = min(total_penalty, 0.8)
        total_penalty += random.uniform(-0.05, 0.05)
        total_penalty = max(0, min(total_penalty, 0.9))

        yield_outcome = round(normal_yield * (1 - total_penalty), 1)
        yield_outcome = max(yield_outcome, normal_yield * 0.15)

        rows.append({
            "disease_probability": round(disease_prob, 3),
            "water_stress_days": water_stress_days,
            "temp_stress": round(temp_stress, 3),
            "humidity_stress": round(humidity_stress, 3),
            "yield_outcome": yield_outcome,
            "normal_yield": normal_yield,
            "msp_per_quintal": msp,
        })

    return pd.DataFrame(rows)


def save_training_data(disease_df, yield_df, output_dir=None):
    if output_dir is None:
        output_dir = os.path.join(DATA_DIR)

    os.makedirs(output_dir, exist_ok=True)

    disease_path = os.path.join(output_dir, "disease_training_data.csv")
    yield_path = os.path.join(output_dir, "yield_training_data.csv")

    disease_df.to_csv(disease_path, index=False)
    yield_df.to_csv(yield_path, index=False)

    print(f"[DataGen] Saved disease data: {disease_path} ({len(disease_df)} rows)")
    print(f"[DataGen] Saved yield data: {yield_path} ({len(yield_df)} rows)")

    return disease_path, yield_path


if __name__ == "__main__":
    print("[DataGen] Generating disease training data...")
    disease_df = generate_disease_training_data(crop="wheat", samples_per_disease=400)
    print(f"[DataGen] Disease data shape: {disease_df.shape}")
    print(f"[DataGen] Label distribution:\n{disease_df['label'].value_counts()}")
    print(f"[DataGen] Diseases: {disease_df['disease_name'].unique().tolist()}")

    print("\n[DataGen] Generating yield training data...")
    yield_df = generate_yield_training_data(crop="wheat", samples=1500)
    print(f"[DataGen] Yield data shape: {yield_df.shape}")
    print(f"[DataGen] Yield range: {yield_df['yield_outcome'].min()} - {yield_df['yield_outcome'].max()} qt/acre")

    save_training_data(disease_df, yield_df)
    print("[DataGen] Done.")
