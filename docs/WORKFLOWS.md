# Automation workflows (n8n)

See `n8n-workflows/README.md` for import steps. Each workflow is
Webhook → Normalize payload → backend REST call(s) → Respond to Webhook,
so automation runs through real APIs with dedupe, auth and audit logging.
Workflow 03 adds an IF node for Critical tickets; 08 adds a Telegram follow-up alert
(requires a Telegram credential in n8n before activation).
