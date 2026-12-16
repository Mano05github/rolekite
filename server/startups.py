import os
import httpx
from . import db, domain


def collect(ctx, state):
    token = os.getenv("MERIDIAN_PRODUCTHUNT_TOKEN", "")
    if not token:
        raise ValueError(
            "A licensed Product Hunt token is required. Use a URL or CSV import in Companies."
        )
    query = """query Recent { posts(first: 20, order: NEWEST) {
        edges { node { id name tagline url website createdAt } } } }"""
    try:
        r = httpx.post(
            "https://api.producthunt.com/v2/api/graphql",
            headers={"Authorization": "Bearer " + token},
            json={"query": query},
            timeout=20,
        )
        r.raise_for_status()
        result = r.json()
        if result.get("errors"):
            raise ValueError("Product Hunt declined this read. Check account access and quota.")
        nodes = [edge["node"] for edge in result["data"]["posts"]["edges"]]
    except (KeyError, httpx.HTTPError):
        raise ValueError(
            "Product Hunt could not be refreshed. Existing companies are preserved."
        ) from None
    return {
        "leads": [
            {
                "external_id": str(n["id"]),
                "name": n["name"],
                "signal": n["tagline"],
                "url": domain.web_url(n["url"]),
                "website": domain.web_url(n["website"], True),
                "observed": n["createdAt"],
            }
            for n in nodes
        ]
    }


def publish(ctx, state, c):
    owner = ctx["owner"]
    new = 0
    for item in state["leads"]:
        rid = db.stable(owner, "company", item["name"].casefold() + "|www.producthunt.com")
        try:
            prior = db.one(c, owner, "company", rid)
        except LookupError:
            prior = {}
        if prior.get("external_id") == item["external_id"]:
            continue
        db.put(
            c,
            owner,
            "company",
            {
                **prior,
                **item,
                "origin": "Product Hunt",
                "status": prior.get("status", "Researching"),
                "history": prior.get("history", []),
                "contact_name": prior.get("contact_name", ""),
                "contact_url": prior.get("contact_url", ""),
            },
            rid,
        )
        if new < 10:
            db.enqueue(c, owner, "research", {"id": rid}, "launch/" + item["external_id"])
        new += 1
    db.emit(c, owner, "discovery", f"Imported {new} new launch signals", "Companies", ctx["id"])
