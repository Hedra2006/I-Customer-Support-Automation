# n8n workflows

Import each JSON in n8n (**Workflows → Import from File**), set env vars
`BACKEND_URL` (e.g. `http://backend:8000` in Docker, `http://localhost:8080` for demo server),
`AGENT_API_TOKEN`, and for workflow 08 add a Telegram credential + `TELEGRAM_ADMIN_CHAT_ID`.
Then activate. Webhook URLs will be `http://localhost:5678/webhook/support/<path>`.

| # | Workflow | Webhook path |
|---|---|---|
| 1 | Incoming Customer Message | `support/incoming` |
| 2 | AI Classification and Sentiment Analysis | `support/classify` |
| 3 | Priority Detection | `support/priority` |
| 4 | Intelligent Ticket Routing | `support/route` |
| 5 | AI Response Drafting | `support/draft` |
| 6 | Human Approval and Notification | `support/approve` |
| 7 | Ticket Status Update | `support/status` |
| 8 | Customer Follow-up | `support/follow-up` |

These are real HTTP integrations with the backend API — not frontend simulations. They were validated as JSON and for node/connection structure by `tests/test_workflows.py`; live execution requires a running n8n instance (Docker Compose provides one).
