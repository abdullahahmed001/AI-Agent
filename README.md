# Multi-Agent AI Workspace

Production-style full-stack AI workspace built with the OpenAI Agents SDK, FastAPI, React, SQLAlchemy, and PostgreSQL-ready persistence.

This project combines a multi-agent orchestration backend with an authenticated frontend for running structured AI workflows, saving conversation history, and resuming prior sessions. It was designed as a portfolio-grade system rather than a toy chatbot.

## Overview

The application supports two core interaction modes:

- Chat: a general-purpose agent with persistent conversation history
- Workflow: a multi-agent pipeline that runs planner, researcher, and executor stages in sequence

Each authenticated user gets isolated sessions, saved workflow runs, and streaming stage output in the UI.

## Highlights

- Multi-agent workflow with distinct planner, researcher, and executor roles
- FastAPI backend with authenticated session and workflow APIs
- React frontend with login, session sidebar, saved workflow history, and live streaming output
- SQLAlchemy ORM with PostgreSQL-ready configuration and SQLite fallback for local development
- JWT-based authentication with secure password hashing
- Automated backend tests
- Dockerized backend/frontend setup
- GitHub Actions CI
- Render deployment scaffold

## Demo Capabilities

### Chat

- Start authenticated conversations
- Persist message history per user session
- Resume prior sessions from the frontend

### Workflow

- Submit a goal to a planner, researcher, and executor pipeline
- Receive structured outputs for each stage
- Stream stage-by-stage results to the UI
- Save and revisit workflow runs later

## Tech Stack

### Backend

- FastAPI
- OpenAI Agents SDK
- SQLAlchemy 2.x
- PostgreSQL via `psycopg`
- JWT via `PyJWT`
- Password hashing via `pwdlib`

### Frontend

- React
- Vite

### DevOps

- Docker
- Docker Compose
- GitHub Actions
- Render blueprint

## Architecture

```text
React Frontend
    |
    v
FastAPI API
    |
    +-- Auth layer (JWT + password hashing)
    +-- Session management
    +-- Multi-agent orchestration
    |
    v
SQLAlchemy ORM
    |
    v
PostgreSQL / SQLite
```

Core backend modules:

- [`src/ai_agent/api.py`](./src/ai_agent/api.py): API routes and request handling
- [`src/ai_agent/agent.py`](./src/ai_agent/agent.py): multi-agent orchestration logic
- [`src/ai_agent/database.py`](./src/ai_agent/database.py): database engine and sessions
- [`src/ai_agent/models.py`](./src/ai_agent/models.py): ORM models
- [`src/ai_agent/auth.py`](./src/ai_agent/auth.py): JWT and password hashing utilities
- [`src/ai_agent/storage.py`](./src/ai_agent/storage.py): session and workflow persistence
- [`src/ai_agent/users.py`](./src/ai_agent/users.py): user creation and authentication

## Data Model

The database currently stores:

- Users
- Sessions
- Chat messages
- Workflow runs

This gives the project a clearer backend story than simple in-memory or JSON storage and makes it much more defensible as a resume project.

## Quick Start

### 1. Configure environment

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Set values:

```bash
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-5.4-mini
AUTH_SECRET=replace-with-a-long-random-secret
DATABASE_URL=postgresql+psycopg://ai_agent:ai_agent@localhost:5432/ai_agent
```

If `DATABASE_URL` is not set, the app falls back to SQLite at `data/app.db`.

### 2. Run the backend

```bash
cd /Users/abdullahahmed/python-ai-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
ai-agent-api
```

Backend URLs:

- API: `http://localhost:8000`
- OpenAPI docs: `http://localhost:8000/docs`

### 3. Run the frontend

```bash
cd /Users/abdullahahmed/python-ai-agent/frontend
npm install
npm run dev
```

Frontend URL:

- App: `http://localhost:5173`

Optional frontend environment:

```bash
VITE_API_BASE_URL=http://localhost:8000
```

## Docker Setup

Run the full stack with Postgres:

```bash
cd /Users/abdullahahmed/python-ai-agent
docker compose up --build
```

Services:

- API: `http://localhost:8000`
- Frontend: `http://localhost:4173`
- Postgres: `localhost:5432`

Relevant files:

- [`Dockerfile`](./Dockerfile)
- [`frontend/Dockerfile`](./frontend/Dockerfile)
- [`docker-compose.yml`](./docker-compose.yml)

## API Summary

### Auth

- `POST /auth/register`
- `POST /auth/login`
- `GET /auth/me`

### Sessions

- `GET /sessions`
- `POST /sessions`
- `GET /sessions/{session_id}`

### Agent

- `POST /chat`
- `POST /workflow`
- `GET /workflow/stream?goal=...`

## Testing

Backend tests are in [`tests/test_api.py`](./tests/test_api.py).

Run:

```bash
cd /Users/abdullahahmed/python-ai-agent
source .venv/bin/activate
pytest
```

Current coverage includes:

- registration and login
- authenticated user lookup
- per-user session isolation
- chat persistence
- workflow persistence

## CI/CD

CI is configured in [`ci.yml`](./.github/workflows/ci.yml) and currently:

- installs backend dependencies
- runs backend tests
- installs frontend dependencies
- builds the frontend

Deployment scaffold:

- [`render.yaml`](./render.yaml) for Render

## Resume Value

This project demonstrates:

- full-stack engineering
- AI workflow orchestration
- authenticated user systems
- database-backed persistence
- API design
- frontend state management
- testing and deployment workflows

A concise resume description could be:

> Built a full-stack multi-agent AI workspace with FastAPI, React, SQLAlchemy, JWT authentication, streaming planner/researcher/executor workflows, and PostgreSQL-ready persistence.

## Known Tradeoffs

- The SSE streaming endpoint accepts `access_token` in the query string because browser `EventSource` cannot send custom authorization headers.
- Database schema is created automatically with SQLAlchemy metadata on startup; Alembic migrations are the next recommended upgrade.
- The notes tool still stores note data locally in `data/notes.json`.

## Next Improvements

- Add Alembic migrations
- Add hosted demo URL and screenshots
- Add role-based access control
- Add background job processing for long-running workflows
- Add observability and structured logging

## Sources

- FastAPI JWT auth: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
- SQLAlchemy ORM quick start: https://docs.sqlalchemy.org/en/21/orm/quickstart.html
- OpenAI Agents SDK quickstart: https://openai.github.io/openai-agents-python/quickstart/
- OpenAI Agents SDK docs: https://openai.github.io/openai-agents-python/
