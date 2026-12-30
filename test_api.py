import os
import tempfile
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

tmp = tempfile.TemporaryDirectory()
os.environ.update(
    DATABASE_URL="sqlite:///" + tmp.name + "/tests.db",
    MARKETING_PASSWORD="Marketing-Test-42",
    ADVISOR_PASSWORD="Advisor-Test-42",
    SECURE_COOKIE="false",
    LLM_URL="",
)
import main as m  # noqa: E402
from generation import check, generate, limits, validate  # noqa: E402

brief = dict(
    title="Graduate evening",
    program="Online MBA",
    event_type="Webinar",
    date="2099-01-14",
    time="12:30",
    goal=220,
    budget=4000,
    audience="Working adults",
)


def login(c, role="marketing"):
    return c.post(
        "/api/login",
        json=dict(
            email=role + "@example.edu", password=os.environ[role.upper() + "_PASSWORD"]
        ),
    )


@pytest.fixture
def c():
    with TestClient(m.app, headers={"X-Campaign": "1"}) as client:
        assert login(client).is_success
        yield client


@pytest.fixture
def plan(c):
    return c.post("/api/plans", json=brief).json()


def cmd(c, p, a, status=200, **kw):
    r = c.post(
        "/api/plans/" + p["id"], json=dict(revision=p["revision"], action=a, **kw)
    )
    assert r.status_code == status, r.text
    if status == 200:
        p.update(r.json())


@pytest.fixture
def approved(c, plan):
    cmd(c, plan, "approve_plan", confirm=True)
    return plan


@pytest.fixture
def ready(c, approved):
    for k in approved["assets"]:
        cmd(c, approved, "approve_asset", confirm=True, asset=k)
    return approved


@pytest.mark.parametrize("k", limits)
def test_templates(k):
    b = dict(brief, program="A" * 25, title="B" * 70, event_type="Info session")
    assert generate(k, b) == generate(k, b)
    assert generate(k, b) != generate(k, b, 1)


@pytest.mark.parametrize(
    "kind,field,n",
    [
        ("Google Search", "Headline", 30),
        ("Google Search", "Description", 90),
        ("Retargeting", "Reminder", 90),
    ],
)
def test_boundary(kind, field, n):
    d = generate(kind, brief)
    d[field] = "a" * n
    validate(kind, d)
    with pytest.raises(m.HTTPException):
        validate(kind, {**d, field: "a" * (n + 1)})


@pytest.mark.parametrize(
    "program",
    [
        "Business Administration",
        "A" * 30,
        "Master of Science in Computer Science",
        "Z" * 70,
    ],
)
def test_complete_program(program):
    b = m.Brief(**dict(brief, program=program, event_type="Info session")).model_dump()
    for kind in (
        "Meta",
        "LinkedIn",
        "Google Search",
        "Retargeting",
        "Organic",
        "Email",
        "Landing page",
    ):
        content = generate(kind, b)
        assert program in " ".join(content.values())
        if "Headline" in content and len(program) <= limits[kind]["Headline"]:
            assert program in content["Headline"]


def test_reminder_api(c, approved):
    fields = {"Headline": "Come back", "Reminder": "r" * 90}
    cmd(c, approved, "edit", asset="Retargeting", content=fields)
    cmd(
        c,
        approved,
        "edit",
        422,
        asset="Retargeting",
        content={**fields, "Reminder": "r" * 91},
    )


@pytest.mark.parametrize(
    "text",
    [
        "Guaranteed admission",
        "We guarantee jobs",
        "YOU WILL get accepted",
        "100% placement",
        "Assured results",
        "Admission is certain",
        "We promise success",
        "Employment guaranteed",
    ],
)
def test_claims(text):
    with pytest.raises(m.HTTPException):
        check(text)


@pytest.mark.parametrize(
    "key,value",
    [
        ("title", " "),
        ("goal", 0),
        ("budget", True),
        ("budget", -1),
        ("date", "2020-01-01"),
        ("date", "2099-02-30"),
        ("time", "25:00"),
        ("audience", ""),
        ("program", ""),
        ("event_type", "Unknown"),
        ("owner", "x"),
    ],
)
def test_brief(c, key, value):
    assert c.post("/api/plans", json={**brief, key: value}).status_code == 422


def test_advisor(c, plan):
    assert login(c, "advisor").is_success
    assert c.get("/api/plans").status_code == 403
    assert c.post("/api/plans", json=brief).status_code == 403
    cmd(c, plan, "approve_plan", 403, confirm=True)


