import json
import uuid
from datetime import date

from fastapi import APIRouter, Request

from ..api.schemas import RiskScanRequest, RiskScanResponse, RiskItem
from ..ml.disease_model import predict_disease_risk
from ..ml.water_model import calculate_water_stress
from ..ml.yield_model import predict_yield_impact
from ..ml.risk_fusion import fuse_risks
from ..ml.priority_matrix import rank_risks
from ..services.weather_service import get_weather_forecast
from ..services.market_service import get_mandi_price
from ..services.ndvi_service import get_ndvi
from ..services.gemini_service import generate_hindi_action_plan
from ..services.vapi_service import make_outbound_call
from ..services.storage_service import (
    init_db, upsert_farmer, store_prediction, store_weather_observations,
    get_farmer, store_call,
)

router = APIRouter()

TREATMENT_EN_MAP = {
    "brown_rust": "Apply Propiconazole fungicide",
    "yellow_rust": "Apply Tebuconazole fungicide",
    "powdery_mildew": "Apply Sulphur-based fungicide",
    "loose_smut": "Seed treatment (Carbendazim)",
    "karnal_bunt": "Apply Propiconazole at grain filling",
    "water_stress": "Irrigate as recommended",
}


@router.post("/api/predict", response_model=RiskScanResponse)
async def predict(request: RiskScanRequest):
    weather_7day = await get_weather_forecast(request.district)

    disease_probs = predict_disease_risk(weather_7day, request.crop, request.growth_stage)

    water_result = calculate_water_stress(weather_7day, request.crop, request.growth_stage)
    water_stress_prob = water_result.get("water_stress_probability", 0)

    yield_result = predict_yield_impact(
        disease_probs=disease_probs,
        water_stress_prob=water_stress_prob,
        crop=request.crop,
        district=request.district,
    )

    fused = fuse_risks(disease_probs, water_stress_prob, yield_result)

    ranked_actions = rank_risks(fused)

    market_price = await get_mandi_price(request.crop, request.district)

    ndvi = await get_ndvi(26.8, 80.9, request.crop, request.growth_stage)

    risk_data_for_hindi = {
        "district": request.district,
        "crop": request.crop,
        "growth_stage": request.growth_stage,
        "overall_risk_score": fused["overall_risk_score"],
        "risk_level": fused["risk_level"],
        "confidence_band": fused["confidence_band"],
        "pmfby_trigger": fused["pmfby_trigger"],
        "individual_risks": fused["individual_risks"],
        "ranked_actions": ranked_actions,
        "market_advice": market_price,
    }
    hindi_action_plan = await generate_hindi_action_plan(risk_data_for_hindi)

    prediction_id = str(uuid.uuid4())[:12]

    if request.phone_number:
        upsert_farmer(
            phone_number=request.phone_number,
            name=f"Farmer_{request.phone_number}",
            district=request.district,
            crop=request.crop,
            growth_stage=request.growth_stage,
        )

        store_prediction(
            prediction_id=prediction_id,
            phone_number=request.phone_number,
            district=request.district,
            crop=request.crop,
            growth_stage=request.growth_stage,
            source="api",
            disease_probs=disease_probs,
            water_result=water_result,
            yield_result=yield_result,
            overall_risk_score=fused["overall_risk_score"],
            risk_level=fused["risk_level"],
            confidence_band=fused["confidence_band"],
            pmfby_triggered=fused["pmfby_trigger"],
            individual_risks=fused["individual_risks"],
            ranked_actions=ranked_actions,
            market_price=market_price,
            ndvi=ndvi,
            action_plan=hindi_action_plan,
        )

        store_weather_observations(prediction_id, request.district, weather_7day)

        if fused["risk_level"] == "HIGH":
            farmer_profile = get_farmer(request.phone_number) or {}
            vapi_response = await make_outbound_call(
                phone_number=request.phone_number,
                risk_data={
                    "overall_risk_score": fused["overall_risk_score"],
                    "risk_level": fused["risk_level"],
                    "disease_probs": disease_probs,
                    "ranked_actions": ranked_actions[:3],
                },
                farmer_profile=farmer_profile,
            )
            vapi_call_id = vapi_response.get("call_id", "")
            store_call(
                call_id=f"outbound-{prediction_id}",
                phone_number=request.phone_number,
                transcript="",
                summary="",
                risk_snapshot={"risk_level": fused["risk_level"], "overall_risk_score": fused["overall_risk_score"]},
                call_type="outbound",
                prediction_id=prediction_id,
                call_status="initiated",
                vapi_call_id=vapi_call_id,
            )

    risks = []
    for action in ranked_actions:
        risks.append(RiskItem(
            name=action["name"],
            name_hi=action["name_hi"],
            probability=action["probability"],
            impact_rs=action["impact_rs"],
            urgency=action["urgency"],
            deadline=action["deadline"],
            treatment_hi=action.get("treatment_hi", ""),
            treatment_en=TREATMENT_EN_MAP.get(action["name"], action.get("treatment_hi", "")),
            cost_per_acre=action["cost_per_acre"],
            savings_per_acre=action["savings_per_acre"],
            roi=action["roi"],
            priority_score=action["priority_score"],
        ))

    return RiskScanResponse(
        district=request.district,
        crop=request.crop,
        growth_stage=request.growth_stage,
        date=date.today().isoformat(),
        overall_risk_score=fused["overall_risk_score"],
        risk_level=fused["risk_level"],
        confidence_band=fused["confidence_band"],
        risks=risks,
        yield_prediction=yield_result,
        market_advice=market_price,
        pmfby_triggered=fused["pmfby_trigger"],
        ndvi=ndvi,
        hindi_action_plan=hindi_action_plan,
        prediction_id=prediction_id,
        weather_forecast=weather_7day,
    )


