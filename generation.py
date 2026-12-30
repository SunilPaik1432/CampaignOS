import json
import os
import re
import unicodedata
from typing import Protocol

import httpx
from fastapi import HTTPException

from planning import TOPICS

limits = {
    "Meta": {"Headline": 40, "Primary text": 125},
    "LinkedIn": {"Headline": 70, "Intro": 150},
    "Google Search": {"Headline": 30, "Description": 90},
    "Retargeting": {"Headline": 40, "Reminder": 90},
    "Organic": {"Post": 280},
    "Email": {"Subject": 60, "Body": 500},
    "Landing page": {"Title": 100, "Body": 800},
    "Registration form": {"Title": 100, "Name": 60, "Email": 60, "Email consent": 160},
}


def check(value: str) -> str:
    s = unicodedata.normalize("NFKC", value).casefold()
    if any(
        unicodedata.category(c).startswith("C") and c != "\n" for c in s
    ) or re.search(r"<[^>]+>", s):
        raise HTTPException(422, "Use plain text without hidden characters or markup.")
    if any(
        re.search("[a-z]", word) and re.search(r"[\u0370-\u052f]", word)
        for word in s.split()
    ):
        raise HTTPException(422, "Avoid mixed-script words that can hide claims.")
    folded = "".join(
        c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)
    )
    compact = re.sub("[^a-z0-9]", "", folded)
    if re.search(
        r"guarant|guarentee|admissionisassured|100percent|youllget(in|accepted|admitted|ajob)|everyoneisaccepted|cannotfail|jobaftergraduation|admissionforeveryone|nooneisrejected",
        compact,
    ) or re.search(r"100\s*%", s):
        raise HTTPException(422, "Remove guaranteed admission or outcome claims.")
    s = re.sub(r"[\W_]+", " ", s)
    if (
        re.search(
            r"guarant|assur|certain|promis|100\s*(?:percent)?\s*(?:admi|success|job|placement|accept|employment|outcome)|(?:will|definitely|always|sure to|automatic|secure[d]?|confirm\w*|ensure\w*)\b.{0,40}(?:admi|accept|job|career|succe|outcome|place|enrol|salary|employ|earn|graduate|seat)|(?:admission|job|placement|acceptance|success|outcome)s? (?:is |are )?(?:secured|confirmed|100|sure|automatic)|everyone gets|you re in",
            s,
        )
        or "100%" in value
    ):
        raise HTTPException(422, "Remove guaranteed admission or outcome claims.")
    return value


consent = "I agree to receive event emails from Connected University."


def validate(kind: str, data: object) -> None:
    if not isinstance(data, dict) or data.keys() != limits[kind].keys():
        raise HTTPException(422, f"{kind} requires exactly {', '.join(limits[kind])}")
    for key, n in limits[kind].items():
        v = data[key]
        if (
            not isinstance(v, str)
            or not v.strip()
            or max(len(v), len(unicodedata.normalize("NFKC", v))) > n
        ):
            raise HTTPException(422, f"{kind} · {key} requires 1–{n} characters.")
        check(v)
    if kind == "Registration form" and data["Email consent"] != consent:
        raise HTTPException(422, "Restore the required email consent checkbox text.")
    check(" ".join(data[key] for key in limits[kind]))


class Generator(Protocol):
    def generate(self, kind: str, b: dict, version: int) -> dict: ...


