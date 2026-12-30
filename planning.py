"""Fictional USD planning assumptions, never vendor benchmarks."""

import re
from typing import TypedDict

CHANNELS = {
    "Meta": (
        20,
        "Interest audiences",
        "Introduce the event through program stories and short video.",
    ),
    "LinkedIn": (
        50,
        "Working professionals",
        "Reach relevant occupations with a course schedule and career context.",
    ),
    "Google Search": (
        25,
        "Active searchers",
        "Match queries about curriculum and application steps.",
    ),
    "Retargeting": (
        10,
        "Consenting previous visitors",
        "Remind visitors who have not registered. Exclude registrants.",
    ),
    "Organic": (
        5,
        "University followers",
        "Share through campus groups. Allow for staff production time.",
    ),
    "Email": (
        4,
        "Opted-in inquiries",
        "Invite contacts with existing permission. Suppress unsubscribes.",
    ),
}
MIX = {
    "Webinar": (30, 20, 40, 10),
    "Open house": (45, 5, 35, 15),
    "Workshop": (25, 30, 30, 15),
    "Info session": (25, 15, 45, 15),
}
TOPICS = {
    "Webinar": "Explore the course schedule and join a live Q&A",
    "Open house": "Tour campus and meet admissions staff",
    "Workshop": "Practice a sample activity with the program team",
    "Info session": "Review application steps and financial aid resources",
}


class Channel(TypedDict):
    cost: int
    budget: int
    recommended: int
    selected: bool
    registrations: float
    audience: str
    rationale: str


def recommend(brief: dict) -> dict[str, Channel]:
    event = brief["event_type"]
    weights = list(MIX[event])
    profile = (brief["program"] + " " + brief["audience"]).lower()
    reason = "Base mix for this format."
    if re.search(r"\b(mba|professional[s]?|executive[s]?|employed)\b", profile):
        weights[1] += 10
        weights[2] -= 10
        reason = "Professional audience shifts 10 points from Search to LinkedIn."
    elif re.search(r"high school|parents|families|first.year", profile):
        weights[0] += weights[1]
        weights[1] = 0
        reason = "Family outreach shifts LinkedIn spend to Meta."
    budget = brief["budget"]
    amounts = [budget * w // 100 for w in weights]
    # Largest remainders avoid losing whole dollars at small budgets.
    for i in sorted(range(4), key=lambda i: budget * weights[i] % 100, reverse=True)[
        : budget - sum(amounts)
    ]:
        amounts[i] += 1
    rows = {}
    for (name, (cost, segment, pitch)), amount in zip(
        CHANNELS.items(), amounts + [0, 0], strict=True
    ):
        why = (
            reason
            if name in list(CHANNELS)[:4]
            else "Optional production spend. Confirm audience availability first."
        )
        rows[name] = Channel(
            cost=cost,
            budget=amount,
            recommended=amount,
            selected=amount > 0,
            registrations=amount / cost,
            audience=f"{segment} · {brief['audience']}",
            rationale=f"{pitch} {brief['program']} {event} · {why}",
        )
    return rows


def answer(plan: dict, question: str, previous: str = "") -> str:
    """Read-only, deterministic adviser. No generated commands are executed."""
    rows = plan["channels"]
    brief = plan["brief"]
    q = question.casefold()
    if re.search(r"\b(approve|launch|publish|send|next|ready)\b", q):
        if plan["status"] == "Launched":
            return (
                "Already simulated at "
                + plan["launch"]["at"]
                + ". No messages were sent."
            )
        if plan["status"] == "Draft":
            return "Review selected budgets, then use Approve plan and confirm. I cannot approve or launch."
        missing = [name for name, v in plan["assets"].items() if not v["approved"]]
        return (
            "Review and approve: " + ", ".join(missing)
            if missing
            else "All assets approved. Use Simulate launch and confirm."
        )

    def matches(text):
        return [
            k
            for k in rows
            if k.lower() in text.lower()
            or (k == "Google Search" and "search" in text.lower())
        ]

    names = matches(q)
    if previous and (not names or "compare" in q or "versus" in q or "vs" in q):
        names = list(dict.fromkeys(names + matches(previous)))
    amount = re.search(r"\$([0-9,]+)", q)
    if names:
        lines = []
        for name in names[:3]:
            row = rows[name]
            spend = int(amount[1].replace(",", "") or "0") if amount else row["budget"]
            lines.append(
                f"{name}: ${spend:,} ÷ ${row['cost']} = {spend / row['cost']:.2f} estimated registrations. {row['rationale']}"
            )
        return "\n".join(lines)
    selected = [v for v in rows.values() if v["selected"]]
    spend = sum(v["budget"] for v in selected)
    count = sum(v["budget"] / v["cost"] for v in selected)
    gap = max(0, brief["goal"] - count)
    return (
        f"Saved plan: ${spend:,} of ${brief['budget']:,} for {count:.1f} modeled registrations. Gap: {gap:.1f}. "
        + (
            "Compare lower-cost channels and verify consent and pool size before moving funds."
            if gap
            else "Check audience overlap before relying on this estimate."
        )
    )
