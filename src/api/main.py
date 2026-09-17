from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.models.predict_fixture import FixturePredictor
from src.api.routes import router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize and warm-up the inference engine
    print("[FastAPI] Initializing FixturePredictor and loading model artifacts...")
    app.state.predictor = FixturePredictor()
    print("[FastAPI] FixturePredictor loaded successfully.")
    yield
    print("[FastAPI] Shutting down application...")

app = FastAPI(
    title="Premier League ML Prediction & Tactical Analytics API",
    description="Backend API serving calibrated neural networks and ensemble inference for Premier League match outcomes, goal differences, and player projections.",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for the frontend development server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

@app.get("/")
def root():
    return {
        "name": "Premier League Prediction Engine API",
        "docs_url": "/docs",
        "health_check": "/api/health"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.api.main:app", host="0.0.0.0", port=8000, reload=True)
