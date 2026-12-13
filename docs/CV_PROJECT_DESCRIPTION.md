# CV project description

**AI-Powered Customer Support Automation Platform** — React/TypeScript, FastAPI, PostgreSQL, n8n, Docker

Built a full-stack support automation system that ingests customer messages via web form,
email and Telegram webhooks; classifies intent/category, sentiment, priority and language
(English/Arabic) with structured-JSON LLM output (plus a deterministic demo engine);
routes tickets to departments; retrieves knowledge-base articles to draft replies that
require human approval before sending; and provides a React analytics dashboard
(search/filtering, AI summaries, approval workflow, department/category/sentiment reporting).
Delivered 8 importable n8n automation workflows, a normalized PostgreSQL schema with audit
logs and idempotency protection, role-based API access, Docker Compose deployment, and a
16-test automated suite covering AI validation, API flows, dedupe, auth, webhooks and workflow structure.
