from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.domains.locations.model import City
from app.domains.music.instruments.model import Instrument, UserInstrument
from app.domains.profiles.model import Profile
from app.domains.users.model import User

router = APIRouter(prefix="/search", tags=["Search"])

LEVEL_ALIASES = {
    "مبتدی": "beginner",
    "متوسط": "intermediate",
    "مقدماتی": "elementary",
    "پیشرفته": "advanced",
    "حرفه‌ای": "expert",
    "حرفه ای": "expert",
    "مدرس": "teacher",
}


@router.get("/musicians")
def search_musicians(
    q: str | None = Query(default=None, max_length=100),
    city_id: int | None = Query(default=None, ge=1),
    city: str | None = Query(default=None, max_length=100),
    instrument_id: UUID | None = Query(default=None),
    instrument: str | None = Query(default=None, max_length=100),
    level: str | None = Query(default=None, max_length=50),
    skill: str | None = Query(default=None, max_length=50),
    style: str | None = Query(default=None, max_length=100),
    online: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Search active musician profiles with canonical filters and UI-friendly aliases."""
    query = (
        db.query(Profile)
        .join(User, User.id == Profile.user_id)
        .filter(User.is_active.is_(True))
    )

    if city_id is None and city and city.strip():
        city_ref = (
            db.query(City)
            .filter(
                City.is_active.is_(True),
                or_(
                    City.name == city.strip(),
                    City.api_value == city.strip(),
                    City.slug == city.strip(),
                ),
            )
            .first()
        )
        if city_ref:
            city_id = city_ref.id
        else:
            query = query.filter(Profile.city.ilike(f"%{city.strip()}%"))

    if city_id is not None:
        query = query.filter(Profile.city_id == city_id)

    resolved_instrument_id = instrument_id
    if resolved_instrument_id is None and instrument and instrument.strip():
        instrument_ref = (
            db.query(Instrument)
            .filter(Instrument.name.ilike(instrument.strip()))
            .first()
        )
        if instrument_ref:
            resolved_instrument_id = instrument_ref.id
        else:
            query = query.filter(False)

    resolved_level = level or (LEVEL_ALIASES.get(skill.strip(), skill.strip()) if skill and skill.strip() else None)

    terms = [value.strip() for value in (q, style) if value and value.strip()]
    needs_instrument_join = resolved_instrument_id is not None or resolved_level is not None or bool(terms)

    if needs_instrument_join:
        query = query.outerjoin(UserInstrument, UserInstrument.user_id == Profile.user_id)
        query = query.outerjoin(Instrument, Instrument.id == UserInstrument.instrument_id)

    if terms:
        query = query.filter(
            or_(*[
                clause
                for term in terms
                for clause in (
                    Profile.display_name.ilike(f"%{term}%"),
                    Profile.bio.ilike(f"%{term}%"),
                    Profile.city.ilike(f"%{term}%"),
                    Instrument.name.ilike(f"%{term}%"),
                    Instrument.family.ilike(f"%{term}%"),
                )
            ])
        )

    if resolved_instrument_id is not None:
        query = query.filter(UserInstrument.instrument_id == resolved_instrument_id)

    if resolved_level is not None:
        query = query.filter(UserInstrument.level == resolved_level)

    online_cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
    if online:
        query = query.filter(User.last_seen_at >= online_cutoff)

    query = query.distinct()
    total = query.count()
    results = query.offset((page - 1) * limit).limit(limit).all()

    city_ids = {p.city_id for p in results if p.city_id is not None}
    cities = {}
    if city_ids:
        cities = {city.id: city for city in db.query(City).filter(City.id.in_(city_ids)).all()}

    output = []
    for profile in results:
        city_ref = cities.get(profile.city_id)
        last_seen = profile.user.last_seen_at
        if last_seen is not None and last_seen.tzinfo is None:
            last_seen = last_seen.replace(tzinfo=timezone.utc)
        is_online = bool(last_seen and last_seen >= online_cutoff)
        output.append(
            {
                "user_id": profile.user_id,
                "display_name": profile.display_name,
                "birth_year": profile.birth_year,
                "city": city_ref.api_value if city_ref else profile.city,
                "city_id": profile.city_id,
                "city_name": city_ref.name if city_ref else profile.city,
                "city_slug": city_ref.slug if city_ref else None,
                "is_verified": profile.is_verified,
                "is_online": is_online,
                "last_seen_at": profile.user.last_seen_at,
                "updated_at": profile.updated_at,
                "bio": profile.bio,
                "id": str(profile.id),
                "gender": profile.gender,
                "avatar_url": profile.avatar_url,
                "created_at": profile.created_at,
            }
        )

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit if total else 0,
        "results": output,
    }


@router.get("/instruments")
def search_instruments(
    q: str | None = Query(default=None, max_length=100),
    family: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
):
    query = db.query(Instrument)
    if q and q.strip():
        query = query.filter(Instrument.name.ilike(f"%{q.strip()}%"))
    if family and family.strip():
        query = query.filter(Instrument.family == family.strip())
    return query.order_by(Instrument.name).all()
