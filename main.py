import datetime as dt
import hashlib
import os
import secrets
import time
from contextlib import asynccontextmanager
from typing import Literal
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator
from sqlalchemy import (
    JSON,
    Column,
    ForeignKey,
    Integer,
    String,
    create_engine,
    select,
    update,
)
from sqlalchemy.orm import Session, declarative_base

from generation import check, generate_asset, interpret, limits, validate
from planning import CHANNELS, answer, recommend

url = (
    os.getenv("DATABASE_URL", "sqlite:///campaign.db")
    .replace("postgres://", "postgresql://")
    .replace("postgresql://", "postgresql+psycopg://")
)
engine = create_engine(url, pool_pre_ping=True)
Base = declarative_base()
ph = PasswordHasher()


class User(Base):
    __tablename__ = "users"
    email = Column(String, primary_key=True)
    password = Column(String, nullable=False)
    role = Column(String, nullable=False)
    blocked_until = Column(Integer, default=0)
    failures = Column(Integer, default=0)


class Token(Base):
    __tablename__ = "sessions"
    key = Column(String, primary_key=True)
    email = Column(ForeignKey("users.email"))
    expires = Column(Integer)


class Plan(Base):
    __tablename__ = "plans"
    id = Column(String, primary_key=True)
    owner = Column(ForeignKey("users.email"))
    revision = Column(Integer)
    data = Column(JSON)


class Audit(Base):
    __tablename__ = "audit"
    plan = Column(ForeignKey("plans.id"), primary_key=True)
    revision = Column(Integer, primary_key=True)
    actor = Column(ForeignKey("users.email"))
    action = Column(String)
    at = Column(String)


class History(Base):
    __tablename__ = "history"
    plan = Column(ForeignKey("plans.id"), primary_key=True)
    revision = Column(Integer, primary_key=True)
    snapshot = Column(JSON, nullable=False)


def upgrade_history(c):
    History.__table__.create(c, checkfirst=True)
    for pid, rev, data in c.execute(select(Plan.id, Plan.revision, Plan.data)).all():
        c.execute(
            History.__table__.insert().values(plan=pid, revision=rev, snapshot=data)
        )
    if c.dialect.name == "postgresql":
        c.exec_driver_sql("""CREATE FUNCTION reject_history_change() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN RAISE EXCEPTION 'Immutable campaign record'; END; $$""")
        for table in ("history", "audit"):
            c.exec_driver_sql(
                f"CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON {table} FOR EACH STATEMENT EXECUTE FUNCTION reject_history_change()"
            )
    else:
        for table in ("history", "audit"):
            for verb in ("UPDATE", "DELETE"):
                c.exec_driver_sql(
                    f"CREATE TRIGGER immutable_{table}_{verb} BEFORE {verb} ON {table} BEGIN SELECT RAISE(ABORT,'Immutable campaign record'); END"
                )
    c.exec_driver_sql("INSERT INTO migrations VALUES (2)")


def migrate():
    with engine.begin() as c:
        if engine.dialect.name == "postgresql":
            c.exec_driver_sql("SELECT pg_advisory_xact_lock(31024)")
        c.exec_driver_sql(
            "CREATE TABLE IF NOT EXISTS migrations (version INTEGER PRIMARY KEY)"
        )
        if not c.exec_driver_sql(
            "SELECT version FROM migrations WHERE version=1"
        ).first():
            Base.metadata.create_all(c)
            c.exec_driver_sql("INSERT INTO migrations VALUES (1)")
        if not c.exec_driver_sql(
            "SELECT version FROM migrations WHERE version=2"
        ).first():
            upgrade_history(c)
        with Session(c) as s:
            for role in ("marketing", "advisor"):
                email = role + "@example.edu"
                password = os.getenv(role.upper() + "_PASSWORD")
                if password and not s.get(User, email):
                    if len(password) < 12:
                        raise RuntimeError("Use 12+ character passwords")
                    s.add(User(email=email, password=ph.hash(password), role=role))
            s.commit()


@asynccontextmanager
async def lifespan(app):
    migrate()
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.exception_handler(RequestValidationError)
async def invalid_body(request: Request, exc: RequestValidationError):
    # Never echo credentials or entire submitted documents in API errors.
    return JSONResponse(
        {"detail": [{"loc": e["loc"], "msg": e["msg"]} for e in exc.errors()]}, 422
    )


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.headers.get("sec-fetch-site") == "cross-site":
        return JSONResponse({"detail": "Cross-site request denied"}, 403)
    if request.method != "GET" and request.headers.get("x-campaign") != "1":
        return JSONResponse({"detail": "Missing X-Campaign header"}, 403)
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdecimal() or len(size) > 6 or int(size) > 65536:
            return JSONResponse({"detail": "Provide a request body under 64 KiB"}, 413)
    r = await call_next(request)
    r.headers["Cache-Control"] = "no-store"
    return r


def db():
    with Session(engine, expire_on_commit=False) as s:
        yield s


def token(request, s):
    return s.get(
        Token, hashlib.sha256(request.cookies.get("session", "").encode()).hexdigest()
    )


