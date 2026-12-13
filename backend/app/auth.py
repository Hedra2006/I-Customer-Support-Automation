import os
ROLES={"admin":3,"supervisor":2,"agent":1}
def authenticate(headers:dict):
    """Demo tokens + env-configured token. Replace with JWT/OIDC in production (docs/SECURITY.md)."""
    token=(headers.get("authorization","").removeprefix("Bearer ").strip()
           or headers.get("x-api-key",""))
    tokens={os.getenv("ADMIN_API_TOKEN","demo-admin-token"):"admin",
            os.getenv("AGENT_API_TOKEN","demo-agent-token"):"agent"}
    role=tokens.get(token)
    return {"role":role,"actor":role} if role else None
def require(headers,minimum="agent"):
    user=authenticate(headers)
    if not user or ROLES[user["role"]]<ROLES[minimum]:
        raise PermissionError("unauthorized: valid agent/admin token required")
    return user
