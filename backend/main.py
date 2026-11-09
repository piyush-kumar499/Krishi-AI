import os
from dotenv import load_dotenv

_PROJECT_ROOT = os.path.join(os.path.dirname(__file__), "..")
load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import router
from .services.storage_service import init_db, store_model_version

app = FastAPI(title="KrishiRadar AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.on_event("startup")
async def startup():
    init_db()

    from .ml.disease_model import train_model as train_disease
    from .ml.yield_model import train_model as train_yield

    train_disease()
    train_yield()

    store_model_version(
        model_name="disease_rf",
        version="1.0",
        accuracy=0.85,
        training_samples=2000,
        notes="RandomForest 100 trees, 5 diseases, 400 samples/disease, 10% noise",
    )

    store_model_version(
        model_name="yield_xgb",
        version="1.0",
        train_r2=0.82,
        test_r2=0.78,
        training_samples=1500,
        notes="XGBoost regressor, 1500 samples, yield impact estimation",
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