@app.get("/api/me")
def me(request: Request, s: Session = Depends(db)):
    t = token(request, s)
    if not t or t.expires <= time.time():
        raise HTTPException(401, "Sign in again.")
    u = s.get(User, t.email)
    return {"email": u.email, "role": u.role}


def marketer(user=Depends(me)):
    if user["role"] != "marketing":
        raise HTTPException(403, "Marketing access required.")
    return user["email"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Login(Input):
    email: str = Field(max_length=120)
    password: str = Field(max_length=256)


@app.post("/api/login")
def login(body: Login, response: Response, s: Session = Depends(db)):
    u = s.scalar(select(User).where(User.email == body.email.lower()).with_for_update())
    if not u or u.blocked_until > time.time():
        raise HTTPException(401, "Invalid credentials or temporarily locked.")
    try:
        ph.verify(u.password, body.password)
    except VerifyMismatchError:
        u.failures += 1
        if u.failures >= 6:
            u.blocked_until = int(time.time()) + 60
            u.failures = 0
        s.commit()
        raise HTTPException(401, "Invalid credentials or temporarily locked.")
    u.failures = 0
    key = secrets.token_hex(32)
    s.add(
        Token(
            key=hashlib.sha256(key.encode()).hexdigest(),
            email=u.email,
            expires=int(time.time()) + 28800,
        )
    )
    s.commit()
    response.set_cookie(
        "session",
        key,
        httponly=True,
        secure=os.getenv("SECURE_COOKIE", "true") == "true",
        samesite="strict",
        max_age=28800,
        path="/api",
    )
    return {"email": u.email, "role": u.role}


@app.post("/api/logout")
def logout(request: Request, response: Response, s: Session = Depends(db)):
    t = token(request, s)
    if t:
        s.delete(t)
        s.commit()
    response.delete_cookie("session", path="/api")


@app.get("/api/health")
def health(s: Session = Depends(db)):
    s.execute(select(User.email).limit(1))
    return {"ok": True}


class Brief(Input):
    event_type: Literal["Webinar", "Open house", "Workshop", "Info session"]
    program: str = Field(max_length=25)
    title: str = Field(max_length=70)
    audience: str = Field(max_length=140)
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    time: str = Field(pattern=r"^[0-2]\d:[0-5]\d$")
    goal: int = Field(gt=0, le=10000000)
    budget: int = Field(gt=0, le=10000000)

    @model_validator(mode="after")
    def valid(self):
        for v in (self.program, self.title, self.audience):
            if not v.strip() or not v.isprintable():
                raise ValueError("Enter readable brief details.")
            check(v)
        if dt.datetime.fromisoformat(self.date + "T" + self.time + "+00:00") <= now():
            raise ValueError("Choose a future UTC date and time.")
        return self


def now():
    return dt.datetime.now(dt.UTC)


def record(s: Session, p: Plan, action: str):
    s.add(History(plan=p.id, revision=p.revision, snapshot=p.data))
    s.add(
        Audit(
            plan=p.id,
            revision=p.revision,
            actor=p.owner,
            action=action,
            at=now().isoformat(),
        )
    )
    s.commit()


def view(s, p):
    return dict(
        id=p.id,
        revision=p.revision,
        **p.data,
        limits=limits,
        audit=list(
            s.scalars(
                select(Audit).where(Audit.plan == p.id).order_by(Audit.revision.desc())
            )
        ),
    )


@app.get("/api/plans")
def plans(owner=Depends(marketer), s: Session = Depends(db)):
    return [view(s, p) for p in s.scalars(select(Plan).where(Plan.owner == owner))]


@app.post("/api/plans")
def create(b: Brief, owner=Depends(marketer), s: Session = Depends(db)):
    rows = recommend(b.model_dump())
    p = Plan(
        id=str(uuid4()),
        revision=1,
        owner=owner,
        data=dict(
            brief=b.model_dump(), channels=rows, status="Draft", assets={}, launch=None
        ),
    )
    s.add(p)
    s.flush()
    record(s, p, "Created brief")
    return view(s, p)


class Allocation(Input):
    selected: StrictBool
    budget: int = Field(ge=0, le=10000000)


class Command(Input):
    revision: int = Field(gt=0)
    action: Literal[
        "save", "approve_plan", "edit", "regenerate", "approve_asset", "launch"
    ]
    allocations: dict[str, Allocation] | None = None
    asset: str = Field(default="", max_length=32)
    content: dict[str, str] | None = None
    confirm: StrictBool = False

    @model_validator(mode="after")
    def coherent(self):
        if self.action != "save" and self.allocations is not None:
            raise ValueError("Only save accepts allocations.")
        if self.action not in ("edit", "regenerate") and self.content is not None:
            raise ValueError("Use edit to change content.")
        if self.asset and self.action not in ("edit", "regenerate", "approve_asset"):
            raise ValueError("Unexpected asset.")
        return self


@app.post("/api/plans/{pid}")
def change(pid: str, c: Command, owner=Depends(marketer), s: Session = Depends(db)):
    p = owned(s, pid, owner)
    d = p.data
    a = c.action

    def require(ok, msg):
        if not ok:
            raise HTTPException(409, msg)

    require(p.revision == c.revision, "Plan changed. Refresh before continuing.")
    require(d["status"] != "Launched", "Already launched.")
    if a.startswith("approve") or a == "launch":
        require(c.confirm, "Explicit confirmation required.")
    rows = d["channels"]
    assets = d["assets"]
    if a == "save":
        require(
            c.allocations and c.allocations.keys() == CHANNELS.keys(),
            "Provide all six allocations.",
        )
        for k, v in c.allocations.items():
            rows[k].update(**v.model_dump(), registrations=v.budget / rows[k]["cost"])
        d.update(status="Draft", assets={}, plan_approval=None)
    elif a == "approve_plan":
        require(d["status"] == "Draft", "Plan already approved.")
        chosen = [k for k, v in rows.items() if v["selected"]]
        require(
            chosen and all(rows[k]["budget"] for k in chosen),
            "Select a funded channel.",
        )
        require(
            sum(rows[k]["budget"] for k in chosen) <= d["brief"]["budget"],
            "Reduce spend to fit the budget.",
        )
        for k in chosen + ["Landing page", "Registration form"]:
            content, source = generate_asset(k, d["brief"])
            assets[k] = dict(content=content, source=source, approved=False, version=1)
        d["plan_approval"] = {
            "revision": c.revision,
            "actor": owner,
            "at": now().isoformat(),
        }
        d["status"] = "Approved"
    else:
        require(d["status"] == "Approved", "Approve the plan first.")
        if a == "launch":
            approval = d.get("plan_approval")
            if approval:
                original = s.get(History, (pid, approval["revision"]))
                require(
                    original
                    and all(
                        original.snapshot[key] == d[key]
                        for key in ("brief", "channels")
                    ),
                    "Reapprove the current allocations.",
                )
            else:
                require(
                    False,
                    "Legacy plan: save the allocations again and reapprove before launch.",
                )
            require(
                set(assets)
                == {k for k in rows if rows[k]["selected"]}
                | {"Landing page", "Registration form"}
                and all(
                    v["approved"] and v.get("approved_version") == v["version"]
                    for v in assets.values()
                ),
                "Approve every asset first.",
            )
            for k, v in assets.items():
                validate(k, v["content"])
            require(
                dt.datetime.fromisoformat(
                    d["brief"]["date"] + "T" + d["brief"]["time"] + "+00:00"
                )
                > now(),
                "Event has expired.",
            )
            d.update(
                status="Launched",
                launch=dict(
                    at=now().isoformat(),
                    campaigns=[k for k in rows if rows[k]["selected"]],
                ),
            )
        else:
            require(c.asset in assets, "Choose an existing asset.")
            v = assets[c.asset]
            if a == "approve_asset":
                validate(c.asset, v["content"])
                require(not v["approved"], "Already approved.")
                v.update(
                    approved=True,
                    approved_version=v["version"],
                    approved_by=owner,
                    approved_at=now().isoformat(),
                )
            else:
                content, source = (
                    (c.content, "Manual")
                    if a == "edit"
                    else generate_asset(c.asset, d["brief"], v["version"])
                )
                validate(c.asset, content)
                v.update(
                    content=content,
                    source=source,
                    approved=False,
                    approved_version=None,
                    approved_by=None,
                    approved_at=None,
                    version=v["version"] + 1,
                )
    result = s.execute(
        update(Plan)
        .where(Plan.id == pid, Plan.owner == owner, Plan.revision == c.revision)
        .values(data=d, revision=c.revision + 1)
        .execution_options(synchronize_session=False)
    )
    require(result.rowcount == 1, "Concurrent change. Refresh first.")
    s.refresh(p)
    record(
        s,
        p,
        a.replace("_", " ").capitalize()
        + (" · " + c.asset if a in ("edit", "regenerate", "approve_asset") else ""),
    )
    return view(s, p)


def owned(s: Session, pid: str, owner: str) -> Plan:
    p = s.scalar(select(Plan).where(Plan.id == pid, Plan.owner == owner))
    if not p:
        raise HTTPException(404, "Plan not found.")
    return p


class Question(Input):
    question: str = Field(min_length=1, max_length=500, pattern=r"\S")
    previous: str = Field(default="", max_length=500)


@app.post("/api/plans/{pid}/assistant")
def assistant(pid: str, q: Question, owner=Depends(marketer), s: Session = Depends(db)):
    p = owned(s, pid, owner)
    return {
        "reply": answer(p.data, interpret(q.question, q.previous), q.previous),
        "revision": p.revision,
    }


@app.get("/api/plans/{pid}/history/{revision}")
def history(pid: str, revision: int, owner=Depends(marketer), s: Session = Depends(db)):
    owned(s, pid, owner)
    row = s.get(History, (pid, revision))
    if not row:
        raise HTTPException(404, "No snapshot for this revision.")
    return row.snapshot
