"""Read-only questions with exact answers from the candidate's own ledger."""

import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from . import db


def read(owner, question):
    q = question.casefold()
    if not re.search(r"\b(my|i|we|which|list|show|many|status|any)\b", q):
        return None
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    start = None
    end = None
    if "last month" in q:
        end = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        start = (end - timedelta(days=1)).replace(day=1)
    elif "this month" in q:
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    elif "today" in q:
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    def within(ts):
        return (
            ts is not None
            and (not start or ts >= start.timestamp())
            and (not end or ts < end.timestamp())
        )

    with db.engine.connect() as c:
        if "saved" in q or "bookmarked" in q:
            title = "Saved openings"
            kind = "Jobs"
            items = [
                (j["id"], j["company"] + " · " + j["title"])
                for j in db.rows(c, owner, "job")
                if j["saved"] and within(j["updated"])
            ]
        elif re.search(r"\b(replied|replies|responded|referrals?)\b", q):
            title = "Company replies"
            kind = "Companies"
            items = [
                (r["id"], r["name"] + " · " + r["status"])
                for r in db.rows(c, owner, "company")
                if any(
                    h["stage"] in ("Reply", "Referral") and within(h["at"]) for h in r["history"]
                )
            ]
        elif re.search(
            r"\b(sent|submitted|applied|interviews?|offers?|awaiting review|pending applications?|application status)\b",
            q,
        ) and not re.search(r"\b(how to|prepare for|practice|negotiate|explain)\b", q):
            title = "Applications"
            kind = "Applications"
            rows = db.rows(c, owner, "application")
            if re.search(r"\b(applied|submitted|sent)\b", q):
                rows = [r for r in rows if within(r.get("attested"))]
            elif re.search(r"\b(interviews?|offers?)\b", q):
                wanted = "Interview" if "interview" in q else "Offer"
                rows = [
                    r
                    for r in rows
                    if any(h["status"] == wanted and within(h["at"]) for h in r.get("history", []))
                ]
            elif "pending" in q or "review" in q:
                rows = [
                    r for r in rows if r["status"] == "Awaiting review" and within(r["updated"])
                ]
            else:
                rows = [r for r in rows if within(r["updated"])]
            items = [
                (r["id"], r["company"] + " · " + r["title"] + " · " + r["status"]) for r in rows
            ]
        elif re.search(r"\b(eligible|qualified)\b", q) and not re.search(
            r"\b(this|that|why|how)\b", q
        ):
            title = "Eligible openings"
            kind = "Jobs"
            items = [
                (j["id"], j["company"] + " · " + j["title"])
                for j in db.rows(c, owner, "job")
                if j["eligibility"] == "Eligible" and j.get("open", True) and within(j.get("seen"))
            ]
        else:
            return None
    citations = [
        {"id": i, "text": label, "label": label, "target": kind + "/" + i}
        for i, label in items[:12]
    ]
    reply = title + " · " + str(len(items))
    if citations:
        reply += "\n\n" + "\n".join(f"[{n}] {v['label']}" for n, v in enumerate(citations, 1))
    else:
        reply += "\n\nNo matching records in your workspace for this request."
    return reply, citations
