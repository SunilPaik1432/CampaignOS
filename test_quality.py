import json

import httpx
import pytest
from sqlalchemy import delete, update
from sqlalchemy.exc import IntegrityError

import generation as g
from planning import recommend
from test_api import brief, cmd, login, m

pytest_plugins = ["test_api"]


@pytest.mark.parametrize(
    "value",
    [
        "Ｇｕａｒａｎｔｅｅ",
        "Guar\u200banteed",
        "Guärantéed",
        "G.u.a.r.a.n.t.e.e.d",
        "100 ％ admission",
        "<script>alert(1)</script>",
        "Guаranteed admission",
        "Everyone is accepted",
        "You’ll get admitted",
    ],
)
def test_normalization(value):
    with pytest.raises(m.HTTPException):
        g.check(value)


@pytest.mark.parametrize("event", ["Webinar", "Workshop", "Open house", "Info session"])
@pytest.mark.parametrize("budget", [1, 7, 1009, 10000000])
def test_exact_apportionment(event, budget):
    rows = recommend(
        dict(brief, event_type=event, budget=budget, program="Art", audience="Families")
    )
    assert sum(v["recommended"] for v in rows.values()) == budget
    assert not rows["LinkedIn"]["selected"]
    assert any(v["selected"] for v in rows.values())


def test_event_mix():
    assert (
        len(
            {
                recommend(dict(brief, event_type=e))["Meta"]["budget"]
                for e in ("Webinar", "Open house", "Workshop")
            }
        )
        == 3
    )
    assert (
        recommend(dict(brief, program="Art", audience="Applicants"))["LinkedIn"][
            "budget"
        ]
        == 800
    )


@pytest.fixture
def provider(monkeypatch):
    for name, val in {
        "LLM_URL": "https://example.invalid",
        "LLM_KEY": "fixture",
        "LLM_MODEL": "demo",
    }.items():
        monkeypatch.setenv(name, val)

    def respond(payload):
        def post(url, **opts):
            assert opts["json"]["model"] == "demo"
            assert opts["headers"]["Authorization"] == "Bearer fixture"
            if payload is None:
                raise httpx.ConnectError("offline")
            return httpx.Response(
                200,
                request=httpx.Request("POST", url),
                json={"choices": [{"message": {"content": json.dumps(payload)}}]},
            )

        monkeypatch.setattr(g.httpx, "post", post)

    return respond


def test_model(provider):
    provider({"Description": "Explore programs", "Headline": "Meet our team"})
    data, source = g.generate_asset("Google Search", brief)
    assert source == "LLM" and list(data) == ["Headline", "Description"]
    assert g.generate_asset("Registration form", brief)[1] == "Offline"
    provider({"Headline": "X" * 31, "Description": "Join us"})
    with pytest.raises(m.HTTPException):
        g.generate_asset("Google Search", brief)


def test_fallback(provider):
    provider(None)
    assert g.generate_asset("Meta", brief) == (
        g.Templates().generate("Meta", brief, 0),
        "Offline fallback",
    )
    assert g.interpret("question", "") == "question"


def test_model_no_actions(provider, c, plan):
    provider({"intent": "comparison", "channels": ["LinkedIn", "launch", "Meta"]})
    path = f"/api/plans/{plan['id']}/assistant"
    r = c.post(
        path, json={"question": "Compare professional and social at $500"}
    ).json()
    assert "10.00" in r["reply"] and "25.00" in r["reply"]
    provider({"intent": "readiness", "action": "approve_plan"})
    assert (
        "cannot approve" in c.post(path, json={"question": "publish"}).json()["reply"]
    )
    assert c.post(path, json={"question": "ok", "confirm": True}).status_code == 422
    assert c.get("/api/plans").json()[0]["status"] in ("Draft", "Approved", "Launched")
    assert c.get(path.replace("assistant", "history/2")).status_code == 404


def test_assistant_context(c, ready):
    def ask(q, previous=""):
        return c.post(
            "/api/plans/" + ready["id"] + "/assistant",
            json={"question": q, "previous": previous},
        ).json()["reply"]

    assert "Gap" in ask("budget?")
    assert "Meta" in ask("and $400?", "Meta")
    assert "All assets approved" in ask("ready?")
    cmd(c, ready, "launch", confirm=True)
    assert "Already simulated" in ask("launch")


def test_assistant_pending(c, approved):
    assert (
        "Review and approve"
        in c.post(
            "/api/plans/" + approved["id"] + "/assistant", json={"question": "next"}
        ).json()["reply"]
    )


@pytest.mark.parametrize("table", [m.Audit, m.History])
@pytest.mark.parametrize("op", [delete, update])
def test_immutable(c, plan, table, op):
    with m.Session(m.engine) as s, pytest.raises(IntegrityError):
        query = op(table).where(table.plan == plan["id"])
        s.execute(query if op == delete else query.values(revision=100))


def test_snapshot(c, ready):
    path = "/api/plans/" + ready["id"] + "/history/"
    assert c.get(path + "1").json()["status"] == "Draft"
    prior = ready["revision"]
    cmd(c, ready, "launch", confirm=True)
    assert c.get(path + str(prior)).json()["launch"] is None
    assert c.get(path + str(prior + 1)).json()["launch"] == ready["launch"]


def test_api_boundaries(c, plan):
    path = "/api/plans/" + plan["id"]
    assert c.get("/api/health").is_success
    assert (
        c.post(path, headers={"sec-fetch-site": "cross-site"}, json={}).status_code
        == 403
    )
    assert c.post(path, content="{" * 66000).status_code == 413
    assert c.post(path, content="{").status_code == 422
    for extra in [
        {"confirm": "true"},
        {"asset": "Meta"},
        {"content": {}},
        {"allocations": {}},
        {"revision": True},
    ]:
        assert (
            c.post(
                path, json={"action": "approve_plan", "revision": 1, **extra}
            ).status_code
            == 422
        )
    assert c.get("/api/plans/missing/history/1").status_code == 404
    assert (
        c.post("/api/plans/missing/assistant", json={"question": "next"}).status_code
        == 404
    )
    login(c, "advisor")
    for status in (403, 401):
        assert c.get(path + "/history/1").status_code == status
        assert (
            c.post(path + "/assistant", json={"question": "next"}).status_code == status
        )
        c.post("/api/logout")


def test_bad_login(c):
    assert (
        c.post(
            "/api/login", json={"email": "nobody@example.edu", "password": "x"}
        ).status_code
        == 401
    )
    assert (
        c.post(
            "/api/login", json={"email": "marketing@example.edu", "password": "x"}
        ).status_code
        == 401
    )
    assert login(c).is_success