class Templates:
    def generate(self, kind: str, b: dict, version: int) -> dict:
        p = b["program"]
        t = b["event_type"]
        when = f"{b['date']} at {b['time']} UTC"
        call = ["Register now", "Join us", "Sign up"][version % 3]
        title = f"{call} · {b['title']}"
        body = f"Explore {p} at our {t} on {when}. {TOPICS[t]}. {call}."

        def fit(field: str, preferred: str, fallback: str) -> str:
            cap = limits[kind][field]
            for option in (preferred, fallback):
                if max(len(option), len(unicodedata.normalize("NFKC", option))) <= cap:
                    return option
            return f"{t} · {call}"

        def headline(text: str) -> str:
            return fit("Headline", text, p)

        compact = f"{p} · {call}."
        if kind == "Meta":
            return {
                "Headline": headline(f"Discover {p}"),
                "Primary text": fit(
                    "Primary text",
                    f"Curious about {p}? Join our {t} on {when}. {call}.",
                    compact,
                ),
            }
        if kind == "LinkedIn":
            return {
                "Headline": headline(f"Professional perspectives on {p}"),
                "Intro": fit(
                    "Intro",
                    f"Considering your next career move? Meet our {p} team on {when}. {call}.",
                    compact,
                ),
            }
        if kind == "Google Search":
            return {
                "Headline": headline(f"{p} {t}"),
                "Description": fit(
                    "Description", f"{p} · {t} on {when}. {call}.", compact
                ),
            }
        if kind == "Retargeting":
            return {
                "Headline": headline(f"Revisit {p}"),
                "Reminder": fit(
                    "Reminder",
                    f"Still exploring {p}? Our {t} starts {when}. {call}.",
                    compact,
                ),
            }
        if kind == "Email":
            return {
                "Subject": fit("Subject", f"Invitation to our {p} {t}", p),
                "Body": f"Hello,\n{body}\nConnected University | Unsubscribe",
            }
        return dict(
            zip(
                limits[kind],
                {
                    "Organic": [f"{body} Share with a friend! #ConnectedUniversity"],
                    "Landing page": [
                        title,
                        f"{body} Designed for {b['audience']}. Meet Connected University advisors and discuss the application process.",
                    ],
                    "Registration form": [title, "Full name", "Email address", consent],
                }[kind],
            )
        )


class Model:
    def generate(self, kind: str, b: dict, version: int) -> dict:
        return self.complete(
            f"Return only JSON for Connected University {kind}. Field length caps {limits[kind]}. No outcome promises. Use variation {version + 1}. Brief {b}"
        )

    def complete(self, prompt: str) -> dict:
        try:
            r = httpx.post(
                os.environ["LLM_URL"],
                headers={"Authorization": "Bearer " + os.environ["LLM_KEY"]},
                json={
                    "model": os.environ["LLM_MODEL"],
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt,
                        }
                    ],
                },
                timeout=3,
            )
            r.raise_for_status()
            return json.loads(r.json()["choices"][0]["message"]["content"])
        except Exception:
            raise HTTPException(
                502, "Generation failed. Check provider configuration and retry."
            )


def generate_asset(kind: str, b: dict, version: int = 0) -> tuple[dict, str]:
    source = "Offline"
    if os.getenv("LLM_URL") and kind != "Registration form":
        try:
            data = Model().generate(kind, b, version)
        except HTTPException as error:
            if error.status_code != 502:
                raise
            source = "Offline fallback"
        else:
            validate(kind, data)
            return {key: data[key] for key in limits[kind]}, "LLM"
    data = Templates().generate(kind, b, version)
    validate(kind, data)
    return data, source


def generate(kind: str, b: dict, version: int = 0) -> dict:
    return generate_asset(kind, b, version)[0]


def interpret(question: str, previous: str) -> str:
    """Optional model can classify requests, never supply workflow commands or numbers."""
    if not os.getenv("LLM_URL"):
        return question
    from planning import CHANNELS

    try:
        result = Model().complete(
            f"Classify a marketing question. Return JSON with intent (forecast, readiness, comparison) and channels (array drawn from {list(CHANNELS)}). Previous: {previous}. Current: {question}"
        )
        if result.get("intent") == "readiness":
            return "next"
        if result.get("intent") == "comparison" and isinstance(
            result.get("channels"), list
        ):
            return (
                question
                + " "
                + " ".join(k for k in CHANNELS if k in result["channels"])
            )
    except (HTTPException, AttributeError):
        pass
    return question
