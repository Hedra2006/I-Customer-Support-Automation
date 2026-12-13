# API

Auth: `Authorization: Bearer demo-admin-token` (admin) or `demo-agent-token` (agent) in demo;
set `ADMIN_API_TOKEN`/`AGENT_API_TOKEN` in production.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | – | health/demo flag |
| POST | `/api/messages` | – | web form intake → classify, route, draft |
| POST | `/api/webhooks/email` | – | email intake |
| POST | `/api/webhooks/telegram` | – | Telegram Bot API update intake |
| POST | `/api/webhooks/n8n/{workflow}` | – | n8n intake |
| GET | `/api/tickets?q=&status=&category=&priority=&department=` | agent | search/filter |
| GET | `/api/tickets/{id}` | agent | detail + messages + AI analysis |
| PATCH | `/api/tickets/{id}` | agent | status / department / assignment |
| POST | `/api/tickets/{id}/approve-reply` | agent | human-approve (optionally edit) AI draft and send |
| GET | `/api/analytics` | agent | totals, by category/priority/sentiment/department, avg resolution, automation stats |
| GET/POST | `/api/kb` | – / supervisor | knowledge base |

Example:
```bash
curl -X POST localhost:8080/api/messages -H 'Content-Type: application/json' \
 -d '{"name":"Sara","email":"sara@example.com","message":"I was charged twice, invoice #ORD1234"}'
```