@router.post("/api/vapi/inbound")
async def vapi_inbound(request: Request):
    payload = await request.json()
    phone_number = payload.get("customer", {}).get("number", "")

    farmer = get_farmer(phone_number)

    if farmer:
        scan_request = RiskScanRequest(
            district=farmer.get("district", "Lucknow"),
            crop=farmer.get("crop", "wheat"),
            growth_stage=farmer.get("growth_stage", "tillering"),
            phone_number=phone_number,
        )
        result = await predict(scan_request)
        return {
            "status": "success",
            "farmer_found": True,
            "hindi_action_plan": result.hindi_action_plan,
            "risk_level": result.risk_level,
            "overall_risk_score": result.overall_risk_score,
        }
    else:
        return {
            "status": "farmer_not_found",
            "farmer_found": False,
            "message": "Kripya apna naam, zila, aur fasal batayein.",
        }


@router.post("/api/vapi/end-of-call")
async def vapi_end_of_call(request: Request):
    payload = await request.json()
    call_id = payload.get("call", {}).get("id", "")
    phone_number = payload.get("call", {}).get("customer", {}).get("number", "")
    transcript = payload.get("call", {}).get("transcript", "")
    duration = payload.get("call", {}).get("duration", 0)
    recording_url = payload.get("call", {}).get("recording_url", "")
    started_at = payload.get("call", {}).get("started_at", "")
    ended_at = payload.get("call", {}).get("ended_at", "")

    summary = _summarize_transcript(transcript)

    store_call(
        call_id=call_id,
        phone_number=phone_number,
        transcript=transcript,
        summary=summary,
        risk_snapshot={},
        call_type="inbound",
        call_status="ended",
        vapi_call_id=call_id,
        duration_sec=duration,
        recording_url=recording_url,
        started_at=started_at,
        ended_at=ended_at,
    )

    return {
        "status": "recorded",
        "call_id": call_id,
        "phone_number": phone_number,
    }


@router.post("/api/feedback")
async def log_outcome(prediction_id: str, outcome: str):
    from ..services.storage_service import update_outcome
    update_outcome(prediction_id, outcome)
    return {"status": "recorded", "prediction_id": prediction_id, "outcome": outcome}


@router.get("/api/farmer/{phone_number}")
async def get_farmer_history(phone_number: str):
    from ..services.storage_service import get_call_history, get_farmer_predictions, get_notifications
    farmer = get_farmer(phone_number)
    calls = get_call_history(phone_number, limit=10)
    predictions = get_farmer_predictions(phone_number, limit=10)
    notifications = get_notifications(phone_number, limit=10)
    return {
        "farmer": farmer,
        "call_history": calls,
        "predictions": predictions,
        "notifications": notifications,
    }


@router.get("/api/health")
async def health():
    return {"status": "ok"}


def _summarize_transcript(transcript: str) -> str:
    if not transcript:
        return "No transcript available"
    sentences = transcript.split(".")
    meaningful = [s.strip() for s in sentences if len(s.strip()) > 10]
    return ". ".join(meaningful[:3]) if meaningful else transcript[:200]
