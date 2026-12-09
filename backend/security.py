import time
from collections import defaultdict, deque
from typing import Dict, Any, Optional, Tuple
import httpx
import jwt
from fastapi import Header, HTTPException, Request, status

from config import settings

ROLE_HIERARCHY = {
    "viewer": 1,
    "member": 2,
    "admin": 3,
    "owner": 4,
}


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, deque] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.time()
        bucket = self._hits[key]
        while bucket and (now - bucket[0]) > self.window_seconds:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please retry after a short pause.",
            )
        bucket.append(now)


rate_limiter = SlidingWindowRateLimiter(max_requests=settings.RATE_LIMIT_PER_MINUTE, window_seconds=60)


async def enforce_rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    rate_limiter.check(client_ip)


async def verify_supabase_token(token: str) -> Dict[str, Any]:
    # 1. Local HS256 JWT verification if SUPABASE_JWT_SECRET is set
    if settings.SUPABASE_JWT_SECRET:
        try:
            payload = jwt.decode(
                token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=["HS256"],
                audience="authenticated",
            )
            return {
                "id": payload["sub"],
                "email": payload.get("email", ""),
                "full_name": (payload.get("user_metadata") or {}).get("full_name", ""),
                "auth_mode": "supabase_jwt",
            }
        except jwt.PyJWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired authentication token.",
            ) from exc

    # 2. Fallback to Supabase Auth /auth/v1/user verification
    if settings.SUPABASE_URL and settings.SUPABASE_ANON_KEY:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                f"{settings.SUPABASE_URL}/auth/v1/user",
                headers={
                    "Authorization": f"Bearer {token}",
                    "apikey": settings.SUPABASE_ANON_KEY,
                },
            )
        if resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired Supabase session.",
            )
        user_data = resp.json()
        return {
            "id": user_data["id"],
            "email": user_data.get("email", ""),
            "full_name": (user_data.get("user_metadata") or {}).get("full_name", ""),
            "auth_mode": "supabase_auth",
        }

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication provider is not configured.",
    )


async def get_current_user(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    if settings.supabase_configured:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required. Provide a valid Bearer token.",
            )
        token = authorization.split(" ", 1)[1].strip()
        if not token or token == "local-demo-token":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Valid Supabase session token required.",
            )
        return await verify_supabase_token(token)

    # Local demo mode (only when Supabase is NOT configured)
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1].strip()
        if token != "local-demo-token":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token in local demo mode.",
            )
    return {
        "id": "demo-owner-1",
        "email": "founder@greencompute.dev",
        "full_name": "Alex Rivera (Local Demo)",
        "auth_mode": "local_demo",
    }


def check_role_permission(user_role: Optional[str], minimum_role: str) -> None:
    if not user_role or ROLE_HIERARCHY.get(user_role, 0) < ROLE_HIERARCHY.get(minimum_role, 99):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Insufficient permissions. Requires '{minimum_role}' role or higher.",
        )