def test_logout(c):
    c.post("/api/logout")
    assert c.get("/api/plans").status_code == 401


def test_csrf(c):
    assert c.post("/api/logout", headers={"X-Campaign": "0"}).status_code == 403


def test_owner(c, plan):
    with m.Session(m.engine) as s:
        s.get(m.Plan, plan["id"]).owner = "advisor@example.edu"
        s.commit()
    cmd(c, plan, "approve_plan", 404, confirm=True)


def test_budget(c, plan):
    rows = plan["channels"]
    assert len(rows) == 6 and sum(v["budget"] for v in rows.values()) == 4000
    assert rows["Meta"]["registrations"] == 60
    cmd(
        c, plan, "save", allocations={k: dict(selected=True, budget=1001) for k in rows}
    )
    assert plan["channels"]["Meta"]["registrations"] == 50.05
    cmd(c, plan, "approve_plan", 409, confirm=True)


@pytest.mark.parametrize("action", ["approve_asset", "launch", "edit", "regenerate"])
def test_draft(c, plan, action):
    cmd(c, plan, action, 409, confirm=True)


def test_confirm(c, plan):
    cmd(c, plan, "approve_plan", 409)


def test_incomplete(c, approved):
    cmd(c, approved, "launch", 409, confirm=True)
    cmd(c, approved, "approve_asset", 409, asset="Meta")


def test_consent(c, approved):
    k = "Registration form"
    d = approved["assets"][k]["content"].copy()
    del d["Email consent"]
    cmd(c, approved, "edit", 422, asset=k, content=d)
    cmd(c, approved, "edit", 422, asset=k, content={**d, "Email consent": "Yes"})


@pytest.mark.parametrize("a", ["edit", "regenerate"])
def test_invalidated(c, ready, a):
    stale = ready.copy()
    cmd(
        c,
        ready,
        a,
        asset="Meta",
        content=dict(Headline="Welcome", **{"Primary text": "Join us"}),
    )
    assert not ready["assets"]["Meta"]["approved"]
    for p in (ready, stale):
        cmd(c, p, "launch", 409, confirm=True)


def test_replan(c, ready):
    cmd(
        c,
        ready,
        "save",
        allocations={k: dict(selected=False, budget=0) for k in ready["channels"]},
    )
    assert not ready["assets"]
    cmd(c, ready, "approve_plan", 409, confirm=True)


def test_launch(c, ready):
    cmd(c, ready, "launch", 409)
    cmd(c, ready, "launch", confirm=True)
    cmd(c, ready, "launch", 409, confirm=True)
    cmd(c, ready, "regenerate", 409, asset="Meta")
    m.engine.dispose()
    p = next(p for p in c.get("/api/plans").json() if p["id"] == ready["id"])
    assert p["launch"]["at"] and p["audit"][0]["actor"] == "marketing@example.edu"
    assert len(p["audit"]) == p["revision"]


def test_race(c, ready):
    def launch(_):
        return c.post(
            "/api/plans/" + ready["id"],
            json=dict(action="launch", confirm=True, revision=ready["revision"]),
        ).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(launch, range(2))) == [200, 409]


@pytest.fixture(scope="session", autouse=True)
def cleanup():
    yield
    m.engine.dispose()
    tmp.cleanup()


def test_password_not_reflected(c):
    raw = "sensitive" * 30
    r = c.post("/api/login", json={"email": "advisor@example.edu", "password": raw})
    assert r.status_code == 422 and raw not in r.text


@pytest.mark.parametrize("headline", ["Guaranteed admission", "X" * 31])
def test_direct_edit_rejected(c, approved, headline):
    cmd(
        c,
        approved,
        "edit",
        422,
        asset="Google Search",
        content={"Headline": headline, "Description": "Learn more"},
    )


def test_invalid_model_does_not_commit(c, plan, monkeypatch):
    from generation import Model

    monkeypatch.setenv("LLM_URL", "https://example.invalid")
    monkeypatch.setattr(
        Model,
        "generate",
        lambda *args: {"Headline": "Guaranteed admission", "Primary text": "Welcome"},
    )
    cmd(c, plan, "approve_plan", 422, confirm=True)
    saved = next(p for p in c.get("/api/plans").json() if p["id"] == plan["id"])
    assert saved["status"] == "Draft" and not saved["assets"] and saved["revision"] == 1
