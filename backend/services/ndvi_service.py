import os
import random

EARTH_ENGINE_AVAILABLE = False
try:
    import ee
    EARTH_ENGINE_AVAILABLE = True
except ImportError:
    pass


def _interpret_ndvi(ndvi: float) -> tuple[str, str]:
    if ndvi > 0.7:
        return "healthy", "\u0938\u094d\u0935\u0938\u094d\u0925"
    elif ndvi > 0.5:
        return "moderate", "\u0938\u093e\u0927\u093e\u0930\u0923"
    else:
        return "stressed", "\u0924\u0928\u093e\u0935"


async def get_ndvi(latitude: float, longitude: float, crop: str, growth_stage: str) -> dict:
    if EARTH_ENGINE_AVAILABLE and os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
        try:
            return await _get_ndvi_earth_engine(latitude, longitude)
        except Exception:
            pass

    return _get_ndvi_simulated(crop, growth_stage)


async def _get_ndvi_earth_engine(latitude: float, longitude: float) -> dict:
    if not hasattr(_get_ndvi_earth_engine, "_initialized"):
        ee.Initialize()
        _get_ndvi_earth_engine._initialized = True

    point = ee.Geometry.Point([longitude, latitude])
    buffer = point.buffer(500)

    now = ee.Date.now()
    start = now.advance(-30, "day")

    collection = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(buffer)
        .filterDate(start, now)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .select(["B4", "B8"])
    )

    def compute_ndvi(image):
        ndvi = image.normalizedDifference(["B8", "B4"]).rename("NDVI")
        return image.addBands(ndvi)

    ndvi_collection = collection.map(compute_ndvi)
    mean_ndvi = ndvi_collection.select("NDVI").mean().reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=buffer,
        scale=10,
    )

    ndvi_value = float(mean_ndvi.get("NDVI").getInfo() or 0.65)
    health, health_hi = _interpret_ndvi(ndvi_value)

    return {
        "ndvi_value": round(ndvi_value, 3),
        "health_status": health,
        "health_status_hi": health_hi,
        "source": "sentinel2",
    }


def _get_ndvi_simulated(crop: str, growth_stage: str) -> dict:
    stage_ndvi_ranges = {
        "wheat": {
            "sowing": (0.2, 0.35),
            "tillering": (0.4, 0.6),
            "jointing": (0.55, 0.75),
            "flowering": (0.65, 0.85),
            "grain_filling": (0.5, 0.7),
        },
        "rice": {
            "sowing": (0.25, 0.4),
            "tillering": (0.5, 0.7),
            "jointing": (0.6, 0.8),
            "flowering": (0.7, 0.9),
            "grain_filling": (0.55, 0.75),
        },
    }

    crop_ranges = stage_ndvi_ranges.get(crop, stage_ndvi_ranges.get("wheat", {}))
    ndvi_min, ndvi_max = crop_ranges.get(growth_stage, (0.4, 0.8))
    ndvi_value = round(random.uniform(ndvi_min, ndvi_max), 3)

    health, health_hi = _interpret_ndvi(ndvi_value)

    return {
        "ndvi_value": ndvi_value,
        "health_status": health,
        "health_status_hi": health_hi,
        "source": "simulated",
    }
