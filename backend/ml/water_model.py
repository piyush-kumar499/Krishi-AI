import json
import os
import math
import random

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

CROP_COEFFICIENTS_PATH = os.path.join(DATA_DIR, "crop_coefficients.json")


def _load_crop_coefficients():
    with open(CROP_COEFFICIENTS_PATH, encoding="utf-8") as f:
        return json.load(f)


def calculate_water_stress(weather_7day: list[dict], crop: str, growth_stage: str) -> dict:
    coefficients = _load_crop_coefficients()

    crop_data = coefficients.get(crop, coefficients.get("wheat", {}))
    stage_data = crop_data.get(growth_stage, {"kc": 1.0, "days": 30})
    kc = stage_data["kc"]

    total_rainfall = sum(d.get("rainfall", 0) for d in weather_7day)

    etc_list = []
    for day in weather_7day:
        et0 = day.get("et0")
        if et0 is None:
            max_temp = day.get("max_temp", day.get("temp_max", 25))
            min_temp = day.get("min_temp", day.get("temp_min", 15))
            et0 = _estimate_et0_hargreaves(max_temp, min_temp)

        etc_day = kc * et0
        etc_list.append(etc_day)

    total_etc = sum(etc_list)
    water_deficit = total_etc - total_rainfall

    if water_deficit <= 0:
        stress_probability = 0.0
    elif total_rainfall < 0.5 * total_etc:
        deficit_ratio = water_deficit / total_etc if total_etc > 0 else 0
        stress_probability = min(deficit_ratio * 0.9, 0.95)
    else:
        deficit_ratio = water_deficit / total_etc if total_etc > 0 else 0
        stress_probability = min(deficit_ratio * 0.5, 0.6)

    irrigation_needed = max(0, water_deficit)

    if irrigation_needed > 0:
        driest_day_idx = 0
        max_et0_day = 0
        for i, day in enumerate(weather_7day):
            et0 = day.get("et0", _estimate_et0_hargreaves(
                day.get("max_temp", day.get("temp_max", 25)),
                day.get("min_temp", day.get("temp_min", 15)),
            ))
            if et0 > max_et0_day:
                max_et0_day = et0
                driest_day_idx = i

        day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        irrigation_day = day_names[driest_day_idx % 7]
    else:
        irrigation_day = None

    return {
        "water_stress_probability": round(stress_probability, 3),
        "water_deficit_mm": round(water_deficit, 2),
        "irrigation_needed_mm": round(irrigation_needed, 0),
        "irrigation_day": irrigation_day,
        "crop_water_need_7day_mm": round(total_etc, 2),
        "forecast_rainfall_7day_mm": round(total_rainfall, 2),
        "kc_value": kc,
        "daily_etc": [round(e, 2) for e in etc_list],
        "daily_rainfall": [d.get("rainfall", 0) for d in weather_7day],
    }


def _estimate_et0_hargreaves(temp_max, temp_min):
    temp_mean = (temp_max + temp_min) / 2
    ra = 0.408 * (0.0023 * (temp_mean + 17.8) * max(temp_max - temp_min, 0.1) ** 0.5)
    return max(ra, 0.1)


if __name__ == "__main__":
    sample_weather = [
        {"date": f"2026-09-{18+i}", "max_temp": 28 + random.uniform(-3, 3),
         "min_temp": 18 + random.uniform(-2, 2), "humidity": 55 + random.uniform(-10, 10),
         "rainfall": random.uniform(0, 3), "wind": 10, "leaf_wetness_hours": 3,
         "et0": 4.5 + random.uniform(-1, 1)}
        for i in range(7)
    ]

    result = calculate_water_stress(sample_weather, "wheat", "jointing")
    print(f"[WaterModel] Result: {json.dumps(result, indent=2)}")
