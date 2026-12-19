# Hamnavaz — Product Graph

```text
USER
  ↓
AUTH
  ↓
PROFILE
  ├── INSTRUMENTS
  └── SKILLS
       ↓
   DISCOVERY
    ├── SEARCH
    └── MATCH
         ↓
  COLLABORATION
    ├── REQUEST
    ├── MESSAGES
    └── NOTIFICATIONS

Supporting edges:
PROFILE ↔ RATINGS
PROFILE ↔ FAVORITES
INSTRUMENT ↔ SEARCH
CITY ↔ SEARCH
ONLINE_STATUS ↔ DISCOVERY
```

## Graph development rule
Every new feature should identify its nodes, edges, API endpoints, UI surface, persistence requirement, and verification test before being considered complete.

## HN-001-003 · Group recruitment

- Home, dashboard and instruments lead to `/bands`, with `?new=1` for creation or `?play=1` for instruments.
- BandRoom and BandCard call `frontend/lib/api.ts`. The client reads profile, instrument catalog and assignments, then `GET /api/bands/` with open, fit or mine scope. The session identifies the actor.
- `POST /api/bands/` creates a group and 1–8 seats. Under each seat the owner may list candidates or invite one musician. A performer can apply. A reply is accepted or declined only by its recipient. A sender can cancel. Members can leave. Only the owner can close recruitment.
- The API delegates to recruitment services. BandPlan links a newly listed group to the existing Band. BandSeat links a catalog instrument. BandReply links a user and seat. Notifications share the transaction. An accepted member occupies a seat, other pending replies for that seat become filled.
- Verification covers both consent directions, cross-account isolation and simultaneous acceptance in `tests/test_band_recruitment.py`. The two-context browser test covers registration through the final roster and instrument label.
