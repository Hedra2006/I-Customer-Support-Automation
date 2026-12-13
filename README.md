# AI-Powered Customer Support Automation System

A complete, working customer-support automation platform: it receives messages
(web form, email webhook, Telegram bot webhook), classifies intent/category,
analyses sentiment, detects priority, routes to the right department, retrieves
knowledge-base articles, and drafts a reply that **a human must approve before
it is sent** — especially for refunds, billing disputes and complaints.

![Dashboard](screenshots/dashboard.svg)

## Verified in this build (2026-12-13)
- **16/16 tests pass** (`python3 -m unittest discover -s tests -v`) — see `docs/TEST_RESULTS.md`.
- **FastAPI app verified** with TestClient: `/health`, ticket creation (Billing → Billing Team), analytics.
- **React + TypeScript + Tailwind frontend builds** (`npm run build`: 33 modules, dist generated).
- **Zero-dependency demo server verified**: seeded tickets, analytics, Critical/Frustrated routing.
- **8 n8n workflows** exported as JSON and structurally validated by tests.
- Live LLM / Telegram / SMTP / PostgreSQL paths are implemented but **not claimed live-tested**
  without credentials — demo mode is clearly separated (below).

## Quick start — demo mode (no credentials, no installs)
```bash
./scripts/run_demo.sh 8080
# open http://localhost:8080   (dashboard token: demo-admin-token)
./scripts/run_tests.sh
```
Demo mode uses a deterministic AI engine + SQLite mirror of the PostgreSQL schema,
seeded with 5 realistic tickets (billing, technical, refund/frustrated, positive, Arabic account issue).

## Full stack (Docker)
```bash
cp .env.example .env   # edit secrets
docker compose up --build
# Frontend http://localhost:5173 · Backend http://localhost:8000/docs
# n8n http://localhost:5678 · PostgreSQL :5432
```
Import `n8n-workflows/*.json` into n8n, set `BACKEND_URL`/`AGENT_API_TOKEN`, activate.

## Local development
```bash
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload          # FastAPI on :8000
cd ../frontend && npm install && npm run dev     # React on :5173
```

## Architecture
```mermaid
flowchart LR
  Web[Web form] --> API[FastAPI / demo server]
  Email[Email webhook] --> API
  TG[Telegram bot webhook] --> API
  N8N[n8n workflows] <-->|webhooks + REST| API
  API --> AI[AI engine: intent · category · sentiment · priority · entities]
  AI --> KB[Knowledge base retrieval]
  AI --> DB[(PostgreSQL / SQLite demo)]
  KB --> Draft[AI draft reply]
  Draft --> Human{Human approval}
  Human -->|approve/edit| Send[Email / Telegram notification]
  API --> Dash[React dashboard + analytics]
```

## Features
- **Classification** into Billing, Technical Support, Account Issues, Refund Requests,
  General Inquiries, Complaints — structured JSON, language detection (EN/AR), entity extraction.
- **Sentiment**: Positive / Neutral / Negative / Frustrated + escalation risk.
- **Priority**: Low / Medium / High / Critical from urgency, sentiment, keywords, category.
- **Routing**: Billing/Refund → Billing Team, Technical → Technical Support,
  Account → Account Team, Complaints → Human Supervisor.
- **KB-grounded drafts**: never invents policy; no KB match → draft asks a human to confirm.
- **Dashboard**: stats, search/filter, priority & sentiment badges, AI summary,
  conversation history, approve/edit reply, status & assignment management, analytics.
- **Reliability**: idempotency-key dedupe, input validation, role tokens (agent/supervisor/admin),
  audit logs, notification log, env-var secrets, `.gitignore` for `.env`.

## Repository structure
```
frontend/        React + TypeScript + Tailwind (Vite)
backend/         FastAPI app + shared service layer + zero-dep demo server
n8n-workflows/   8 importable workflow JSON files
database/        PostgreSQL schema.sql + seed.sql
tests/           unittest/pytest suite (AI, API, DB schema, workflows, e2e flow)
docs/            architecture, API, workflows, security, walkthrough, CV text, test results
screenshots/     dashboard visual
docker-compose.yml · .env.example · .gitignore
```

## Demo vs live
| Capability | Demo (verified) | Live (needs credentials) |
|---|---|---|
| AI classification | Rule-based engine, EN/AR | Set `DEMO_MODE=false` + `OPENAI_API_KEY` (OpenAI-compatible, validated JSON, demo fallback) |
| Database | SQLite mirror + seed | PostgreSQL via Docker + `schema.sql` |
| Telegram | Webhook intake tested; outbound queued/logged | `TELEGRAM_BOT_TOKEN` + chat id → real send |
| Email | Webhook intake; outbound queued/logged | Configure SMTP provider |
| n8n | JSON validated | Import + activate in running n8n |

Docs: [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) ·
[Workflows](docs/WORKFLOWS.md) · [Demo walkthrough](docs/DEMO_WALKTHROUGH.md) ·
[Security](docs/SECURITY.md) · [CV project description](docs/CV_PROJECT_DESCRIPTION.md)
