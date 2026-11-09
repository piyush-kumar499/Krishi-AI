import os
import json
import time
import httpx
from dotenv import load_dotenv

PROJECT_ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

TURSO_DATABASE_URL = os.getenv("TURSO_DATABASE_URL", "")
TURSO_AUTH_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "")


def _turso_url():
    if TURSO_DATABASE_URL:
        return TURSO_DATABASE_URL.replace("libsql://", "https://")
    return ""


def _convert_arg(val):
    if val is None:
        return {"type": "null"}
    if isinstance(val, bool):
        return {"type": "integer", "value": str(int(val))}
    if isinstance(val, int):
        return {"type": "integer", "value": str(val)}
    if isinstance(val, float):
        return {"type": "float", "value": val}
    return {"type": "text", "value": str(val)}


def _exec(sql: str, args: list = None, retries: int = 3) -> dict:
    if not _turso_url():
        raise RuntimeError("No Turso URL configured")

    stmt = {"sql": sql, "args": [_convert_arg(a) for a in (args or [])]}
    last_err = None
    for attempt in range(retries):
        try:
            with httpx.Client(timeout=60) as client:
                resp = client.post(
                    f"{_turso_url()}/v2/pipeline",
                    headers={"Authorization": f"Bearer {TURSO_AUTH_TOKEN}", "Content-Type": "application/json"},
                    json={"requests": [{"type": "execute", "stmt": stmt}]},
                )
                data = resp.json()
                if "error" in data:
                    raise RuntimeError(f"Turso error: {data['error']}")
                results = data.get("results", [])
                if not results:
                    return {"rows": [], "columns": []}
                r = results[0]
                if r.get("type") == "error":
                    raise RuntimeError(f"Turso statement error: {r.get('error', r)}")
                res = r.get("response", {}).get("result", {})
                rows = res.get("rows", [])
                cols = [c.get("name", "") for c in res.get("cols", [])]
                return {"rows": rows, "columns": cols}
        except (httpx.ConnectTimeout, httpx.ReadTimeout) as e:
            last_err = e
            if attempt < retries - 1:
                time.sleep(1 * (attempt + 1))
                continue
            raise RuntimeError(f"Turso connection failed after {retries} attempts: {e}")
    raise RuntimeError(f"Turso connection failed: {last_err}")


def _rows_to_dicts(result: dict) -> list[dict]:
    cols = result["columns"]
    out = []
    for row in result["rows"]:
        d = {}
        for i, col in enumerate(cols):
            cell = row[i] if i < len(row) else {}
            val = cell.get("value")
            if cell.get("type") == "integer" and val is not None:
                try:
                    val = int(val)
                except (ValueError, TypeError):
                    val = 0
            elif cell.get("type") == "float" and val is not None:
                try:
                    val = float(val)
                except (ValueError, TypeError):
                    val = 0.0
            d[col] = val
        out.append(d)
    return out


