from pydantic import BaseModel
from typing import Optional


class RiskScanRequest(BaseModel):
    district: str
    crop: str
    growth_stage: str
    phone_number: Optional[str] = None


class RiskItem(BaseModel):
    name: str
    name_hi: str
    probability: float
    impact_rs: float
    urgency: str
    deadline: str
    treatment_hi: str
    treatment_en: str
    cost_per_acre: float
    savings_per_acre: float
    roi: float
    priority_score: float


class RiskScanResponse(BaseModel):
    district: str
    crop: str
    growth_stage: str
    date: str
    overall_risk_score: float
    risk_level: str
    confidence_band: str
    risks: list[RiskItem]
    yield_prediction: dict
    market_advice: dict
    pmfby_triggered: bool
    ndvi: dict
    hindi_action_plan: str
    prediction_id: str
    weather_forecast: list[dict]
