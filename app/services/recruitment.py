"""HN-001-003. Consent, discovery and roster changes for musician-led bands."""

from collections import defaultdict

from fastapi import HTTPException
from sqlalchemy import case, exists, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domains.collaboration.band import Band
from app.domains.collaboration.recruitment import BandPlan, BandReply, BandSeat
from app.domains.common.notification import Notification
from app.domains.music.instruments.model import Instrument, UserInstrument
from app.domains.profiles.model import Profile
from app.domains.users.model import User
from app.schemas.recruitment import (
    BandView,
    Candidate,
    NewBand,
    Outcome,
    Person,
    Reply,
    Seat,
)

PENDING = ("applied", "invited")


def _person(profile: Profile) -> Person:
    return Person(user_id=profile.user_id, display_name=profile.display_name, city=profile.city)


def _profile(db: Session, user_id: int) -> Profile:
    result = db.scalar(
        select(Profile)
        .join(User)
        .where(Profile.user_id == user_id, User.is_active.is_(True), User.deleted_at.is_(None))
    )
    if result is None:
        raise HTTPException(404, "Active profile required")
    return result


def _notice(db: Session, recipient: int, title: str, band: Band) -> None:
    db.add(Notification(user_id=recipient, title=title, text=f"گروه «{band.name}» · بخش گروه‌ها"))


def _finish(db: Session, reply: BandReply) -> Outcome:
    try:
        db.flush()
        result = Outcome(id=reply.id, status=reply.status)
        db.commit()
        return result
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Seat or membership already taken") from None


def create(db: Session, actor: int, data: NewBand) -> Outcome:
    _profile(db, actor)
    ids = set(data.instruments)
    if set(db.scalars(select(Instrument.id).where(Instrument.id.in_(ids)))) != ids:
        raise HTTPException(422, "Unknown instrument")
    owned = db.scalar(
        select(func.count())
        .select_from(Band)
        .join(BandPlan)
        .where(Band.owner_id == actor, BandPlan.closed.is_(False))
    )
    if owned >= 10:
        raise HTTPException(429, "Too many active bands")
    band = Band(name=data.name, owner_id=actor, city=data.city)
    db.add(band)
    db.flush()
    db.add(
        BandPlan(
            band_id=band.id,
            purpose=data.purpose,
            practice=data.practice,
            venue=data.venue,
            payment=data.payment,
        )
    )
    db.flush()
    result = Outcome(id=band.id, status="open")
    db.add_all([BandSeat(band_id=band.id, instrument_id=i) for i in data.instruments])
    db.commit()
    return result