DDL_STATEMENTS = [
    """CREATE TABLE IF NOT EXISTS farmers (
        phone_number TEXT PRIMARY KEY,
        name TEXT,
        district TEXT,
        crop TEXT,
        growth_stage TEXT,
        farm_size_acres REAL DEFAULT 0,
        latitude REAL DEFAULT 0,
        longitude REAL DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS predictions (
        prediction_id TEXT PRIMARY KEY,
        phone_number TEXT,
        prediction_date TEXT,
        district TEXT,
        crop TEXT,
        growth_stage TEXT,
        source TEXT DEFAULT 'api',
        disease_brown_rust_prob REAL DEFAULT 0,
        disease_yellow_rust_prob REAL DEFAULT 0,
        disease_powdery_mildew_prob REAL DEFAULT 0,
        disease_loose_smut_prob REAL DEFAULT 0,
        disease_karnal_bunt_prob REAL DEFAULT 0,
        water_stress_prob REAL DEFAULT 0,
        water_deficit_mm REAL DEFAULT 0,
        irrigation_needed_mm REAL DEFAULT 0,
        irrigation_day TEXT DEFAULT '',
        crop_water_need_7day_mm REAL DEFAULT 0,
        forecast_rainfall_7day_mm REAL DEFAULT 0,
        kc_value REAL DEFAULT 0,
        daily_etc_json TEXT DEFAULT '[]',
        daily_rainfall_json TEXT DEFAULT '[]',
        yield_predicted_qt REAL DEFAULT 0,
        yield_low_qt REAL DEFAULT 0,
        yield_high_qt REAL DEFAULT 0,
        yield_normal_qt REAL DEFAULT 0,
        potential_loss_low_qt REAL DEFAULT 0,
        potential_loss_high_qt REAL DEFAULT 0,
        loss_value_rs_low REAL DEFAULT 0,
        loss_value_rs_high REAL DEFAULT 0,
        yield_confidence REAL DEFAULT 0,
        msp_per_quintal REAL DEFAULT 0,
        disease_impact_pct REAL DEFAULT 0,
        water_impact_pct REAL DEFAULT 0,
        overall_risk_score REAL DEFAULT 0,
        risk_level TEXT DEFAULT '',
        confidence_band TEXT DEFAULT '',
        pmfby_triggered INTEGER DEFAULT 0,
        individual_risks_json TEXT DEFAULT '[]',
        ranked_actions_json TEXT DEFAULT '[]',
        market_price_per_qt REAL DEFAULT 0,
        market_trend TEXT DEFAULT '',
        market_trend_pct REAL DEFAULT 0,
        market_advice TEXT DEFAULT '',
        market_advice_hi TEXT DEFAULT '',
        market_source TEXT DEFAULT '',
        ndvi_value REAL DEFAULT 0,
        ndvi_health_status TEXT DEFAULT '',
        ndvi_health_status_hi TEXT DEFAULT '',
        ndvi_source TEXT DEFAULT '',
        action_plan TEXT DEFAULT '',
        ai_model_used TEXT DEFAULT '',
        ai_prompt_tokens INTEGER DEFAULT 0,
        outcome TEXT,
        outcome_severity TEXT DEFAULT '',
        outcome_notes TEXT DEFAULT '',
        feedback_source TEXT DEFAULT '',
        outcome_timestamp TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS call_history (
        call_id TEXT PRIMARY KEY,
        phone_number TEXT,
        prediction_id TEXT DEFAULT '',
        call_type TEXT DEFAULT 'inbound',
        call_status TEXT DEFAULT '',
        vapi_call_id TEXT DEFAULT '',
        duration_sec INTEGER DEFAULT 0,
        recording_url TEXT DEFAULT '',
        started_at TEXT DEFAULT '',
        ended_at TEXT DEFAULT '',
        transcript TEXT DEFAULT '',
        summary TEXT DEFAULT '',
        risk_level_at_call TEXT DEFAULT '',
        risk_score_at_call REAL DEFAULT 0,
        risk_snapshot_json TEXT DEFAULT '{}',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS weather_observations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prediction_id TEXT DEFAULT '',
        district TEXT DEFAULT '',
        forecast_date TEXT DEFAULT '',
        max_temp REAL DEFAULT 0,
        min_temp REAL DEFAULT 0,
        humidity REAL DEFAULT 0,
        rainfall_mm REAL DEFAULT 0,
        wind_speed_kmh REAL DEFAULT 0,
        et0_mm REAL DEFAULT 0,
        leaf_wetness_hours REAL DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        phone_number TEXT DEFAULT '',
        prediction_id TEXT DEFAULT '',
        notification_type TEXT DEFAULT 'followup',
        message TEXT DEFAULT '',
        message_hi TEXT DEFAULT '',
        delivery_status TEXT DEFAULT 'pending',
        vapi_call_id TEXT DEFAULT '',
        call_duration_sec INTEGER DEFAULT 0,
        sent_at TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS model_versions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        model_name TEXT DEFAULT '',
        version TEXT DEFAULT '',
        accuracy REAL DEFAULT 0,
        train_r2 REAL DEFAULT 0,
        test_r2 REAL DEFAULT 0,
        training_samples INTEGER DEFAULT 0,
        trained_at TEXT DEFAULT '',
        notes TEXT DEFAULT ''
    )""",
]


def init_db():
    for sql in DDL_STATEMENTS:
        _exec(sql)
    print("[DB] All 6 tables initialized.")


