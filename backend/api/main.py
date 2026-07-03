import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from database.session import get_db

from api.routes.state_routes import router as state_router
from api.routes.district_routes import router as district_router
from api.routes.dashboard_routes import router as dashboard_router
from digital_twin_engine.router import router as twin_router
from api.routes.trends_routes import router as trends_router
from api.routes.prediction_routes import router as prediction_router
from api.routes.risk_routes import router as risk_router
from api.routes.alert_routes import router as alert_router
from api.routes.compare_routes import router as compare_router
from api.routes.map_routes import router as map_router
app = FastAPI(
    title="ClimateTwin API",
    description="AI-Powered Digital Twin of India's Climate — Maharashtra MVP",
    version="0.1.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(state_router)
app.include_router(district_router)
app.include_router(dashboard_router)
app.include_router(twin_router)
app.include_router(trends_router)
app.include_router(prediction_router)
app.include_router(risk_router)
app.include_router(alert_router)
app.include_router(compare_router)
app.include_router(map_router)

@app.get("/")
def root():
    return {
        "service": "ClimateTwin API",
        "status": "running",
        "version": "0.1.0",
    }


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"

    return {
        "api": "healthy",
        "database": db_status,
    }
