# Test results (actual run, 2026-12-13)

```
$ python3 -m unittest discover -s tests -v
Ran 16 tests in 0.676s
OK
```
Covered: AI classification (billing/refund/technical/account-Arabic/positive),
AI output validation, KB grounding / no-invented-policy, seeded analytics,
create→dedupe→approve flow, auth 401, validation 422, Telegram webhook,
status update + search, 8 n8n workflow JSON structure, DB schema tables, no committed secrets.

FastAPI verification (venv, TestClient): `/health` ok; POST billing message → 201,
category=Billing, department=Billing Team; analytics returned ticket total.

Frontend verification: `npm install && npm run build` → tsc + Vite build succeeded
(33 modules; dist JS 148.68 kB / gzip 47.74 kB) after fixing TS lib/vite-env types.

Demo server verification: `/health` ok; analytics over 5 seeded tickets;
URGENT crash message → Technical Support / Critical / Frustrated, draft requires approval.

Not live-tested (no credentials provided): real LLM API, Telegram outbound send,
SMTP send, PostgreSQL/n8n runtime via Docker. Code paths exist and are documented;
demo fallbacks are explicit rather than faked as 'sent'.