def upsert_farmer(phone_number: str, name: str, district: str, crop: str, growth_stage: str,
                   farm_size_acres: float = 0, latitude: float = 0, longitude: float = 0) -> None:
    _exec(
        """INSERT OR REPLACE INTO farmers
        (phone_number, name, district, crop, growth_stage, farm_size_acres, latitude, longitude, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
        [phone_number, name, district, crop, growth_stage, farm_size_acres, latitude, longitude],
    )


def get_farmer(phone_number: str) -> dict | None:
    result = _exec("SELECT * FROM farmers WHERE phone_number = ?", [phone_number])
    dicts = _rows_to_dicts(result)
    return dicts[0] if dicts else None


def store_prediction(prediction_id: str, phone_number: str, district: str, crop: str, growth_stage: str,
                     source: str = "api",
                     disease_probs: dict = None, water_result: dict = None, yield_result: dict = None,
                     overall_risk_score: float = 0, risk_level: str = "", confidence_band: str = "",
                     pmfby_triggered: bool = False, individual_risks: list = None, ranked_actions: list = None,
                     market_price: dict = None, ndvi: dict = None,
                     action_plan: str = "", ai_model_used: str = "", ai_prompt_tokens: int = 0) -> None:
    dp = disease_probs or {}
    wr = water_result or {}
    yr = yield_result or {}
    mp = market_price or {}
    nv = ndvi or {}

    _exec(
        """INSERT OR REPLACE INTO predictions
        (prediction_id, phone_number, prediction_date, district, crop, growth_stage, source,
         disease_brown_rust_prob, disease_yellow_rust_prob, disease_powdery_mildew_prob,
         disease_loose_smut_prob, disease_karnal_bunt_prob,
         water_stress_prob, water_deficit_mm, irrigation_needed_mm, irrigation_day,
         crop_water_need_7day_mm, forecast_rainfall_7day_mm, kc_value,
         daily_etc_json, daily_rainfall_json,
         yield_predicted_qt, yield_low_qt, yield_high_qt, yield_normal_qt,
         potential_loss_low_qt, potential_loss_high_qt,
         loss_value_rs_low, loss_value_rs_high, yield_confidence, msp_per_quintal,
         disease_impact_pct, water_impact_pct,
         overall_risk_score, risk_level, confidence_band, pmfby_triggered,
         individual_risks_json, ranked_actions_json,
         market_price_per_qt, market_trend, market_trend_pct, market_advice, market_advice_hi, market_source,
         ndvi_value, ndvi_health_status, ndvi_health_status_hi, ndvi_source,
         action_plan, ai_model_used, ai_prompt_tokens)
        VALUES (?, ?, date('now'), ?, ?, ?, ?,
         ?, ?, ?, ?, ?,
         ?, ?, ?, ?, ?, ?, ?,
         ?, ?,
         ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
         ?, ?, ?, ?, ?, ?,
         ?, ?, ?, ?, ?, ?,
         ?, ?, ?, ?,
         ?, ?, ?)""",
        [
            prediction_id, phone_number, district, crop, growth_stage, source,
            dp.get("brown_rust", 0), dp.get("yellow_rust", 0), dp.get("powdery_mildew", 0),
            dp.get("loose_smut", 0), dp.get("karnal_bunt", 0),
            wr.get("water_stress_probability", 0), wr.get("water_deficit_mm", 0),
            wr.get("irrigation_needed_mm", 0), wr.get("irrigation_day", ""),
            wr.get("crop_water_need_7day_mm", 0), wr.get("forecast_rainfall_7day_mm", 0),
            wr.get("kc_value", 0),
            json.dumps(wr.get("daily_etc", [])), json.dumps(wr.get("daily_rainfall", [])),
            yr.get("predicted_yield_center", 0), yr.get("predicted_yield_low", 0),
            yr.get("predicted_yield_high", 0), yr.get("normal_yield", 0),
            yr.get("potential_loss_low", 0), yr.get("potential_loss_high", 0),
            yr.get("loss_value_rs_low", 0), yr.get("loss_value_rs_high", 0),
            yr.get("confidence", 0), yr.get("msp_per_quintal", 0),
            yr.get("disease_impact", 0), yr.get("water_impact", 0),
            overall_risk_score, risk_level, confidence_band, int(pmfby_triggered),
            json.dumps(individual_risks or []), json.dumps(ranked_actions or []),
            mp.get("price_per_quintal", 0), mp.get("trend", ""), mp.get("trend_pct", 0),
            mp.get("advice", ""), mp.get("advice_hi", ""), mp.get("source", ""),
            nv.get("ndvi_value", 0), nv.get("health_status", ""),
            nv.get("health_status_hi", ""), nv.get("source", ""),
            action_plan, ai_model_used, ai_prompt_tokens,
        ],
    )


def store_weather_observations(prediction_id: str, district: str, weather_7day: list) -> None:
    for day in weather_7day:
        _exec(
            """INSERT INTO weather_observations
            (prediction_id, district, forecast_date, max_temp, min_temp, humidity,
             rainfall_mm, wind_speed_kmh, et0_mm, leaf_wetness_hours)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [prediction_id, district, day.get("date", ""),
             day.get("max_temp", 0), day.get("min_temp", 0), day.get("humidity", 0),
             day.get("rainfall", 0), day.get("wind_speed", 0),
             day.get("et0", 0), day.get("leaf_wetness_hours", 0)],
        )


