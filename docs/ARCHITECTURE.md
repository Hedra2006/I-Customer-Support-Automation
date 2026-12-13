# Architecture

```mermaid
flowchart TD
  Channels[Web / Email / Telegram / n8n] --> Service[service.py — single business-logic layer]
  Service --> AI[ai_engine.py]
  Service --> DB[(PostgreSQL prod / SQLite demo)]
  Service --> Notify[notifications + audit log]
  FastAPI[app/main.py] --> Service
  Demo[app/demo_server.py stdlib] --> Service
  React[frontend React+TS] --> FastAPI
```

Key decision: FastAPI and the zero-dependency demo server share `service.py`,
so the demo exercises the real classification/routing/approval logic, not a mock.
AI drafts are stored with `approved=0`; only `approve_draft()` creates a sent agent message.
Duplicate submissions are prevented by a SHA-256 idempotency key + unique external_id.
