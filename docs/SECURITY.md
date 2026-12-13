# Security & reliability

- Secrets only via environment variables; `.env` is git-ignored; `.env.example` has placeholders.
- Role-based tokens: agent < supervisor < admin (KB writes need supervisor+).
  Production: replace demo tokens with JWT/OIDC and hashed agent passwords (schema already stores `password_hash`).
- Input validation (required fields, email format, length caps, enum checks) → 422 on bad input.
- Idempotency key + unique `external_id` prevent duplicate ticket processing.
- AI replies always require human approval; sensitive categories are flagged `sensitive`.
- KB-grounded drafting: no matching article → no invented policy.
- Audit log rows for ticket creation, updates and reply approval; notifications are logged with status.
- CORS restricted to the local frontend origin in the FastAPI app; tighten for your domain.
