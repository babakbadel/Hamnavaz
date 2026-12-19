# Hamnavaz

## اجرای همنواز روی رایانه · HN-001-003

از پوشه‌ای تازه استفاده کن. در ویندوز، پایتون ۳٫۱۲ همراه با Python Launcher و نود ۲۲ همراه با npm را نصب کن. فایل `Start-Hamnavaz.cmd` را باز کن. در لینوکس با همین نسخه‌ها `python3.12 scripts/start-local.py` را اجرا کن. راه‌انداز برای نصب وابستگی‌ها به اینترنت نیاز دارد و روی همین رایانه کار می‌کند. نشانی سایت [نسخه محلی](http://127.0.0.1:3100/) است.

پس از ثبت‌نام با ایمیل و تکمیل پروفایل، از بخش «گروه‌ها» سازت را ثبت کن. با حساب دوم یک گروه بساز و نوازنده را دعوت کن. بخش «گروه‌ها و دعوت‌ها» برای بررسی نتیجه است. پایان کار با Ctrl+C است. برای نگهداری اطلاعات، پس از توقف برنامه از `.hn-local/practice.db` کپی بگیر. پس از هر بار اجرای راه‌انداز دوباره وارد حساب شو.

کد اصلی در پوشه‌های `app/` و `frontend/` است. این شاخه بر تغییرات درخواست ۱۷ بنا شده است. راه‌انداز روی لینوکس بررسی شد. اجرای فایل فرمان ویندوز هنوز به آزمایش روی ویندوز نیاز دارد. قبل از انتشار عمومی، مسیر API و اتصال پایگاه داده باید در محیط آزمایشی بررسی شوند.

Hamnavaz is a Persian RTL music-collaboration platform for finding musicians, instruments, collaboration opportunities, messaging, ratings, favorites and matching.

## Production architecture

- **Frontend:** Next.js App Router + React + TypeScript
- **Backend:** FastAPI + SQLAlchemy
- **Database migrations:** Alembic
- **Authentication:** JWT-based local authentication with Google OAuth scaffolding
- **Hosting:** Vercel, with Next.js frontend and FastAPI backend in the same monorepo/service configuration
- **Testing:** pytest + production smoke checks
- **Architecture:** modular monolith; microservices are intentionally deferred until justified by scale

The canonical production frontend is the `frontend/` Next.js application. Older frontend implementations are retained only as migration history and are not part of the production path.

## Development

Backend entry point:

```bash
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm ci
npm run dev
```

Backend health check:

```text
GET /api/health
```

Production API health check through Vercel:

```text
GET /api/health
```

API documentation:

```text
/api/docs
```

## Release rules

- `main` is the canonical integration branch.
- GitHub Actions validates backend migrations/tests and frontend typecheck/build.
- Production smoke checks verify public routes, API health/docs, security headers and protected API boundaries.
- Vercel deployment URLs may be protected by Deployment Protection; use the production domain for public verification. Standard Vercel Deployment Protection can protect preview/direct deployment URLs while leaving the production domain public. citeturn852174search0turn852174search1

## Project continuity

`PROJECT_MEMORY.md`, `DECISIONS.md`, `CHANGELOG.md`, `TODO.md` and `docs/AI-OPS.md` are maintained as the repository-backed source of project continuity, decisions, Graphy relationships, Headroom rules and development logging.

## Deployment and release evidence

Read [DEPLOYMENT.md](docs/DEPLOYMENT.md) for the single deployment path and [RELEASE_READINESS.md](docs/RELEASE_READINESS.md) for verified gates and remaining blockers.
