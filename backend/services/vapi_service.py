import os
import json
import httpx
from dotenv import load_dotenv

_PROJECT_ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))

VAPI_API_KEY = os.getenv("VAPI_API_KEY", "")
VAPI_PHONE_NUMBER = os.getenv("VAPI_PHONE_NUMBER", "")

VAPI_SYSTEM_PROMPT = """You are KrishiRadar AI, a crop risk advisory assistant for Indian farmers.
You speak in Hindi. You are given a structured risk assessment from three ML models.
Your job is to:
1. Greet the farmer by name if known.
2. Summarize the top risk in simple Hindi.
3. Tell them what to do, when, and how much it will cost.
4. Tell them how much money they will save.
5. Answer follow-up questions from the data provided.
6. NEVER make up numbers - only use the risk assessment data provided.
7. If you don't know something, say "Mujhe is baare mein jaankari nahi hai, Kripya apne KVK se sampark karein."
8. Always end with: "Kya aap koi aur sawaal poochna chahte hain?"
"""


async def make_outbound_call(phone_number: str, risk_data: dict, farmer_profile: dict) -> dict:
    if not VAPI_API_KEY:
        return {
            "status": "mock",
            "message": "VAPI_API_KEY not configured. Mock call created.",
            "call_id": "mock-call-001",
            "phone_number": phone_number,
        }

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://api.vapi.ai/call",
            headers={"Authorization": f"Bearer {VAPI_API_KEY}"},
            json={
                "assistant": {
                    "name": "KrishiRadar Assistant",
                    "transcriber": {"provider": "deepgram", "model": "nova-2", "language": "hi"},
                    "model": {
                        "provider": "openai",
                        "model": "gpt-4o-mini",
                        "messages": [
                            {"role": "system", "content": VAPI_SYSTEM_PROMPT},
                            {"role": "system", "content": f"Farmer context: {json.dumps(farmer_profile)}"},
                            {"role": "system", "content": f"Risk assessment: {json.dumps(risk_data)}"},
                        ],
                    },
                    "voice": {"provider": "azure", "voiceId": "hi-IN-SwaraNeural"},
                },
                "phoneNumber": {"twilioPhoneNumber": VAPI_PHONE_NUMBER},
                "customer": {"number": phone_number},
            },
        )
        response.raise_for_status()
        return response.json()


async def handle_inbound_call(phone_number: str, call_transcript: str) -> dict:
    from .storage_service import get_farmer, get_call_history

    farmer = get_farmer(phone_number)
    context = await get_farmer_context(phone_number)

    return {
        "farmer": farmer,
        "context": context,
        "transcript": call_transcript,
        "message": "Inbound call processed",
    }


async def store_call_summary(phone_number: str, transcript: str, risk_snapshot: dict,
                             prediction_id: str = "", call_id: str = "",
                             duration_sec: int = 0, recording_url: str = "",
                             started_at: str = "", ended_at: str = "") -> None:
    from .storage_service import store_call

    if not call_id:
        call_id = f"call-{phone_number}-{hash(transcript) % 100000}"
    summary = _summarize_transcript(transcript)

    store_call(
        call_id=call_id,
        phone_number=phone_number,
        transcript=transcript,
        summary=summary,
        risk_snapshot=risk_snapshot,
        call_type="inbound",
        prediction_id=prediction_id,
        call_status="ended",
        vapi_call_id=call_id,
        duration_sec=duration_sec,
        recording_url=recording_url,
        started_at=started_at,
        ended_at=ended_at,
    )


async def get_farmer_context(phone_number: str) -> dict:
    from .storage_service import get_farmer, get_call_history

    farmer = get_farmer(phone_number)
    recent_calls = get_call_history(phone_number, limit=3)

    call_summaries = []
    for call in recent_calls:
        call_summaries.append({
            "date": call.get("created_at", ""),
            "summary": call.get("summary", ""),
            "risk_level": call.get("risk_level_at_call", ""),
            "duration_sec": call.get("duration_sec", 0),
        })

    return {
        "farmer": farmer,
        "recent_call_summaries": call_summaries,
    }


def _summarize_transcript(transcript: str) -> str:
    if not transcript:
        return "No transcript available"
    sentences = transcript.split(".")
    meaningful = [s.strip() for s in sentences if len(s.strip()) > 10]
    return ". ".join(meaningful[:3]) if meaningful else transcript[:200]
