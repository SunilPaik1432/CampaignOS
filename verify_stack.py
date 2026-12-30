"""Verify the disposable local PostgreSQL deployment through the same-origin proxy."""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import httpx


def verify():
    port = int(os.getenv("CAMPAIGN_PORT", "3176"))
    with httpx.Client(
        base_url=f"http://127.0.0.1:{port}/api/",
        timeout=30,
        headers={"X-Campaign": "1"},
    ) as client:

        def login(role: str):
            password = os.getenv(
                role.upper() + "_PASSWORD", role.capitalize() + "-Test-42"
            )
            client.post(
                "login", json={"email": role + "@example.edu", "password": password}
            ).raise_for_status()

        login("marketing")
        plan = (
            client.post(
                "plans",
                json=dict(
                    event_type="Workshop",
                    title="Workshop concurrency check",
                    audience="Career changers",
                    program="Data Analytics",
                    budget=1000,
                    goal=40,
                    date=(date.today() + timedelta(days=60)).isoformat(),
                    time="12:00",
                ),
            )
            .raise_for_status()
            .json()
        )
        path = "plans/" + plan["id"]

        def command(action: str, **fields):
            return client.post(
                path,
                json=dict(
                    action=action, revision=plan["revision"], confirm=True, **fields
                ),
            )

        plan = command("approve_plan").raise_for_status().json()
        assert command("launch").status_code == 409
        for name in plan["assets"]:
            plan = command("approve_asset", asset=name).raise_for_status().json()
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(command, ["launch"] * 4))
        assert sorted(r.status_code for r in results) == [200, 409, 409, 409]
        launched = next(r.json() for r in results if r.status_code == 200)
        assert sum(a["action"] == "Launch" for a in launched["audit"]) == 1
        snapshot = path + "/history/" + str(launched["revision"])
        assert (
            client.get(snapshot).raise_for_status().json()["launch"]
            == launched["launch"]
        )
        client.post("logout").raise_for_status()
        assert client.get(snapshot).status_code == 401
        login("advisor")
        assert client.get(snapshot).status_code == 403
        assert command("launch").status_code == 403
        assert (
            client.post(
                path + "/assistant", json={"question": "What next?"}
            ).status_code
            == 403
        )
        client.post("logout").raise_for_status()
        print("Launch race, history, logout and advisor checks passed.")


if __name__ == "__main__":
    verify()
