"""End-to-end smoke check for a disposable Compose demo. Leaves one launched plan."""

import os
import sys
from datetime import date, timedelta

import httpx


def smoke():
    with httpx.Client(
        base_url=f"http://127.0.0.1:{os.getenv('CAMPAIGN_PORT', '3000')}/api/",
        headers={"X-Campaign": "1"},
        timeout=30,
    ) as client:

        def post(path, **body):
            return client.post(path, json=body).raise_for_status().json()

        post(
            "login",
            email="marketing@example.edu",
            password=os.environ.get("MARKETING_PASSWORD", "Marketing-Test-42"),
        )
        if len(sys.argv) == 2:
            plans = client.get("plans").raise_for_status().json()
            plan = next(p for p in plans if p["id"] == sys.argv[1])
            assert plan["launch"]["at"] and plan["audit"][0]["action"] == "Launch"
            print(
                "Persisted launch", plan["launch"], len(plan["audit"]), "audit entries"
            )
        else:
            plan = post(
                "plans",
                title="Connected University open evening",
                event_type="Webinar",
                program="Online MBA",
                audience="Prospective applicants",
                date=(date.today() + timedelta(days=45)).isoformat(),
                time="16:30",
                budget=4000,
                goal=200,
            )
            path = "plans/" + plan["id"]

            def confirm(action, **extra):
                plan.update(
                    post(
                        path,
                        action=action,
                        revision=plan["revision"],
                        confirm=True,
                        **extra,
                    )
                )

            confirm("approve_plan")
            for kind in list(plan["assets"]):
                confirm("approve_asset", asset=kind)
            confirm("launch")
            assert plan["status"] == "Launched"
            assert (
                client.post(
                    path,
                    json={
                        "action": "launch",
                        "revision": plan["revision"],
                        "confirm": True,
                    },
                ).status_code
                == 409
            )
            print(plan["id"])
        post("logout")


if __name__ == "__main__":
    smoke()