def store_call(call_id: str, phone_number: str, transcript: str, summary: str,
               risk_snapshot: dict, call_type: str,
               prediction_id: str = "", call_status: str = "", vapi_call_id: str = "",
               duration_sec: int = 0, recording_url: str = "",
               started_at: str = "", ended_at: str = "") -> None:
    risk_level = risk_snapshot.get("risk_level", "") if risk_snapshot else ""
    risk_score = risk_snapshot.get("overall_risk_score", 0) if risk_snapshot else 0
    _exec(
        """INSERT OR REPLACE INTO call_history
        (call_id, phone_number, prediction_id, call_type, call_status, vapi_call_id,
         duration_sec, recording_url, started_at, ended_at,
         transcript, summary, risk_level_at_call, risk_score_at_call, risk_snapshot_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [call_id, phone_number, prediction_id, call_type, call_status, vapi_call_id,
         duration_sec, recording_url, started_at, ended_at,
         transcript, summary, risk_level, risk_score, json.dumps(risk_snapshot)],
    )


def get_call_history(phone_number: str, limit: int = 3) -> list[dict]:
    result = _exec(
        "SELECT * FROM call_history WHERE phone_number = ? ORDER BY created_at DESC LIMIT ?",
        [phone_number, limit],
    )
    return _rows_to_dicts(result)


def update_outcome(prediction_id: str, outcome: str, severity: str = "",
                   notes: str = "", feedback_source: str = "") -> None:
    _exec(
        """UPDATE predictions SET outcome = ?, outcome_severity = ?, outcome_notes = ?,
        feedback_source = ?, outcome_timestamp = CURRENT_TIMESTAMP
        WHERE prediction_id = ?""",
        [outcome, severity, notes, feedback_source, prediction_id],
    )


def get_predictions_for_followup(days_old: int = 7) -> list[dict]:
    result = _exec(
        """SELECT * FROM predictions
        WHERE outcome IS NULL
        AND created_at <= datetime('now', ? || ' days')
        ORDER BY created_at ASC""",
        [f"-{days_old}"],
    )
    return _rows_to_dicts(result)


def store_notification(phone_number: str, prediction_id: str, notification_type: str,
                       message: str, message_hi: str = "", delivery_status: str = "pending",
                       vapi_call_id: str = "", call_duration_sec: int = 0) -> None:
    _exec(
        """INSERT INTO notifications
        (phone_number, prediction_id, notification_type, message, message_hi,
         delivery_status, vapi_call_id, call_duration_sec, sent_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
        [phone_number, prediction_id, notification_type, message, message_hi,
         delivery_status, vapi_call_id, call_duration_sec],
    )


def store_model_version(model_name: str, version: str, accuracy: float = 0,
                        train_r2: float = 0, test_r2: float = 0,
                        training_samples: int = 0, notes: str = "") -> None:
    _exec(
        """INSERT INTO model_versions
        (model_name, version, accuracy, train_r2, test_r2, training_samples, trained_at, notes)
        VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)""",
        [model_name, version, accuracy, train_r2, test_r2, training_samples, notes],
    )


def get_farmer_predictions(phone_number: str, limit: int = 10) -> list[dict]:
    result = _exec(
        "SELECT * FROM predictions WHERE phone_number = ? ORDER BY created_at DESC LIMIT ?",
        [phone_number, limit],
    )
    return _rows_to_dicts(result)


def get_weather_history(prediction_id: str) -> list[dict]:
    result = _exec(
        "SELECT * FROM weather_observations WHERE prediction_id = ? ORDER BY forecast_date ASC",
        [prediction_id],
    )
    return _rows_to_dicts(result)


def get_notifications(phone_number: str, limit: int = 10) -> list[dict]:
    result = _exec(
        "SELECT * FROM notifications WHERE phone_number = ? ORDER BY created_at DESC LIMIT ?",
        [phone_number, limit],
    )
    return _rows_to_dicts(result)
