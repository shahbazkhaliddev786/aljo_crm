<div align="center">

# Aljo CRM

**An AI-native CRM, built with FastAPI and Next.js.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Status: early development](https://img.shields.io/badge/Status-early%20development-orange.svg)

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-FF4438?logo=redis&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-000000?logo=nextdotjs&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?logo=tailwindcss&logoColor=white)

</div>

## Overview

Aljo CRM is an open-source customer relationship management platform designed around AI from the start, rather than having it added on later. It pairs an API-first Python backend with a modern React frontend.

> [!NOTE]
> Aljo CRM is in early development. The foundation runs end to end, with accounts and contacts as the first features. AI features are next on the roadmap and not built yet.

## Architecture

```mermaid
flowchart LR
    UI["Next.js frontend"] -->|HTTP| API["FastAPI backend"]
    API --> DB[("PostgreSQL")]
    API --> Redis[("Redis")]
    Redis --> Worker["Celery workers"]
    Worker --> DB
```

- **Routers** receive the request, pass it to a service and return the response.
- **Services** hold all business logic and know nothing about HTTP. Their errors are turned into responses in one place.
- **Authentication** uses opaque session tokens in an HttpOnly cookie. PostgreSQL stores only their hashes, and signing out revokes a session immediately.
- **The API client** is generated from the backend's OpenAPI schema, so the frontend and backend types stay in sync.
- **Long-running work** goes to Celery workers through Redis, which keeps API responses fast.
- **Frontend state** is split by purpose: TanStack Query for server data, Zustand for UI state.

## Tech stack

| Layer | Technologies |
| --- | --- |
| API | Python, FastAPI, Pydantic |
| Data | PostgreSQL, SQLAlchemy |
| Background jobs | Celery, Redis |
| Frontend | Next.js, shadcn/ui, Tailwind CSS |
| State management | TanStack Query (server), Zustand (UI) |

## Getting started

With [Docker](https://docs.docker.com/get-started/get-docker/) installed, start everything:

```bash
docker compose up --build
```

- App: http://localhost:3000
- API docs: http://localhost:8000/docs

### Local development

You need [uv](https://docs.astral.sh/uv/) and Node.js 22.18 or later. Start the databases:

```bash
docker compose up -d postgres redis
```

Run the API from `backend/`:

```bash
cp .env.example .env
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Run the frontend from `frontend/`:

```bash
npm install
npm run dev
```

To run background jobs, start a worker from `backend/`:

```bash
uv run celery -A app.worker worker --loglevel=info
```

### Checks

| From | Command |
| --- | --- |
| The repo root | `uv run --project backend pre-commit run --all-files` |
| `backend/` | `uv run pytest` |
| `frontend/` | `npm run lint && npm run typecheck && npm test` |

Backend tests need PostgreSQL and Redis running. They use a separate `aljo_crm_test` database and Redis database 15, which they clear.

### Backend test layers

Run one layer from `backend/` with its marker. `uv run pytest` runs the first three.

| Layer | Command | What it covers |
| --- | --- | --- |
| Unit | `uv run pytest --no-cov -m unit` | Logic, validation and routes, without a database |
| Integration | `uv run pytest --no-cov -m integration` | Services, constraints and migrations on real PostgreSQL and Redis |
| Security | `uv run pytest --no-cov -m security` | Access control, sign-in protection, and generated requests to every endpoint |
| Smoke | `uv run pytest --no-cov -m smoke` | Read-only checks for a running server, safe in production |
| End-to-end | `uv run pytest --no-cov -m e2e` | A whole user journey on a running server |

Smoke and end-to-end tests call `http://localhost:8000`. Set `TARGET_URL` to test another server. End-to-end tests create accounts, so don't run them against production.

With the API running, attack it with [OWASP ZAP](https://www.zaproxy.org) from the repo root. This writes a report to `zap-reports/`:

```bash
.github/scripts/zap-scan.sh
```

CI runs every layer and the ZAP scan on each pull request, and requires 80% test coverage.

### Commit hooks

Backend linting, type checks and secret scanning also run on every commit. Turn this on once after cloning, from the repo root:

```bash
uv run --project backend pre-commit install
```

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org), such as `feat: add contact search` or `fix: reject empty names`.

After changing the API, regenerate the frontend client:

```bash
(cd backend && uv run python -m scripts.export_openapi) && (cd frontend && npm run generate:api)
```

## Deployment

- **Use the same parent domain** for the app and the API, such as `app.example.com` and `api.example.com`. Browsers don't send the session cookie between unrelated domains, so sign-in fails if, for example, the app is on `vercel.app` and the API is somewhere else.
- **Serve both over HTTPS** and leave `COOKIE_SECURE` unset.
- **Set `CORS_ORIGINS`** to the app's address, and build the frontend with `NEXT_PUBLIC_API_URL` set to the API's address.
- **Behind a proxy or load balancer,** set `FORWARDED_ALLOW_IPS` to its address. Otherwise all visitors appear to share one IP address, and so one rate limit.

## Project structure

```text
backend/
├── app/
│   ├── core/        # Settings, database session, errors
│   ├── models/      # SQLAlchemy tables
│   ├── schemas/     # Pydantic request and response types
│   ├── services/    # Business logic
│   ├── routers/     # HTTP endpoints
│   └── tasks/       # Celery tasks
├── migrations/      # Alembic migrations
└── tests/
frontend/
└── src/
    ├── app/         # Next.js routes
    ├── components/  # Shared UI (shadcn/ui)
    ├── features/    # Code grouped by feature
    ├── lib/api/     # Generated API client
    └── stores/      # Zustand UI state
```

## Roadmap

- [x] Define the tech stack and project conventions
- [x] Backend foundation: FastAPI, PostgreSQL and SQLAlchemy
- [x] Background processing: Celery and Redis
- [x] Frontend foundation: Next.js, shadcn/ui and Tailwind CSS
- [x] Contacts: create and list
- [ ] Contacts: edit and delete in the UI
- [x] Accounts: register, sign in and sign out, with rate limiting
- [ ] Accounts: password reset and email verification
- [ ] More CRM features
- [ ] AI features

## Author

**Shahbaz Khalid**, AI Engineer · [GitHub](https://github.com/shahbazkhaliddev786)

## License

Released under the [MIT License](LICENSE).
