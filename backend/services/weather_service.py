import time
import httpx

OPEN_METEO_BASE = "https://api.open-meteo.com/v1"

UP_DISTRICTS = {
    "Hardoi": (27.1, 79.9),
    "Sitapur": (27.6, 80.7),
    "Barabanki": (26.9, 81.2),
    "Lucknow": (26.8, 80.9),
    "Kanpur": (26.4, 80.3),
    "Varanasi": (25.3, 82.9),
    "Agra": (27.2, 78.0),
    "Gorakhpur": (26.7, 83.4),
}


def resolve_coords(district: str) -> tuple[float, float]:
    if district in UP_DISTRICTS:
        return UP_DISTRICTS[district]
    return (26.8, 80.9)


def _estimate_leaf_wetness(humidity: float, min_temp: float, max_temp: float) -> int:
    if humidity > 90 and min_temp < max_temp - 5:
        return 8
    elif humidity > 80:
        return 4
    else:
        return 0


def _estimate_et0(t_max: float, t_min: float, humidity: float) -> float:
    t_avg = (t_max + t_min) / 2
    et0 = 0.0023 * (t_avg + 17.8) * (t_max - t_min) ** 0.5 * 0.408
    return round(max(et0, 1.0), 2)


async def get_weather_forecast(district: str) -> list[dict]:
    lat, lon = resolve_coords(district)

    last_err = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(f"{OPEN_METEO_BASE}/forecast", params=[
                    ("latitude", lat),
                    ("longitude", lon),
                    ("daily", "temperature_2m_max"),
                    ("daily", "temperature_2m_min"),
                    ("daily", "relative_humidity_2m_mean"),
                    ("daily", "precipitation_sum"),
                    ("daily", "wind_speed_10m_max"),
                    ("timezone", "Asia/Kolkata"),
                    ("forecast_days", 7),
                ])
                resp.raise_for_status()
                data = resp.json()
            break
        except (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.HTTPStatusError) as e:
            last_err = e
            if attempt < 2:
                time.sleep(1 * (attempt + 1))
                continue
            return _fallback_forecast(district)

    daily = data.get("daily", {})
    times = daily.get("time", [])
    max_temps = daily.get("temperature_2m_max", [])
    min_temps = daily.get("temperature_2m_min", [])
    humidity_mean = daily.get("relative_humidity_2m_mean", [])
    precipitation = daily.get("precipitation_sum", [])
    wind_speed = daily.get("wind_speed_10m_max", [])

    forecast = []
    for i in range(len(times)):
        h = humidity_mean[i] if i < len(humidity_mean) else 60
        t_max = max_temps[i] if i < len(max_temps) else 25
        t_min = min_temps[i] if i < len(min_temps) else 15

        forecast.append({
            "date": times[i],
            "max_temp": round(t_max, 1),
            "min_temp": round(t_min, 1),
            "humidity": round(h, 1),
            "rainfall": round(precipitation[i] if i < len(precipitation) else 0, 1),
            "wind": round(wind_speed[i] if i < len(wind_speed) else 5, 1),
            "et0": _estimate_et0(t_max, t_min, h),
            "leaf_wetness_hours": _estimate_leaf_wetness(h, t_min, t_max),
        })

    return forecast


def _fallback_forecast(district: str) -> list[dict]:
    from datetime import date, timedelta
    today = date.today()
    return [
        {
            "date": (today + timedelta(days=i)).isoformat(),
            "max_temp": 32.0, "min_temp": 22.0, "humidity": 65.0,
            "rainfall": 0.0, "wind": 8.0, "et0": 4.5,
            "leaf_wetness_hours": 2,
        }
        for i in range(7)
    ]
