import sys
import os
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from services.weather_service import get_weather_forecast
from services.market_service import get_mandi_price
from services.ndvi_service import get_ndvi
from ml.disease_model import predict_disease_risk
from ml.water_model import calculate_water_stress
from ml.yield_model import predict_yield_impact
from ml.risk_fusion import fuse_risks
from ml.priority_matrix import rank_risks
from services.gemini_service import generate_hindi_action_plan
from services.storage_service import (
    init_db, get_farmer, upsert_farmer, store_prediction, store_weather_observations,
    store_call, store_notification,
)

app = FastAPI(title="KrishiRadar Vapi Webhooks")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    init_db()


@app.post("/vapi/inbound")
async def vapi_inbound(request: Request):
    payload = await request.json()

    phone_number = payload.get("customer", {}).get("number", "")

    farmer = get_farmer(phone_number)

    if farmer:
        district = farmer.get("district", "Lucknow")
        crop = farmer.get("crop", "wheat")
        growth_stage = farmer.get("growth_stage", "tillering")
    else:
        return {
            "status": "farmer_not_found",
            "farmer_found": False,
            "message": "Kripya apna naam, zila, aur fasal batayein.",
        }

    weather_7day = await get_weather_forecast(district)

    disease_probs = predict_disease_risk(weather_7day, crop, growth_stage)
    water_result = calculate_water_stress(weather_7day, crop, growth_stage)
    water_stress_prob = water_result.get("water_stress_probability", 0)

    yield_result = predict_yield_impact(
        disease_probs=disease_probs,
        water_stress_prob=water_stress_prob,
        crop=crop,
        district=district,
    )

    fused = fuse_risks(disease_probs, water_stress_prob, yield_result)
    ranked_actions = rank_risks(fused)

    market_price = await get_mandi_price(crop, district)
    ndvi = await get_ndvi(26.8, 80.9, crop, growth_stage)

    risk_data_for_hindi = {
        "district": district,
        "crop": crop,
        "growth_stage": growth_stage,
        "overall_risk_score": fused["overall_risk_score"],
        "risk_level": fused["risk_level"],
        "confidence_band": fused["confidence_band"],
        "pmfby_trigger": fused["pmfby_trigger"],
        "individual_risks": fused["individual_risks"],
        "ranked_actions": ranked_actions,
        "market_advice": market_price,
    }
    hindi_plan = await generate_hindi_action_plan(risk_data_for_hindi)

    prediction_id = str(uuid.uuid4())[:12]

    store_prediction(
        prediction_id=prediction_id,
        phone_number=phone_number,
        district=district,
        crop=crop,
        growth_stage=growth_stage,
        source="vapi_inbound",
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
        action_plan=hindi_plan,
    )

    store_weather_observations(prediction_id, district, weather_7day)

    return {
        "status": "success",
        "farmer_found": True,
        "prediction_id": prediction_id,
        "hindi_action_plan": hindi_plan,
        "risk_level": fused["risk_level"],
        "overall_risk_score": fused["overall_risk_score"],
        "confidence_band": fused["confidence_band"],
        "risks": fused["individual_risks"],
        "ranked_actions": ranked_actions[:3],
        "market_advice": market_price,
    }


@app.post("/vapi/end-of-call")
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

    store_notification(
        phone_number=phone_number,
        prediction_id="",
        notification_type="inbound_call",
        message=f"Call received. Duration: {duration}s. Summary: {summary[:100]}",
        delivery_status="received",
        vapi_call_id=call_id,
        call_duration_sec=duration,
    )

    return {
        "status": "recorded",
        "call_id": call_id,
        "phone_number": phone_number,
        "summary": summary,
        "duration_sec": duration,
    }


@app.post("/vapi/function-call")
async def vapi_function_call(request: Request):
    payload = await request.json()

    function_name = payload.get("function", {}).get("name", "")
    arguments = payload.get("function", {}).get("arguments", {})
    phone_number = payload.get("customer", {}).get("number", "")

    if function_name == "get_risk_prediction":
        district = arguments.get("district", "Lucknow")
        crop = arguments.get("crop", "wheat")
        growth_stage = arguments.get("growth_stage", "tillering")

        weather_7day = await get_weather_forecast(district)

        disease_probs = predict_disease_risk(weather_7day, crop, growth_stage)
        water_result = calculate_water_stress(weather_7day, crop, growth_stage)
        water_stress_prob = water_result.get("water_stress_probability", 0)

        yield_result = predict_yield_impact(
            disease_probs=disease_probs,
            water_stress_prob=water_stress_prob,
            crop=crop,
            district=district,
        )

        fused = fuse_risks(disease_probs, water_stress_prob, yield_result)
        ranked_actions = rank_risks(fused)

        market_price = await get_mandi_price(crop, district)
        ndvi = await get_ndvi(26.8, 80.9, crop, growth_stage)

        prediction_id = str(uuid.uuid4())[:12]

        store_prediction(
            prediction_id=prediction_id,
            phone_number=phone_number,
            district=district,
            crop=crop,
            growth_stage=growth_stage,
            source="vapi_function_call",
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
        )

        store_weather_observations(prediction_id, district, weather_7day)

        return {
            "status": "success",
            "prediction_id": prediction_id,
            "result": {
                "overall_risk_score": fused["overall_risk_score"],
                "risk_level": fused["risk_level"],
                "individual_risks": fused["individual_risks"],
                "ranked_actions": ranked_actions[:3],
            },
        }

    return {"status": "error", "message": f"Unknown function: {function_name}"}


@app.get("/health")
async def health():
    return {"status": "ok", "service": "KrishiRadar Vapi Webhooks"}


def _summarize_transcript(transcript: str) -> str:
    if not transcript:
        return "No transcript available"
    sentences = transcript.split(".")
    meaningful = [s.strip() for s in sentences if len(s.strip()) > 10]
    return ". ".join(meaningful[:3]) if meaningful else transcript[:200]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
