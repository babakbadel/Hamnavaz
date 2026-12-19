import logging
import os
from datetime import datetime

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/health")
def health():
    return {
        "status": "ok",
        "service": "Hamnavaz API",
        "version": "1.0.0",
        "time": datetime.utcnow().isoformat(),
    }


@router.get("/version")
def version():
    return {
        "name": "Hamnavaz",
        "api_version": "1.0.0",
        "stage": settings.ENVIRONMENT,
        "commit_sha": os.getenv("VERCEL_GIT_COMMIT_SHA") or os.getenv("GITHUB_SHA"),
        "ready_for_migration": True,
    }


@router.get("/ready", responses={503: {"description": "Service not ready"}})
def readiness(db: Session = Depends(get_db)):
    """Read-only check. Never expose a database exception or any user records."""
    headers = {"Cache-Control": "no-store"}
    stage = "connection"
    try:
        db.execute(text("SELECT 1")).scalar_one()
        stage = "migration"
        revision = db.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        if revision != "band_plans_20261219":
            raise RuntimeError("Unexpected revision")
        stage = "tables"
        db.execute(
            text(
                "SELECT users.id, profiles.user_id, instruments.id, user_instruments.user_id, "
                "band_plans.band_id, band_seats.id, band_replies.id "
                "FROM users, profiles, instruments, user_instruments, band_plans, band_seats, "
                "band_replies WHERE 1=0"
            )
        )
    except Exception:
        logging.getLogger(__name__).warning("Readiness failed at %s", stage)
        return JSONResponse({"status": "unavailable"}, status_code=503, headers=headers)
    return JSONResponse({"status": "ready"}, headers=headers)
