"""HN-001-003. Explicit fields keep contacts and private replies out of results."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class NewBand(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=80)
    city: str = Field(min_length=2, max_length=80)
    purpose: Literal["تمرین", "اجرای زنده", "ضبط", "اجرای خیریه"]
    practice: str = Field(min_length=2, max_length=100)
    venue: Literal["مکان داریم", "نیاز به مکان", "آنلاین"]
    payment: Literal["رایگان", "با دستمزد", "توافقی"]
    instruments: list[UUID] = Field(min_length=1, max_length=8)


class ReplyAction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["accept", "decline", "cancel", "leave"]


class Person(BaseModel):
    user_id: int
    display_name: str
    city: str | None


class Candidate(Person):
    same_city: bool
    primary: bool
    level: str


class Reply(BaseModel):
    id: int
    person: Person
    status: str


class Seat(BaseModel):
    id: int
    instrument_id: UUID
    instrument: str
    member: Person | None
    replies: list[Reply]


class BandView(BaseModel):
    id: int
    name: str
    owner: Person
    city: str
    purpose: str
    practice: str
    venue: str
    payment: str
    closed: bool
    seats: list[Seat]


class Outcome(BaseModel):
    id: int
    status: str