def directory(db: Session, actor: int, scope: str, page: int) -> list[BandView]:
    _profile(db, actor)
    involved = exists().where(BandReply.band_id == Band.id, BandReply.user_id == actor)
    query = (
        select(Band, BandPlan, Profile)
        .join(BandPlan, BandPlan.band_id == Band.id)
        .join(Profile, Profile.user_id == Band.owner_id)
        .join(User, User.id == Band.owner_id)
        .where(User.is_active.is_(True), User.deleted_at.is_(None))
    )
    if scope == "mine":
        query = query.where(or_(Band.owner_id == actor, involved))
    else:
        available = select(BandSeat.id).where(
            BandSeat.band_id == Band.id,
            ~exists().where(BandReply.seat_id == BandSeat.id, BandReply.status == "accepted"),
        )
        if scope == "fit":
            available = available.where(
                BandSeat.instrument_id.in_(
                    select(UserInstrument.instrument_id).where(UserInstrument.user_id == actor)
                )
            )
            query = query.where(Band.owner_id != actor, ~involved)
        query = query.where(BandPlan.closed.is_(False), available.exists())
    rows = db.execute(query.order_by(Band.id.desc()).offset((page - 1) * 20).limit(20)).all()
    if not rows:
        return []
    ids = [band.id for band, _, _ in rows]
    mine = [band.id for band, _, _ in rows if band.owner_id == actor]
    seats = defaultdict(list)
    by_id = {}
    for seat, name in db.execute(
        select(BandSeat, Instrument.name)
        .join(Instrument)
        .where(BandSeat.band_id.in_(ids))
        .order_by(BandSeat.id)
    ):
        item = Seat(
            id=seat.id, instrument_id=seat.instrument_id, instrument=name, member=None, replies=[]
        )
        seats[seat.band_id].append(item)
        by_id[seat.id] = item
    # Owner sees incoming/outgoing decisions. Other members only see occupied seats and their own replies.
    responses = (
        select(BandReply, Profile, User.is_active, User.deleted_at)
        .outerjoin(Profile, Profile.user_id == BandReply.user_id)
        .join(User, User.id == BandReply.user_id)
        .where(
            BandReply.band_id.in_(ids),
            or_(
                BandReply.status == "accepted",
                BandReply.user_id == actor,
                BandReply.band_id.in_(mine),
            ),
        )
        .order_by(BandReply.id)
    )
    for reply, profile, active, deleted in db.execute(responses):
        seat = by_id[reply.seat_id]
        person = (
            _person(profile)
            if profile and active and deleted is None
            else Person(user_id=reply.user_id, display_name="عضو غیرفعال", city=None)
        )
        if reply.status == "accepted":
            seat.member = person
        if reply.user_id == actor or reply.band_id in mine:
            seat.replies.append(Reply(id=reply.id, status=reply.status, person=person))
    return [
        BandView(
            id=b.id,
            name=b.name,
            city=b.city,
            owner=_person(owner),
            purpose=p.purpose,
            practice=p.practice,
            venue=p.venue,
            payment=p.payment,
            closed=p.closed,
            seats=seats[b.id],
        )
        for b, p, owner in rows
    ]


def _plan(db: Session, band_id: int, lock: bool = True) -> tuple[Band, BandPlan]:
    # Serialize decisions on the same roster. SQLite ignores FOR UPDATE, so acquire its write lock first.
    if lock and db.get_bind().dialect.name == "sqlite":
        db.execute(
            update(BandPlan).where(BandPlan.band_id == band_id).values(closed=BandPlan.closed)
        )
    query = select(Band, BandPlan).join(BandPlan).where(Band.id == band_id)
    row = db.execute(query.with_for_update() if lock else query).first()
    if not row:
        raise HTTPException(404, "Band not found")
    _profile(db, row.Band.owner_id)
    return row.Band, row.BandPlan


def _open_seat(db: Session, plan: BandPlan, seat_id: int) -> BandSeat:
    seat = db.get(BandSeat, seat_id)
    if seat is None or seat.band_id != plan.band_id:
        raise HTTPException(404, "Seat not found")
    if plan.closed or db.scalar(
        select(BandReply.id).where(BandReply.seat_id == seat_id, BandReply.status == "accepted")
    ):
        raise HTTPException(409, "Recruitment closed or seat filled")
    return seat


def candidates(db: Session, actor: int, band_id: int, seat_id: int) -> list[Candidate]:
    band, plan = _plan(db, band_id, lock=False)
    if band.owner_id != actor:
        raise HTTPException(403, "Owner only")
    seat = _open_seat(db, plan, seat_id)
    same = func.lower(func.trim(Profile.city)) == band.city.lower()
    query = (
        select(Profile, UserInstrument, same.label("same_city"))
        .join(UserInstrument, UserInstrument.user_id == Profile.user_id)
        .join(User, User.id == Profile.user_id)
        .where(
            User.is_active.is_(True),
            User.deleted_at.is_(None),
            Profile.user_id != actor,
            UserInstrument.instrument_id == seat.instrument_id,
            ~exists().where(BandReply.band_id == band_id, BandReply.user_id == Profile.user_id),
        )
        .order_by(case((same, 0), else_=1), UserInstrument.is_primary.desc(), Profile.user_id)
        .limit(12)
    )
    return [
        Candidate(
            **_person(p).model_dump(), same_city=bool(local), primary=i.is_primary, level=i.level
        )
        for p, i, local in db.execute(query)
    ]


