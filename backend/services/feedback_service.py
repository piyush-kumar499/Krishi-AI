from .storage_service import update_outcome, get_predictions_for_followup, store_notification


async def send_followup(phone_number: str, prediction_id: str, disease_name: str) -> None:
    message_en = f"Did you notice {disease_name}? Please take action or consult your KVK."
    message_hi = f"कृपया आपको {disease_name} दिखा? कृपया सुधाव या प्रतिक्षा करें।"

    store_notification(
        phone_number=phone_number,
        prediction_id=prediction_id,
        notification_type="followup",
        message=message_en,
        message_hi=message_hi,
        delivery_status="sent",
    )


async def log_outcome(prediction_id: str, outcome: str, severity: str = "",
                      notes: str = "", feedback_source: str = "api") -> None:
    update_outcome(prediction_id, outcome, severity, notes, feedback_source)


async def get_validation_data() -> list[dict]:
    predictions = get_predictions_for_followup(days_old=7)
    validation_data = []
    for p in predictions:
        if p.get("outcome"):
            validation_data.append({
                "prediction_id": p.get("prediction_id"),
                "phone_number": p.get("phone_number"),
                "crop": p.get("crop"),
                "risk_level": p.get("risk_level"),
                "overall_risk_score": p.get("overall_risk_score"),
                "disease_brown_rust_prob": p.get("disease_brown_rust_prob"),
                "water_stress_prob": p.get("water_stress_prob"),
                "outcome": p.get("outcome"),
                "outcome_severity": p.get("outcome_severity"),
                "created_at": p.get("created_at"),
            })
    return validation_data
