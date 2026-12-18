# ticket_app/main.py
# Entry point of the API. uvicorn loads `app` from here
# (Dockerfile CMD: "uvicorn ticket_app.main:app ...").

from contextlib import asynccontextmanager
# ↑ Turns a generator function (one with `yield`) into a context manager.
#   FastAPI uses that shape for "lifespan": code before yield = startup,
#   code after yield = shutdown. Same yield idea as get_session and fixtures.

from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from strawberry.fastapi import GraphQLRouter   # Strawberry's FastAPI integration

from ticket_app import auth_routes, routes

# Importing orm_models RUNS the `class User(Base)` / `class Ticket(Base)`
# definitions, which register both tables in Base.metadata (SQLAlchemy's
# catalog of tables). Without this import the catalog is empty and
# create_all() would silently create NOTHING.
# `noqa: F401` tells ruff "imported but unused" is intentional here.
from ticket_app import orm_models  # noqa: F401

# Base   → owns the table catalog (Base.metadata)
# engine → connection manager for the database in DATABASE_URL
#          (locally: localhost:5432/tickets; in Docker Compose: db:5432/tickets)
from ticket_app.database import Base, engine
from ticket_app.dependencies import get_session
from ticket_app.graphql_schema import schema    # the GraphQL schema (graphql_schema.py)
from ticket_app.dependencies import get_session, get_service, get_optional_user
from ticket_app.service import TicketService  

# ─────────────────────────────────────────────────────────────
# Lifespan: code that runs ONCE when the app starts / stops
# ─────────────────────────────────────────────────────────────
# Why: a fresh database (new machine, or after `docker compose down -v`)
# has NO tables, so every request failed with
# `relation "users" does not exist` until create_tables.py was run by hand.
# Creating missing tables at startup removes that manual step.
#
# Safe to run on every start: create_all() only creates tables that don't
# exist yet. Existing tables and their data are left untouched (idempotent).
#
# Note: tests also trigger this (with TestClient(app) runs the lifespan),
# so it touches the app's engine (local `tickets` DB). Harmless, because
# it's idempotent.
#
# Real projects usually replace this with migrations (e.g. Alembic), which
# can also ALTER existing tables. create_all() can't change existing ones.
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────
    # Same call as create_tables.py and the db_session fixture, but with the
    # APP's engine → creates users/tickets in whatever DATABASE_URL points to.
    Base.metadata.create_all(engine)
    yield
    # ── Shutdown ─────────────────────────────────────────────
    # Nothing to clean up. (Here you'd close pools, flush logs, etc.)


# lifespan must be defined ABOVE this line: the app needs it at creation time.
app = FastAPI(lifespan=lifespan)

# ─────────────────────────────────────────────────────────────
# REST routes: /tickets (routes.py) and /auth (auth_routes.py)
# ─────────────────────────────────────────────────────────────
app.include_router(routes.router)
app.include_router(auth_routes.router)

# ─────────────────────────────────────────────────────────────
# GraphQL endpoint: /graphql
# ─────────────────────────────────────────────────────────────
# Gives every GraphQL request a TicketService (same one REST uses).
# Resolvers read it as info.context["service"].
async def get_graphql_context(service: TicketService = Depends(get_service), user: dict | None = Depends(get_optional_user)) -> dict:
    return {"service": service, "user":user}

graphql_app = GraphQLRouter(schema, context_getter=get_graphql_context)
app.include_router(graphql_app, prefix="/graphql")


# ─────────────────────────────────────────────────────────────
# Health check: proves the API can reach the database
# ─────────────────────────────────────────────────────────────
# Used as a quick smoke test (curl, test_e2e.py). In Docker it confirms the
# api container can talk to the db container over the Compose network.
@app.get("/health/db")
def db_health(session: Session = Depends(get_session)):
    session.execute(text("SELECT 1"))   # the cheapest possible query
    return {"database": "ok"}