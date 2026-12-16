"""Optional employer-authorized, idempotent delivery relay. Manual handoff is universal."""

import base64
import json
import os
import threading
import time
from urllib.parse import urlsplit
import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from . import auth, db, domain

router = APIRouter(prefix="/api")


def adapters():
    try:
        cfg = json.loads(os.getenv("MERIDIAN_DELIVERY_ADAPTERS", "{}"))
    except (TypeError, ValueError):
        return {}
    return cfg if isinstance(cfg, dict) else {}


def config(job):
    entry = adapters().get(job.get("issuer", ""))
    if not isinstance(entry, dict):
        return None
    url = entry.get("base_url", "")
    u = urlsplit(url)
    return (
        entry
        if u.scheme == "https"
        and u.hostname
        and not u.username
        and not u.password
        and not u.query
        and not u.fragment
        and entry.get("token_env")
        else None
    )


def stale(c, owner, a):
    j = db.one(c, owner, "job", a["job_id"])
    d = db.one(c, owner, "document", a["profile_id"])
    return (
        j["hash"] != a["job_hash"]
        or not j.get("open", True)
        or j["eligibility"] not in ("Eligible", "Conditional")
        or d["status"] != "active"
        or d["rev"] != a["profile_rev"]
        or time.time() - j["seen"] > 86400
        or time.time() - (a.get("approved_at") or 0) > 86400
    )


class Consent(BaseModel):
    rev: int
    digest: str


@router.post("/applications/{rid}/submit")
def submit(rid: str, v: Consent, u=Depends(auth.actor)):
    o = u["id"]
    with db.tx() as c:
        a = db.one(c, o, "application", rid)
        j = db.one(c, o, "job", a["job_id"])
        cfg = config(j)
        aid = db.stable(o, "delivery", rid + a["digest"])
        try:
            existing = db.one(c, o, "delivery", aid)
        except LookupError:
            existing = None
        if existing and v.digest == a["digest"]:
            return {"id": aid, "status": existing["status"]}
        if not cfg or a["status"] != "Approved" or a["digest"] != v.digest or stale(c, o, a):
            raise ValueError(
                "A current approved packet and an authorized employer integration are required."
            )
        db.put(c, o, "application", {**a, "status": "Submitting"}, rid, v.rev)
        db.put(
            c,
            o,
            "delivery",
            {
                "application": rid,
                "digest": a["digest"],
                "status": "queued",
                "base_url": cfg["base_url"],
                "until": 0,
                "lease": "",
                "error": "",
            },
            aid,
        )
        db.emit(c, o, "delivery", "Authorized submission queued", "Applications/" + rid)
    return {"id": aid, "status": "queued"}


@router.post("/applications/{rid}/reconcile")
def reconcile(rid: str, u=Depends(auth.actor)):
    o = u["id"]
    with db.tx() as c:
        a = db.one(c, o, "application", rid)
        aid = db.stable(o, "delivery", rid + a["digest"])
        act = db.one(c, o, "delivery", aid)
        if act["status"] != "unknown":
            raise ValueError("Only an uncertain delivery can be reconciled.")
        db.put(c, o, "delivery", {**act, "status": "lookup", "lease": "", "until": 0}, aid)
        db.emit(c, o, "delivery", "Checking provider receipt", "Applications/" + rid)
    return {"ok": True}


def dispatch_one():
    now = time.time()
    with db.tx() as c:
        entries = c.execute(
            select(db.records).where(db.records.c.kind == "delivery").order_by(db.records.c.created)
        ).mappings()
        chosen = next(
            (
                r
                for r in entries
                if r["value"]["status"] in ("queued", "lookup")
                or (r["value"]["status"] == "sending" and r["value"]["until"] < now)
            ),
            None,
        )
        if not chosen:
            return False
        o = chosen["owner"]
        val = db.unpack(chosen)
        id_ = val["id"]
        lease = db.uid()
        app = db.one(c, o, "application", val["application"])
        job = db.one(c, o, "job", app["job_id"])
        cfg = config(job)
        lookup = val["status"] != "queued"
        if (
            not cfg
            or cfg["base_url"] != val["base_url"]
            or (
                not lookup
                and (
                    app["status"] != "Submitting"
                    or app["digest"] != val["digest"]
                    or stale(c, o, app)
                )
            )
        ):
            db.put(
                c,
                o,
                "delivery",
                {**val, "status": "unknown", "error": "Configuration or approval needs review."},
                id_,
            )
            db.put(
                c,
                o,
                "application",
                {**app, "status": "Delivery unconfirmed" if lookup else "Needs revision"},
                app["id"],
            )
            return True
        db.put(
            c, o, "delivery", {**val, "status": "sending", "until": now + 90, "lease": lease}, id_
        )
    receipt = ""
    error = ""
    try:
        token = os.environ[cfg["token_env"]]
        endpoint = cfg["base_url"].rstrip("/") + "/deliveries/" + id_
        headers = {"Authorization": "Bearer " + token, "Idempotency-Key": id_}
        if lookup:
            r = httpx.get(endpoint, headers=headers, timeout=20, follow_redirects=False)
        else:
            files = {
                k: base64.b64encode(domain.blob_read(o, v["blob"])).decode()
                for k, v in app["artifacts"].items()
            }
            r = httpx.put(
                endpoint,
                headers=headers,
                json={
                    "action_id": id_,
                    "digest": val["digest"],
                    "destination": app["destination"],
                    "requisition": job.get("external_id"),
                    "answers": app.get("answers", {}),
                    "pdf_base64": files,
                },
                timeout=25,
                follow_redirects=False,
            )
        r.raise_for_status()
        reply = r.json()
        if (
            reply.get("action_id") == id_
            and reply.get("status") == "accepted"
            and isinstance(reply.get("receipt"), str)
        ):
            receipt = reply["receipt"][:500]
        if not receipt:
            error = "The provider has not confirmed acceptance."
    except (KeyError, ValueError, httpx.HTTPError):
        error = "Delivery outcome requires provider reconciliation."
    with db.tx() as c:
        current = db.one(c, o, "delivery", id_)
        if current["lease"] != lease:
            return True
        a = db.one(c, o, "application", val["application"])
        db.put(
            c,
            o,
            "delivery",
            {
                **current,
                "status": "confirmed" if receipt else "unknown",
                "receipt": receipt,
                "error": error,
                "lease": "",
                "until": 0,
            },
            id_,
        )
        status = "Applied" if receipt else "Delivery unconfirmed"
        db.put(
            c,
            o,
            "application",
            {
                **a,
                "status": status,
                "attested": time.time() if receipt else None,
                "receipt": receipt,
                "history": [
                    *a.get("history", []),
                    {"status": status, "note": receipt or error, "at": time.time()},
                ],
            },
            a["id"],
        )
        db.emit(c, o, "delivery", status + " · " + a["company"], "Applications/" + a["id"])
    return True


def loop(stop):
    while not stop.is_set():
        try:
            if dispatch_one():
                continue
        except Exception:
            pass
        stop.wait(2)


if __name__ == "__main__":
    db.init()
    loop(threading.Event())
