import json
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

DISEASE_NAME_MAP = {
    "brown_rust": {"en": "Brown Rust", "hi": "\u092d\u0942\u0930\u093e \u0930\u0924\u0941\u0906"},
    "yellow_rust": {"en": "Yellow Rust", "hi": "\u092a\u0940\u0932\u093e \u0930\u0924\u0941\u0906"},
    "powdery_mildew": {"en": "Powdery Mildew", "hi": "\u091a\u0942\u0930\u094d\u0923\u093f\u0932 \u0906\u0938\u093f\u0924\u093e"},
    "loose_smut": {"en": "Loose Smut", "hi": "\u0932\u0939\u0938\u0941\u0928\u0940 \u0938\u094d\u092e\u091f"},
    "karnal_bunt": {"en": "Karnal Bunt", "hi": "\u0915\u0930\u0928\u093e\u0932 \u092c\u0902\u091f"},
}

DISEASE_IMPACT_MAP = {
    "brown_rust": 3000,
    "yellow_rust": 4000,
    "powdery_mildew": 2000,
    "loose_smut": 1500,
    "karnal_bunt": 2500,
}

WATER_IMPACT_RS = 2000


def fuse_risks(disease_probs: dict, water_stress_prob: float, yield_impact: dict) -> dict:
    p_no_disease = 1.0
    for prob in disease_probs.values():
        p_no_disease *= (1.0 - prob)

    p_no_water = 1.0 - water_stress_prob

    p_any_loss = 1.0 - (p_no_disease * p_no_water)

    overall_risk_score = round(p_any_loss * 100, 1)

    if overall_risk_score >= 70:
        risk_level = "HIGH"
    elif overall_risk_score >= 40:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    max_disease_prob = max(disease_probs.values()) if disease_probs else 0
    avg_disease_prob = sum(disease_probs.values()) / len(disease_probs) if disease_probs else 0
    confidence_margin = round(max(5, (1 - avg_disease_prob) * 15), 0)
    confidence_band = f"{overall_risk_score} \u00b1 {int(confidence_margin)}%"

    pmfby_trigger = any(prob > 0.70 for prob in disease_probs.values())

    individual_risks = []

    for disease_name, prob in disease_probs.items():
        if prob < 0.05:
            continue
        impact_rs = DISEASE_IMPACT_MAP.get(disease_name, 2000)
        names = DISEASE_NAME_MAP.get(disease_name, {"en": disease_name, "hi": disease_name})

        if prob > 0.60:
            urgency = "URGENT"
        elif prob > 0.30:
            urgency = "WARN"
        elif prob > 0.10:
            urgency = "WATCH"
        else:
            urgency = "OK"

        individual_risks.append({
            "name": disease_name,
            "name_en": names["en"],
            "name_hi": names["hi"],
            "probability": round(prob, 3),
            "impact_rs": impact_rs,
            "urgency": urgency,
        })

    if water_stress_prob >= 0.05:
        if water_stress_prob > 0.60:
            water_urgency = "URGENT"
        elif water_stress_prob > 0.30:
            water_urgency = "WARN"
        elif water_stress_prob > 0.10:
            water_urgency = "WATCH"
        else:
            water_urgency = "OK"

        individual_risks.append({
            "name": "water_stress",
            "name_en": "Water Stress",
            "name_hi": "\u091c\u0932 \u0924\u0928\u093e\u0935",
            "probability": round(water_stress_prob, 3),
            "impact_rs": WATER_IMPACT_RS,
            "urgency": water_urgency,
        })

    individual_risks.sort(key=lambda x: x["probability"] * x["impact_rs"], reverse=True)

    return {
        "overall_risk_score": overall_risk_score,
        "risk_level": risk_level,
        "confidence_band": confidence_band,
        "pmfby_trigger": pmfby_trigger,
        "individual_risks": individual_risks,
    }
