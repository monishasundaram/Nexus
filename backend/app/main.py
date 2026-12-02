import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import config
from .security import (SECURITY_HEADERS, BodyLimitMiddleware, HostCheckMiddleware, RateLimitMiddleware,
                       SecurityHeadersMiddleware)
from .api import (analyses, comparisons, dashboard, environments, explanations, graph, health, reports, scenarios,
                  simulations)

app = FastAPI(title="NEXUS API", version="0.1.0")

log = logging.getLogger("nexus")

# Added last = outermost. Order outside in: host check, security headers, CORS, body limit, rate limit.
app.add_middleware(RateLimitMiddleware)
app.add_middleware(BodyLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Content-Type"],
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(HostCheckMiddleware)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    """Never show a traceback or internal detail to the client; the full error goes to the server log."""
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    headers = {k.decode(): v.decode() for k, v in SECURITY_HEADERS.items()} | {"cache-control": "no-store"}
    return JSONResponse({"detail": "Internal server error."}, status_code=500, headers=headers)  # outside the middleware, so add headers here


app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(dashboard.router, prefix="/api", tags=["dashboard"])
app.include_router(environments.router, prefix="/api", tags=["environments"])
app.include_router(graph.router, prefix="/api", tags=["graph"])
app.include_router(scenarios.router, prefix="/api", tags=["scenarios"])
app.include_router(simulations.router, prefix="/api", tags=["simulations"])
app.include_router(comparisons.router, prefix="/api", tags=["comparisons"])
app.include_router(analyses.router, prefix="/api", tags=["analyses"])
app.include_router(reports.router, prefix="/api", tags=["reports"])
app.include_router(explanations.router, prefix="/api", tags=["explanations"])

@app.get("/", include_in_schema=False)
def root():
    return {"name": "NEXUS API", "docs": "/docs", "health": "/api/health"}