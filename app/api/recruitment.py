"""HN-001-003. Member-only recruitment API, separate from the legacy /band stub."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.session import get_db
from app.domains.users.model import User
from app.schemas.recruitment import BandView, Candidate, NewBand, Outcome, ReplyAction
from app.services import recruitment

router = APIRouter(prefix="/bands", tags=["Band recruitment"])
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(get_current_user)]


@router.get("/")
def directory(
    db: DB,
    user: Actor,
    scope: Literal["open", "fit", "mine"] = "open",
    page: Annotated[int, Query(ge=1, le=10000)] = 1,
) -> list[BandView]:
    return recruitment.directory(db, user.id, scope, page)


@router.post("/", status_code=201)
def create(data: NewBand, db: DB, user: Actor) -> Outcome:
    return recruitment.create(db, user.id, data)


@router.get("/{band_id}/seats/{seat_id}/candidates")
def candidates(band_id: int, seat_id: int, db: DB, user: Actor) -> list[Candidate]:
    return recruitment.candidates(db, user.id, band_id, seat_id)


@router.post("/{band_id}/seats/{seat_id}/apply", status_code=201)
def apply(band_id: int, seat_id: int, db: DB, user: Actor) -> Outcome:
    return recruitment.propose(db, user.id, band_id, seat_id, None)


@router.post("/{band_id}/seats/{seat_id}/invite/{user_id}", status_code=201)
def invite(band_id: int, seat_id: int, user_id: int, db: DB, user: Actor) -> Outcome:
    return recruitment.propose(db, user.id, band_id, seat_id, user_id)


@router.put("/{band_id}/replies/{reply_id}")
def decide(band_id: int, reply_id: int, data: ReplyAction, db: DB, user: Actor) -> Outcome:
    return recruitment.decide(db, user.id, band_id, reply_id, data.action)


@router.put("/{band_id}/close")
def close(band_id: int, db: DB, user: Actor) -> Outcome:
    return recruitment.close(db, user.id, band_id)
