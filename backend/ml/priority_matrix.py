import json
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

DISEASE_TREATMENTS = {
    "brown_rust": {
        "treatment_hi": "\u092a\u094d\u0930\u094b\u092a\u093f\u0915\u094b\u0928\u093e\u091c\u094b\u0932 \u092b\u092b\u0942\u0902\u0926\u0928\u093e\u0936\u0915 \u091b\u093f\u0921\u093c\u0915\u0947\u0902",
        "treatment_en": "Apply Propiconazole fungicide",
        "cost_per_acre": 500,
        "savings_per_acre": 3000,
    },
    "yellow_rust": {
        "treatment_hi": "\u091f\u0947\u092c\u094d\u092f\u0942\u0915\u094b\u0928\u093e\u091c\u094b\u0932 \u092b\u092b\u0942\u0902\u0926\u0928\u093e\u0936\u0915 \u091b\u093f\u0921\u093c\u0915\u0947\u0902",
        "treatment_en": "Apply Tebuconazole fungicide",
        "cost_per_acre": 600,
        "savings_per_acre": 4000,
    },
    "powdery_mildew": {
        "treatment_hi": "\u0938\u0932\u094d\u092b\u0930 \u0906\u0927\u093e\u0930\u093f\u0924 \u092b\u092b\u0942\u0902\u0926\u0928\u093e\u0936\u0915 \u091b\u093f\u0921\u093c\u0915\u0947\u0902",
        "treatment_en": "Apply Sulphur-based fungicide",
        "cost_per_acre": 400,
        "savings_per_acre": 2000,
    },
    "loose_smut": {
        "treatment_hi": "\u092c\u0940\u091c \u0909\u092a\u091a\u093e\u0930 \u0915\u0930\u0947\u0902 (\u0915\u093e\u0930\u094d\u092c\u0947\u0928\u094d\u0921\u093e\u091c\u093f\u092e)",
        "treatment_en": "Seed treatment (Carbendazim)",
        "cost_per_acre": 300,
        "savings_per_acre": 1500,
    },
    "karnal_bunt": {
        "treatment_hi": "\u092a\u094d\u0930\u094b\u092a\u093f\u0915\u094b\u0928\u093e\u091c\u094b\u0932 \u091b\u093f\u0921\u093c\u0915\u0947\u0902 (\u0917\u094d\u0930\u0947\u0928 \u092b\u093f\u0932\u093f\u0902\u0917 \u091a\u0930\u0923 \u092e\u0947\u0902)",
        "treatment_en": "Apply Propiconazole at grain filling",
        "cost_per_acre": 500,
        "savings_per_acre": 2500,
    },
}

IRRIGATION_COST_PER_ACRE = 500
IRRIGATION_SAVINGS_RS = 2000


def rank_risks(fused_risks: dict) -> list[dict]:
    individual_risks = fused_risks.get("individual_risks", [])

    ranked = []

    for risk in individual_risks:
        name = risk["name"]
        prob = risk["probability"]
        impact_rs = risk["impact_rs"]
        urgency_label = risk["urgency"]

        if urgency_label == "URGENT":
            urgency_factor = 1.0
            deadline = "today"
        elif urgency_label == "WARN":
            urgency_factor = 0.8
            deadline = "within 2 days"
        elif urgency_label == "WATCH":
            urgency_factor = 0.5
            deadline = "within 5 days"
        else:
            urgency_factor = 0.3
            deadline = "within 7 days"

        priority_score = prob * impact_rs * urgency_factor

        if name in DISEASE_TREATMENTS:
            treatment = DISEASE_TREATMENTS[name]
            cost_per_acre = treatment["cost_per_acre"]
            savings_per_acre = treatment["savings_per_acre"]
            treatment_hi = treatment["treatment_hi"]
            roi = round(savings_per_acre / max(cost_per_acre, 1), 1)
        elif name == "water_stress":
            cost_per_acre = IRRIGATION_COST_PER_ACRE
            savings_per_acre = IRRIGATION_SAVINGS_RS
            treatment_hi = "\u0938\u093f\u0902\u091a\u093e\u0908 \u0915\u0930\u0947\u0902"
            roi = round(savings_per_acre / max(cost_per_acre, 1), 1)
        else:
            cost_per_acre = 500
            savings_per_acre = impact_rs
            treatment_hi = "\u0938\u0932\u093e\u0939 \u0905\u092a\u0928\u093e\u090f\u0902"
            roi = round(savings_per_acre / max(cost_per_acre, 1), 1)

        ranked.append({
            "name": name,
            "name_en": risk.get("name_en", name),
            "name_hi": risk.get("name_hi", name),
            "probability": prob,
            "impact_rs": impact_rs,
            "urgency": urgency_label,
            "deadline": deadline,
            "priority_score": round(priority_score, 1),
            "treatment_hi": treatment_hi,
            "cost_per_acre": cost_per_acre,
            "savings_per_acre": savings_per_acre,
            "roi": roi,
        })

    ranked.sort(key=lambda x: x["priority_score"], reverse=True)

    for i, item in enumerate(ranked):
        item["rank"] = i + 1

    return ranked
