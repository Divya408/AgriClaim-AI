from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database.db import init_db
from app.api.routes import router as api_router

app = FastAPI(
    title="AgriClaim AI",
    description=(
        "A Multimodal Retrieval-Augmented Generative AI Framework for Crop Loss "
        "Assessment and Agricultural Insurance Claim Assistance. "
        "AgriClaim AI provides AI-assisted crop assessment and information retrieval. "
        "It does not provide official insurance approval, legal advice, or an official "
        "crop-loss assessment."
    ),
    version="1.0.0",
)

origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": f"Internal error: {str(exc)}"})


app.include_router(api_router, prefix="/api")


@app.get("/")
def root():
    return {
        "message": "AgriClaim AI backend is running.",
        "docs": "/docs",
        "health": "/api/health",
    }
