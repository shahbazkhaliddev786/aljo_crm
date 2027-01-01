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
> Aljo CRM is in early development. The stack and conventions are in place, and application code is on the way. The architecture below describes the intended design.

## Architecture

```mermaid
flowchart LR
    UI["Next.js frontend"] -->|HTTP| API["FastAPI backend"]
    API --> DB[("PostgreSQL")]
    API --> Redis[("Redis")]
    Redis --> Worker["Celery workers"]
    Worker --> DB
```

- **The API** validates requests with Pydantic and accesses data through SQLAlchemy.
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

## Roadmap

- [x] Define the tech stack and project conventions
- [ ] Backend foundation: FastAPI, PostgreSQL and SQLAlchemy
- [ ] Background processing: Celery and Redis
- [ ] Frontend foundation: Next.js, shadcn/ui and Tailwind CSS
- [ ] Core CRM features
- [ ] AI features

## Author

**Shahbaz Khalid**, AI Engineer · [GitHub](https://github.com/shahbazkhaliddev786)

## License

Released under the [MIT License](LICENSE).
