
import time
import logging
import sentry_sdk

from fastapi import (
    Depends,
    APIRouter,
    FastAPI,
    HTTPException,
    Request,
    Response
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from redis.exceptions import RedisError

from prometheus_client import (
    generate_latest,
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    multiprocess
)

from database import get_db
from routers.auth import router as auth_router
from routers.loan_applications import router as loan_router
from routers.loan_status import router as status_router

from utils.logging_config import setup_logging
from middleware.request_id import RequestIDMiddleware
from utils.redis_client import redis_client
from utils.metrics import REQUEST_COUNT, REQUEST_LATENCY, ERROR_COUNT
from config import settings


setup_logging()

if settings.SENTRY_DSN:
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        traces_sample_rate=0.1,
        data_collection={
            "user_info": False,
            "http_bodies": [],
            "database_query_data": False,
            "stack_frame_variables": {
                "mode": "denylist"
            },
        },
    )


app = FastAPI()
api_v1_router = APIRouter(prefix="/api/v1")


# Global HTTP Exception Handler
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": str(exc.detail),
            "details": None
        },
        headers=exc.headers
    )


# Global Validation Error Handler
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": "Validation failed",
            "details": exc.errors()
        }
    )


# Global Unexpected Exception Handler
@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger = logging.getLogger(__name__)
    logger.exception("Unexpected server error")

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "Internal server error",
            "details": None
        }
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    start_time = time.perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response

    finally:
        process_time = time.perf_counter() - start_time

        route = request.scope.get("route")
        endpoint = route.path if route else request.url.path

        method = request.method
        status = str(status_code)

        REQUEST_COUNT.labels(
            method=method,
            endpoint=endpoint,
            status_code=status
        ).inc()

        REQUEST_LATENCY.labels(
            method=method,
            endpoint=endpoint
        ).observe(process_time)

        if status_code >= 400:
            ERROR_COUNT.labels(
                method=method,
                endpoint=endpoint,
                status_code=status
            ).inc()

        logger = logging.getLogger(__name__)
        logger.info(
            "Request completed",
            extra={
                "method": method,
                "path": endpoint,
                "status_code": status_code,
                "response_time": round(process_time, 4)
            }
        )


app.add_middleware(RequestIDMiddleware)

@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):

    response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    if request.url.scheme == "https":
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000"
        )

    return response


@app.get("/")
def home():
    return {"message": "Hello"}


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.get("/ready")
def readiness_check(db: Session = Depends(get_db)):

    database_status = "connected"
    redis_status = "connected"

    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        database_status = "disconnected"

    try:
        redis_client.ping()
    except RedisError:
        redis_status = "disconnected"

    if database_status == "disconnected" or redis_status == "disconnected":
        raise HTTPException(
            status_code=503,
            detail={
                "status": "not ready",
                "database": database_status,
                "redis": redis_status
            }
        )

    return {
        "status": "ready",
        "database": database_status,
        "redis": redis_status
    }


@app.get("/metrics")
def metrics():
    registry = CollectorRegistry()
    multiprocess.MultiProcessCollector(registry)

    return Response(
        content=generate_latest(registry),
        media_type=CONTENT_TYPE_LATEST
    )


@app.get("/db-check")
def db_check(db: Session = Depends(get_db)):

    result = db.execute(text("SELECT 1"))

    return {
        "message": "Database connected successfully",
        "database_result": result.scalar()
    }


api_v1_router.include_router(
    loan_router,
    prefix="/loan-applications",
    tags=["Loan Applications"]
)

api_v1_router.include_router(
    status_router,
    prefix="/loan-status",
    tags=["Loan Status"]
)

api_v1_router.include_router(
    auth_router,
    prefix="/auth",
    tags=["Authentication"]
)

app.include_router(api_v1_router)
