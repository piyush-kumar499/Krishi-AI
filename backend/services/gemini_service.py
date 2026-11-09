import os
import json
from dotenv import load_dotenv

_PROJECT_ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

HINDI_ACTION_PROMPT = """You are an agricultural advisor. Below is a structured risk assessment from three ML models.
Translate this into a Hindi action plan for a farmer. Rules:
1. Use simple Hindi that a Class 8 pass farmer can understand.
2. Each action must include: what to do, when to do it (specific day), cost in rupees, and expected savings.
3. Sort by priority (most urgent first).
4. Include a one-line summary of overall risk.
5. NEVER invent numbers - use only the data provided.
6. If PMFBY insurance is triggered, mention it.
7. If market advice is available, include it.

Risk Assessment Data:
{risk_data}

Output ONLY the Hindi action plan text, no English commentary."""


async def generate_hindi_action_plan(risk_data: dict) -> str:
    if not GEMINI_API_KEY:
        return _fallback_hindi_plan(risk_data)

    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-2.0-flash")

        prompt = HINDI_ACTION_PROMPT.format(
            risk_data=json.dumps(risk_data, indent=2, ensure_ascii=False)
        )

        response = model.generate_content(prompt)
        return response.text

    except Exception:
        return _fallback_hindi_plan(risk_data)


def _fallback_hindi_plan(risk_data: dict) -> str:
    lines = []
    lines.append("\U0001f33e \u0915\u0943\u0937\u093f \u0930\u0921\u093e\u0930 \u0930\u093f\u092a\u094b\u0930\u094d\u091f")

    district = risk_data.get("district", "\u0932\u0915\u094d\u0928\u094b")
    crop = risk_data.get("crop", "\u0917\u0947\u0939\u0942\u0902")
    growth_stage = risk_data.get("growth_stage", "\u0915\u0932\u094d\u0932\u0947")
    lines.append(f"\u092b\u0938\u0932: {crop} | \u091a\u0930\u0923: {growth_stage} | \u091c\u093f\u0932\u093e: {district}")

    overall = risk_data.get("overall_risk_score", 50)
    risk_level = risk_data.get("risk_level", "MEDIUM")
    if risk_level == "HIGH":
        lines.append(f"\u091c\u094b\u0916\u093f\u092e: \U0001f534 \u0909\u091a\u094d\u091a \u091c\u094b\u0916\u093f\u092e ({overall}\u092e\u093e\u0928)")
    elif risk_level == "MEDIUM":
        lines.append(f"\u091c\u094b\u0916\u093f\u092e: \U0001f7e1 \u092e\u0927\u094d\u092f\u092e \u091c\u094b\u0916\u093f\u092e ({overall}\u092e\u093e\u0928)")
    else:
        lines.append(f"\u091c\u094b\u0916\u093f\u092e: \U0001f7e2 \u0915\u092e \u091c\u094b\u0916\u093f\u092e ({overall}\u092e\u093e\u0928)")

    pmfby = risk_data.get("pmfby_trigger", False)
    if pmfby:
        lines.append("\u26a0\ufe0f PMFBY \u092b\u0938\u0932 \u092c\u0940\u092e\u093e \u091f\u094d\u0930\u093f\u0917\u0930 \u0939\u094b \u0938\u0915\u0924\u093e \u0939\u0948\u0964 \u092a\u0939\u0932\u093e \u0915\u094d\u0932\u0947\u092e \u0926\u0930\u094d\u091c \u0915\u0930\u0947\u0902\u0964")

    individual = risk_data.get("individual_risks", [])
    if individual:
        lines.append("")
        lines.append("\U0001f534 \u091c\u0930\u0942\u0930\u0940 \u0915\u093e\u0930\u094d\u092f\u0940\u0902 \u2014 \u0906\u091c \u0915\u0930\u0947\u0902")
        for i, r in enumerate(individual[:3], 1):
            name_hi = r.get("name_hi", r.get("name", ""))
            prob = int(r.get("probability", 0) * 100)
            impact = r.get("impact_rs", 0)
            urgency = r.get("urgency", "")
            lines.append(f"{i}. {name_hi} \u2014 {prob}% \u0938\u0902\u092d\u093e\u0935\u0928\u093e | \u0939\u093e\u0928\u093f: Rs.{impact} | {urgency}")

    ranked = risk_data.get("ranked_actions", [])
    if ranked:
        lines.append("")
        lines.append("\U0001f4a1 \u0938\u0941\u091d\u093e\u0935:")
        for a in ranked[:3]:
            name_hi = a.get("name_hi", a.get("name", ""))
            treatment = a.get("treatment_hi", "")
            cost = a.get("cost_per_acre", 0)
            saves = a.get("savings_per_acre", 0)
            deadline = a.get("deadline", "")
            lines.append(f"\u2022 {name_hi}: {treatment} | \u0916\u0930\u094d\u091a: Rs.{cost} | \u092c\u091a\u0924: Rs.{saves} | {deadline}")

    market = risk_data.get("market_advice")
    if market:
        lines.append("")
        lines.append(f"\U0001f4b0 \u092e\u0902\u0921\u0940 \u0938\u0932\u093e\u0939: {market.get('advice_hi', '')}")

    return "\n".join(lines)
