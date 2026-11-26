from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError

from backend.app.core.config import settings
from backend.app.core.logging_config import setup_logging
from backend.app.core.exceptions import (
    AppException,
    app_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    generic_exception_handler,
)
from backend.app.api.endpoints.auth import router as auth_router
from backend.app.api.endpoints.users import router as users_router
from backend.app.api.endpoints.orders import router as orders_router
from backend.app.api.endpoints.tickets import router as tickets_router
from backend.app.api.endpoints.messages import router as messages_router
from backend.app.api.endpoints.refunds import router as refunds_router
from backend.app.api.endpoints.escalations import router as escalations_router

# Initialize structured logging
setup_logging()

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AI-powered e-commerce support platform backend with multi-turn support agent, return policy engine, and human escalation workflows.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows frontend in dev or Docker
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# API Routers
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(orders_router)
app.include_router(tickets_router)
app.include_router(messages_router)
app.include_router(refunds_router)
app.include_router(escalations_router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "app": settings.PROJECT_NAME}
