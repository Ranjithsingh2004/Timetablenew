from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging_config import setup_logging, get_logger

# Initialize logging
setup_logging()
logger = get_logger(__name__)

# Get settings
settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title="Timetable Agent API",
    description="AI-powered timetable generation using Google Gemini LLM",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router)


@app.on_event("startup")
async def startup_event():
    """Log application startup."""
    logger.info("=" * 60)
    logger.info("Timetable Agent API Starting")
    logger.info("=" * 60)
    logger.info(f"API Version: {app.version}")
    logger.info(f"Host: {settings.FASTAPI_HOST}:{settings.FASTAPI_PORT}")
    logger.info(f"LLM Model: {settings.GEMINI_MODEL}")
    logger.info(f"Log Level: {settings.LOG_LEVEL}")
    logger.info(f"Log File: {settings.LOG_PATH}")
    logger.info("=" * 60)


@app.on_event("shutdown")
async def shutdown_event():
    """Log application shutdown."""
    logger.info("Timetable Agent API Shutting Down")


@app.get("/")
async def root():
    """
    Root endpoint with API information.

    Returns:
        API information and status
    """
    return {
        "service": "Timetable Agent API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "generate": "/generate",
            "health": "/health",
            "docs": "/docs",
        },
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.FASTAPI_HOST,
        port=settings.FASTAPI_PORT,
        reload=True,
        log_config=None,  # Use our custom logging config
    )
