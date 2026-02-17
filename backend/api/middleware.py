"""API middleware."""
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import time
import logging
from collections import defaultdict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Logging middleware for API requests."""
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Don't log IP addresses for privacy
        logger.info(f"{request.method} {request.url.path}")
        
        response = await call_next(request)
        
        process_time = time.time() - start_time
        logger.info(f"{request.method} {request.url.path} - {response.status_code} - {process_time:.3f}s")
        
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware."""
    
    def __init__(self, app, requests_per_minute: int = 60):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.requests = defaultdict(list)
    
    async def dispatch(self, request: Request, call_next):
        # Get client identifier (use path for webhooks, or a header if available)
        # For webhooks, we'll use a different approach
        if "/webhooks/" in str(request.url.path):
            # Webhooks are rate limited by IP (but we don't log IPs)
            # Use a simple per-path rate limit
            client_id = request.url.path
        else:
            # For other endpoints, use authorization header if available
            auth_header = request.headers.get("authorization", "")
            if auth_header:
                client_id = auth_header[:20]  # Use part of token
            else:
                client_id = request.url.path
        
        now = datetime.utcnow()
        minute_ago = now - timedelta(minutes=1)
        
        # Clean old requests
        if client_id in self.requests:
            self.requests[client_id] = [
                req_time for req_time in self.requests[client_id]
                if req_time > minute_ago
            ]
        
        # Check rate limit
        if len(self.requests[client_id]) >= self.requests_per_minute:
            logger.warning(f"Rate limit exceeded for {client_id}")
            return Response(
                content="Rate limit exceeded",
                status_code=429,
                headers={"Retry-After": "60"},
            )
        
        # Add current request
        self.requests[client_id].append(now)
        
        response = await call_next(request)
        return response