def _plays(db: Session, musician: int, seat: BandSeat) -> None:
    if not db.scalar(
        select(UserInstrument.id).where(
            UserInstrument.user_id == musician, UserInstrument.instrument_id == seat.instrument_id
        )
    ):
        raise HTTPException(422, "Instrument missing from profile")


def propose(db: Session, actor: int, band_id: int, seat_id: int, invitee: int | None) -> Outcome:
    band, plan = _plan(db, band_id)
    inviting = invitee is not None
    if inviting != (actor == band.owner_id):
        raise HTTPException(403, "Only the owner can invite, and the owner cannot apply")
    musician = invitee if inviting else actor
    if musician == band.owner_id:
        raise HTTPException(422, "Cannot invite yourself")
    _profile(db, musician)
    seat = _open_seat(db, plan, seat_id)
    _plays(db, musician, seat)
    if db.scalar(
        select(BandReply.id).where(BandReply.band_id == band_id, BandReply.user_id == musician)
    ):
        raise HTTPException(409, "Already responded to this band")
    pending = db.scalar(
        select(func.count())
        .select_from(BandReply)
        .where(BandReply.seat_id == seat_id, BandReply.status.in_(PENDING))
    )
    if pending >= 20:
        raise HTTPException(429, "Too many pending replies")
    reply = BandReply(
        user_id=musician,
        seat_id=seat_id,
        band_id=band_id,
        status="invited" if inviting else "applied",
    )
    db.add(reply)
    _notice(
        db,
        musician if inviting else band.owner_id,
        "دعوت به گروه" if inviting else "درخواست عضویت در گروه",
        band,
    )
    return _finish(db, reply)


def decide(db: Session, actor: int, band_id: int, reply_id: int, action: str) -> Outcome:
    band, plan = _plan(db, band_id)
    reply = db.get(BandReply, reply_id)
    if not reply or reply.band_id != band_id or actor not in (band.owner_id, reply.user_id):
        raise HTTPException(404, "Reply not found")
    other = reply.user_id if actor == band.owner_id else band.owner_id
    if action == "leave":
        if actor != reply.user_id or reply.status != "accepted":
            raise HTTPException(403, "Members can only leave for themselves")
        db.delete(reply)
        _notice(db, other, "خروج عضو از گروه", band)
        db.commit()
        return Outcome(id=reply_id, status="left")
    if reply.status not in PENDING:
        raise HTTPException(409, "Reply already resolved")
    recipient = reply.user_id if reply.status == "invited" else band.owner_id
    if (action == "cancel") == (actor == recipient):
        raise HTTPException(403, "Only the recipient can decide and only the sender can cancel")
    if action == "accept":
        _profile(db, reply.user_id)
        _plays(db, reply.user_id, _open_seat(db, plan, reply.seat_id))
        reply.status = "accepted"
        db.execute(
            update(BandReply)
            .where(
                BandReply.seat_id == reply.seat_id,
                BandReply.status.in_(PENDING),
                BandReply.id != reply_id,
            )
            .values(status="filled")
        )
        _notice(db, other, "عضویت در گروه تأیید شد", band)
    else:
        reply.status = "declined" if action == "decline" else "cancelled"
        _notice(
            db,
            other,
            "پیشنهاد عضویت رد شد" if action == "decline" else "پیشنهاد عضویت لغو شد",
            band,
        )
    return _finish(db, reply)


def close(db: Session, actor: int, band_id: int) -> Outcome:
    band, plan = _plan(db, band_id)
    if band.owner_id != actor:
        raise HTTPException(403, "Owner only")
    plan.closed = True
    db.execute(
        update(BandReply)
        .where(BandReply.band_id == band_id, BandReply.status.in_(PENDING))
        .values(status="cancelled")
    )
    db.commit()
    return Outcome(id=band_id, status="closed")
