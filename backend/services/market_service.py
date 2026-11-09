import json
import os
import httpx

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


def _load_fallback_prices():
    with open(os.path.join(DATA_DIR, "mandi_prices.json"), encoding="utf-8") as f:
        return json.load(f)


async def get_mandi_price(crop: str, district: str = None) -> dict:
    fallback = _load_fallback_prices()
    crop_fallback = fallback.get(crop, {"price_per_quintal": 2000, "trend": "stable", "trend_pct": 0})

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                "https://api.data.gov.in/resource/35865e30-d07b-43e0-b23e-d3e5e6e8d3e9",
                params={
                    "api-key": "579b464db66ec23bdd000001cdd3946e44ce4aad7209ff7b23ac571b",
                    "format": "json",
                    "limit": 5,
                    "filters[commodity]": crop.title(),
                    "filters[district]": district.title() if district else "Lucknow",
                },
            )
            if resp.status_code == 200:
                data = resp.json()
                records = data.get("records", [])
                if records:
                    r = records[0]
                    price = float(r.get("modal_price", crop_fallback["price_per_quintal"]))
                    base_price = crop_fallback["price_per_quintal"]
                    trend_pct = round(((price - base_price) / base_price) * 100, 1) if base_price else 0

                    if trend_pct > 1:
                        trend = "up"
                    elif trend_pct < -1:
                        trend = "down"
                    else:
                        trend = "stable"

                    if trend == "up":
                        advice = "HOLD"
                        advice_hi = "7 \u0926\u093f\u0928 \u092a\u094d\u0930\u0924\u0940\u0915\u094d\u0937\u093e \u0915\u0930\u0947\u0902 - \u092d\u093e\u0935 \u092c\u0922\u093c \u0930\u0939\u093e \u0939\u0948"
                    elif trend == "down":
                        advice = "SELL"
                        advice_hi = "\u0905\u092c \u092c\u0947\u091a \u092e\u0947\u0902 \u092c\u0947\u091a \u0932\u0947\u0902 - \u092d\u093e\u0935 \u0917\u093f\u0930 \u0930\u0939\u093e \u0939\u0948"
                    else:
                        advice = "HOLD"
                        advice_hi = "\u092d\u093e\u0935 \u0938\u094d\u0925\u093f\u0930 \u0939\u0948 - \u0905\u092a\u0928\u093e \u0938\u092e\u092f \u0939\u0948"

                    return {
                        "price_per_quintal": price,
                        "trend": trend,
                        "trend_pct": trend_pct,
                        "advice": advice,
                        "advice_hi": advice_hi,
                        "source": "eNAM",
                    }
    except Exception:
        pass

    trend = crop_fallback.get("trend", "stable")
    trend_pct = crop_fallback.get("trend_pct", 0)

    if trend == "up":
        advice = "HOLD"
        advice_hi = "7 \u0926\u093f\u0928 \u092a\u094d\u0930\u0924\u0940\u0915\u094d\u0937\u093e \u0915\u0930\u0947\u0902 - \u092d\u093e\u0935 \u092c\u0922\u093c \u0930\u0939\u093e \u0939\u0948"
    elif trend == "down":
        advice = "SELL"
        advice_hi = "\u0905\u092c \u092c\u0947\u091a \u092e\u0947\u0902 \u092c\u0947\u091a \u0932\u0947\u0902 - \u092d\u093e\u0935 \u0917\u093f\u0930 \u0930\u0939\u093e \u0939\u0948"
    else:
        advice = "HOLD"
        advice_hi = "\u092d\u093e\u0935 \u0938\u094d\u0925\u093f\u0930 \u0939\u0948 - \u0905\u092a\u0928\u093e \u0938\u092e\u092f \u0939\u0948"

    return {
        "price_per_quintal": crop_fallback["price_per_quintal"],
        "trend": trend,
        "trend_pct": trend_pct,
        "advice": advice,
        "advice_hi": advice_hi,
        "source": "fallback",
    }
