import asyncio
import json
import os
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from . import admin, auth, db, delivery, domain, models, privacy, worker, workspace_tools

BASE = Path(__file__).resolve().parents[1]
MAX_PREFERENCE_FOCUS = 2000


@asynccontextmanager
async def lifespan(app):
    db.init()
    stop = threading.Event()
    t = None
    if os.getenv("MERIDIAN_INLINE_WORKER", "1") == "1":
        t = threading.Thread(target=worker.loop, args=(stop,), daemon=True)
        t.start()
        threading.Thread(target=worker.loop, args=(stop, True), daemon=True).start()
    dispatch = None
    if os.getenv("MERIDIAN_INLINE_DISPATCHER") == "1":
        dispatch = threading.Thread(target=delivery.loop, args=(stop,), daemon=True)
        dispatch.start()
    yield
    stop.set()
    if t:
        t.join(timeout=1)
    if dispatch:
        dispatch.join(timeout=1)


app = FastAPI(title="Meridian career workspace", version="1.0", lifespan=lifespan)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["127.0.0.1", "localhost", "[::1]", "testserver"]
    + ([urlsplit(auth.PUBLIC).hostname] if auth.PUBLIC else []),
)
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("MERIDIAN_SESSION_SECRET")
    or models.protected_file("oidc-session.key", lambda: os.urandom(32)).hex(),
    session_cookie="meridian_oidc",
    https_only=auth.PUBLIC.startswith("https://"),
)


@app.middleware("http")
async def protection(request, call_next):
    if request.url.path.startswith("/api/v1/"):
        request.scope["path"] = "/api/" + request.scope["path"][8:]
    if request.url.path.startswith("/api/"):
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("origin")
            valid = (
                {auth.PUBLIC}
                if auth.PUBLIC
                else {
                    str(request.base_url).rstrip("/"),
                    "http://127.0.0.1:5173",
                    "http://localhost:5173",
                }
            )
            if request.headers.get("x-meridian-request") != "1" or (origin and origin not in valid):
                return JSONResponse({"detail": "Request origin could not be verified."}, 403)
            if int(request.headers.get("content-length") or 0) > 11_000_000:
                return JSONResponse({"detail": "Request too large."}, 413)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
    else:
        response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.exception_handler(ValueError)
async def bad(req, e):
    return JSONResponse({"detail": str(e)[:400]}, 422)


@app.exception_handler(LookupError)
async def missing(req, e):
    return JSONResponse({"detail": "Record unavailable."}, 404)


@app.exception_handler(RequestValidationError)
async def invalid(req, e):
    errors = e.errors()
    if req.url.path == "/api/preferences" and any(
        error["loc"] == ("body", "focus") and error["type"] == "string_too_long" for error in errors
    ):
        return JSONResponse(
            {
                "detail": f"Preferred role or skills must be {MAX_PREFERENCE_FOCUS:,} characters or fewer."
            },
            422,
        )
    return JSONResponse(
        {"detail": "Invalid input: " + ", ".join(str(x["loc"][-1]) for x in errors[:4])}, 422
    )


app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(workspace_tools.router)
app.include_router(delivery.router)


def exposed(d):
    return {k: v for k, v in d.items() if k not in ("vector", "blob", "passages")}


def key(req):
    k = req.headers.get("Idempotency-Key", "")
    if not k or len(k) > 128:
        raise ValueError("A command key is required.")
    return k


def runview(row):
    return {
        k: row[k]
        for k in ("id", "kind", "status", "stage", "error", "created", "updated", "attempt")
    }


@app.get("/api/health")
def health():
    with db.engine.connect() as c:
        c.execute(select(1))
    return {"status": "ok", "version": "1.0"}


@app.get("/api/workspace")
def workspace(u=Depends(auth.actor)):
    o = u["id"]
    with db.engine.connect() as c:
        data = {
            k: [exposed(d) for d in db.rows(c, o, k)]
            for k in (
                "job",
                "company",
                "source",
                "application",
                "document",
                "preferences",
                "message",
                "reminder",
            )
        }
        pub = [
            {k: r[k] for k in ("seq", "run_id", "stage", "summary", "target", "at")}
            for r in c.execute(
                select(db.events)
                .where(db.events.c.owner == o)
                .order_by(db.events.c.seq.desc())
                .limit(100)
            ).mappings()
        ]
        runs = [
            runview(r)
            for r in c.execute(
                select(db.runs)
                .where(db.runs.c.owner == o)
                .order_by(db.runs.c.created.desc())
                .limit(50)
            ).mappings()
        ]
        data["claim"] = [exposed(d) for d in db.rows(c, o, "claim")]
        data["models_ready"] = bool(db.manifest(c).get("chat"))
        data["launch_feed"] = bool(os.getenv("MERIDIAN_PRODUCTHUNT_TOKEN"))
        jobs = {j["id"]: j for j in data["job"]}
        for a in data["application"]:
            a["integrated"] = bool(delivery.config(jobs.get(a["job_id"], {})))
        for j in data["job"]:
            for k in ("posting", "terms", "citations"):
                j.pop(k, None)
    return {**data, "events": pub, "runs": runs}


@app.get("/api/events")
async def stream(
    request: Request,
    after: int = 0,
    last_event_id: str | None = Header(default=None),
    u=Depends(auth.actor),
):
    cursor = max(after, int(last_event_id or 0))
    owner = u["id"]

    async def generate():
        nonlocal cursor
        while not await request.is_disconnected():
            try:
                auth.actor(request)
            except HTTPException:
                return
            with db.engine.connect() as c:
                batch = (
                    c.execute(
                        select(db.events)
                        .where(db.events.c.owner == owner, db.events.c.seq > cursor)
                        .order_by(db.events.c.seq)
                        .limit(100)
                    )
                    .mappings()
                    .all()
                )
            for r in batch:
                cursor = r["seq"]
                yield (
                    f"id: {cursor}\ndata: "
                    + json.dumps({"seq": cursor, "stage": r["stage"], "run": r["run_id"]})
                    + "\n\n"
                )
            yield ": heartbeat\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(
        generate(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
    )


class JobForm(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    company: str = Field(min_length=2, max_length=120)
    country: str = Field(default="", max_length=90)
    url: str = Field(max_length=2000)
    posting: str = Field(min_length=20, max_length=30000)
    company_id: str = Field(default="", max_length=60)


@app.post("/api/jobs", status_code=202)
def add_job(v: JobForm, req: Request, u=Depends(auth.actor)):
    value = v.model_dump()
    value["url"] = domain.web_url(v.url)
    with db.tx() as c:
        if v.company_id:
            db.one(c, u["id"], "company", v.company_id)
        rid = db.enqueue(c, u["id"], "discovery", {"job": value}, key(req))
    return {"run": rid}


class SourceForm(BaseModel):
    provider: Literal["greenhouse", "lever", "ashby"]
    board: str = Field(pattern=r"^[A-Za-z0-9_-]{1,100}$")
    company: str = Field(min_length=2, max_length=120)
    country: str = Field(default="", max_length=90)


@app.post("/api/sources")
def add_source(v: SourceForm, u=Depends(auth.actor)):
    with db.tx() as c:
        rid = db.stable(u["id"], "source", v.provider + "/" + v.board)
        db.put(c, u["id"], "source", v.model_dump(), rid)
        db.emit(c, u["id"], "sources", "Saved employer board · " + v.company, "Jobs")
    return {"id": rid}


@app.delete("/api/sources/{rid}")
def remove_source(rid: str, u=Depends(auth.actor)):
    with db.tx() as c:
        db.one(c, u["id"], "source", rid)
        c.execute(delete(db.records).where(db.records.c.id == rid))
        db.emit(c, u["id"], "sources", "Removed employer board", "Jobs")
    return {"ok": True}


@app.post("/api/discovery", status_code=202)
def discovery(req: Request, u=Depends(auth.actor)):
    with db.tx() as c:
        rid = db.enqueue(c, u["id"], "discovery", {}, key(req))
    return {"run": rid}


class Save(BaseModel):
    saved: bool


@app.put("/api/jobs/{rid}/save")
def save_job(rid: str, v: Save, u=Depends(auth.actor)):
    with db.tx() as c:
        j = db.one(c, u["id"], "job", rid)
        db.put(c, u["id"], "job", {**j, "saved": v.saved}, rid)
        db.emit(
            c, u["id"], "bookmark", "Saved role" if v.saved else "Removed bookmark", "Jobs/" + rid
        )
    return {"ok": True}


class Company(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    url: str = Field(max_length=2000)
    signal: str = Field(min_length=5, max_length=10000)
    origin: Literal[
        "Y Combinator", "Crunchbase", "Product Hunt", "Employer", "Referral", "Other"
    ] = "Employer"
    contact_name: str = Field(default="", max_length=140)
    contact_url: str = Field(default="", max_length=2000)


@app.post("/api/companies", status_code=202)
def add_company(v: Company, req: Request, u=Depends(auth.actor)):
    o = u["id"]
    data = v.model_dump()
    data["url"] = domain.web_url(v.url)
    data["contact_url"] = domain.web_url(v.contact_url, True)
    if data["contact_url"] and urlsplit(data["contact_url"]).hostname not in (
        "www.linkedin.com",
        "linkedin.com",
    ):
        raise ValueError("Use a LinkedIn professional profile URL.")
    with db.tx() as c:
        rid = db.stable(o, "company", v.name.casefold() + "|" + urlsplit(data["url"]).hostname)
        try:
            prior = db.one(c, o, "company", rid)
        except LookupError:
            prior = {}
        db.put(
            c,
            o,
            "company",
            {
                **prior,
                **data,
                "status": prior.get("status", "Researching"),
                "history": prior.get("history", []),
            },
            rid,
        )
        run = db.enqueue(c, o, "research", {"id": rid}, key(req))
    return {"id": rid, "run": run}


class Transition(BaseModel):
    status: str = Field(max_length=50)
    note: str = Field(default="", max_length=2000)
    rev: int = Field(ge=1)


@app.post("/api/companies/{rid}/outreach")
def outreach(rid: str, v: Transition, u=Depends(auth.actor)):
    allowed = {
        "Researching": ["Note sent", "Closed"],
        "Note sent": ["Connected", "Reply", "Closed"],
        "Connected": ["Follow-up sent", "Reply", "Closed"],
        "Follow-up sent": ["Reply", "Closed"],
        "Reply": ["Referral", "Closed"],
        "Referral": ["Closed"],
        "Closed": [],
    }
    with db.tx() as c:
        comp = db.one(c, u["id"], "company", rid)
        if v.status not in allowed.get(comp["status"], []):
            raise ValueError("Choose a valid next outreach stage.")
        db.put(
            c,
            u["id"],
            "company",
            {
                **comp,
                "status": v.status,
                "history": [
                    *comp["history"],
                    {"stage": v.status, "note": v.note, "at": time.time()},
                ],
            },
            rid,
            v.rev,
        )
        db.emit(c, u["id"], "outreach", v.status + " · " + comp["name"], "Companies/" + rid)
    return {"ok": True}


@app.post("/api/documents", status_code=202)
def upload(
    req: Request, file: UploadFile = File(...), search: bool = Form(False), u=Depends(auth.actor)
):
    o = u["id"]
    data = file.file.read(10_485_761)
    name = Path(file.filename or "CV").name[-180:]
    if (
        not data
        or len(data) > 10_485_760
        or Path(name).suffix.lower() not in (".pdf", ".docx", ".txt")
    ):
        raise ValueError("Choose a PDF, DOCX or text file up to 10 MB.")
    import hashlib

    h = hashlib.sha256(data).hexdigest()
    rid = db.stable(o, "document", key(req))
    blob = rid + "/" + h
    with db.tx() as c:
        try:
            old = db.one(c, o, "document", rid)
        except LookupError:
            old = None
        if old and old["blob"] != blob:
            raise ValueError("That upload request already contains another file.")
        if not old:
            domain.blob_write(o, blob, data)
            db.put(
                c,
                o,
                "document",
                {
                    "name": name,
                    "blob": blob,
                    "status": "processing",
                    "search": search,
                    "passages": [],
                },
                rid,
            )
        run = db.enqueue(c, o, "intake", {"id": rid}, key(req))
    return {"id": rid, "run": run}


@app.get("/api/documents/{rid}")
def document(rid: str, u=Depends(auth.actor)):
    with db.engine.connect() as c:
        d = db.one(c, u["id"], "document", rid)
    return {**exposed(d), "passages": d["passages"]}


@app.get("/api/documents/{rid}/file")
def original(rid: str, u=Depends(auth.actor)):
    with db.engine.connect() as c:
        d = db.one(c, u["id"], "document", rid)
    ext = Path(d["name"]).suffix.lower()
    return Response(
        domain.blob_read(u["id"], d["blob"]),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="original-cv{ext}"'},
    )


class ClaimEdit(BaseModel):
    index: int = Field(ge=0)
    text: str = Field(min_length=1, max_length=1600)
    shareable: bool = False


class Confirm(BaseModel):
    rev: int = Field(ge=1)
    claims: list[ClaimEdit] = Field(min_length=1, max_length=500)


@app.post("/api/documents/{rid}/confirm")
def confirm(rid: str, v: Confirm, u=Depends(auth.actor)):
    o = u["id"]
    with db.tx() as c:
        d = db.one(c, o, "document", rid)
        if d["status"] not in ("review", "active"):
            raise ValueError("This CV is not ready for review.")
        if len({p.index for p in v.claims}) != len(v.claims):
            raise ValueError("Select each passage once.")
        for doc in db.rows(c, o, "document"):
            if doc["id"] != rid and doc["status"] == "active":
                db.put(c, o, "document", {**doc, "status": "archived"}, doc["id"])
        for old in db.rows(c, o, "claim"):
            if old["document_id"] == rid:
                c.execute(delete(db.records).where(db.records.c.id == old["id"]))
        for cl in v.claims:
            if cl.index >= len(d["passages"]) or not cl.text.strip():
                raise ValueError("Invalid claim or source passage.")
            src = d["passages"][cl.index]
            db.put(
                c,
                o,
                "claim",
                {
                    "text": cl.text.strip(),
                    "anchor": src["anchor"],
                    "passage_index": cl.index,
                    "source": src["text"],
                    "document_id": rid,
                    "shareable": cl.shareable,
                },
                db.stable(o, "claim", rid + "/" + str(cl.index)),
            )
        db.put(c, o, "document", {**d, "status": "active"}, rid, v.rev)
        for a in db.rows(c, o, "application"):
            if not a.get("attested") and a["status"] not in ("Submitting", "Delivery unconfirmed"):
                db.put(c, o, "application", {**a, "status": "Needs revision"}, a["id"])
        db.emit(c, o, "profile", "Confirmed CV evidence", "Profile")
        run = db.enqueue(c, o, "index", {}, "index/" + rid + "/" + str(v.rev))
        if d["search"] or db.rows(c, o, "job"):
            db.enqueue(
                c,
                o,
                "discovery",
                {} if d["search"] else {"rematch": True},
                "profile-search/" + rid + "/" + str(v.rev),
            )
    return {"run": run}


class Prefs(BaseModel):
    daily: bool = False
    time: str = Field(default="08:00", pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    focus: str = Field(default="", max_length=MAX_PREFERENCE_FOCUS)


@app.put("/api/preferences")
def preferences(v: Prefs, u=Depends(auth.actor)):
    with db.tx() as c:
        db.put(
            c, u["id"], "preferences", v.model_dump(), db.stable(u["id"], "preferences", "current")
        )
        db.emit(c, u["id"], "preferences", "Search preferences updated", "Profile")
    return {"ok": True}


@app.post("/api/startups", status_code=202)
def discover_startups(req: Request, u=Depends(auth.actor)):
    if not os.getenv("MERIDIAN_PRODUCTHUNT_TOKEN"):
        raise ValueError("Configure a Product Hunt API token or import a CSV watchlist.")
    with db.tx() as c:
        run = db.enqueue(c, u["id"], "startups", {}, key(req))
    return {"run": run}


class Ask(BaseModel):
    question: str = Field(min_length=1, max_length=6000)
    job_id: str = ""


@app.post("/api/messages", status_code=202)
def chat(v: Ask, req: Request, u=Depends(auth.actor)):
    with db.tx() as c:
        if v.job_id:
            db.one(c, u["id"], "job", v.job_id)
        rid = db.enqueue(c, u["id"], "chat", v.model_dump(), key(req))
        mid = db.stable(u["id"], "message", rid + "/user")
        try:
            db.one(c, u["id"], "message", mid)
        except LookupError:
            db.put(
                c,
                u["id"],
                "message",
                {"role": "user", "text": v.question, "citations": [], "run": rid},
                mid,
            )
    return {"run": rid}


@app.post("/api/jobs/{rid}/packet", status_code=202)
def packet(rid: str, req: Request, u=Depends(auth.actor)):
    with db.tx() as c:
        db.one(c, u["id"], "job", rid)
        run = db.enqueue(c, u["id"], "packet", {"id": rid}, key(req))
    return {"run": run}


class Approval(BaseModel):
    rev: int
    digest: str = Field(min_length=64, max_length=64)


@app.post("/api/applications/{rid}/approve")
def approve(rid: str, v: Approval, u=Depends(auth.actor)):
    o = u["id"]
    with db.tx() as c:
        a = db.one(c, o, "application", rid)
        j = db.one(c, o, "job", a["job_id"])
        doc = db.one(c, o, "document", a["profile_id"])
        if a["status"] == "Approved" and a["digest"] == v.digest:
            return {"ok": True}
        if (
            a["status"] != "Awaiting review"
            or a["digest"] != v.digest
            or j["hash"] != a["job_hash"]
            or doc["status"] != "active"
        ):
            raise ValueError("The packet changed. Prepare and review a current revision.")
        if j["eligibility"] not in ("Eligible", "Conditional") or not j.get("open", True):
            raise ValueError("Confirm the eligibility and availability of this opening first.")
        if time.time() - j["seen"] > 86400:
            raise ValueError(
                "Refresh the employer board or reimport the current posting before approval."
            )
        db.put(
            c,
            o,
            "application",
            {**a, "status": "Approved", "approved_at": time.time(), "approved_by": o},
            rid,
            v.rev,
        )
        db.emit(c, o, "approved", "Packet approved for manual handoff", "Applications/" + rid)
    return {"ok": True}


@app.post("/api/applications/{rid}/stage")
def stage(rid: str, v: Transition, u=Depends(auth.actor)):
    stages = {
        "Approved": ["Applied"],
        "Applied": ["Assessment", "Interview", "Offer", "Rejected", "Withdrawn"],
        "Assessment": ["Interview", "Offer", "Rejected", "Withdrawn"],
        "Interview": ["Interview", "Offer", "Rejected", "Withdrawn"],
        "Offer": ["Accepted", "Declined"],
    }
    with db.tx() as c:
        a = db.one(c, u["id"], "application", rid)
        if v.status not in stages.get(a["status"], []):
            raise ValueError("This transition is not available.")
        if v.status == "Applied" and not v.note.strip():
            raise ValueError("Record the confirmation or your own submission attestation.")
        if v.status == "Applied":
            job = db.one(c, u["id"], "job", a["job_id"])
            if not job.get("open", True) or job["hash"] != a["job_hash"]:
                raise ValueError("The opening changed. Review a new packet.")
        db.put(
            c,
            u["id"],
            "application",
            {
                **a,
                "status": v.status,
                "attested": a.get("attested") or time.time(),
                "history": [
                    *a.get("history", []),
                    {"status": v.status, "note": v.note, "at": time.time()},
                ],
            },
            rid,
            v.rev,
        )
        db.emit(c, u["id"], "application", v.status + " · " + a["company"], "Applications/" + rid)
    return {"ok": True}


@app.get("/api/applications/{rid}/download/{part}")
def download(rid: str, part: Literal["cv", "letter"], u=Depends(auth.actor)):
    with db.engine.connect() as c:
        a = db.one(c, u["id"], "application", rid)
    name = "Candidate experience" if part == "cv" else "Application letter"
    artifact = a.get("artifacts", {}).get(part)
    content = (
        domain.blob_read(u["id"], artifact["blob"])
        if artifact
        else domain.pdf_bytes(name, a["lines"] if part == "cv" else [a["letter"]])
    )
    return Response(
        content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="meridian-{part}.pdf"'},
    )


class Reminder(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    due: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


@app.post("/api/reminders")
def reminder(v: Reminder, u=Depends(auth.actor)):
    from datetime import date

    date.fromisoformat(v.due)
    with db.tx() as c:
        rid = db.put(c, u["id"], "reminder", {**v.model_dump(), "done": False})
        db.emit(c, u["id"], "reminder", "Reminder added", "Today")
    return {"id": rid}


@app.post("/api/reminders/{rid}/complete")
def done(rid: str, u=Depends(auth.actor)):
    with db.tx() as c:
        item = db.one(c, u["id"], "reminder", rid)
        db.put(c, u["id"], "reminder", {**item, "done": True}, rid)
        db.emit(c, u["id"], "reminder", "Reminder completed", "Today")
    return {"ok": True}


@app.post("/api/runs/{rid}/{op}")
def control(rid: str, op: Literal["retry", "cancel"], u=Depends(auth.actor)):
    with db.tx() as c:
        r = (
            c.execute(select(db.runs).where(db.runs.c.owner == u["id"], db.runs.c.id == rid))
            .mappings()
            .first()
        )
        if not r:
            raise LookupError()
        if op == "retry" and r["status"] not in ("failed", "partial", "cancelled"):
            raise ValueError("This run cannot be retried.")
        if op == "cancel" and r["status"] not in ("queued", "running"):
            raise ValueError("This run already finished.")
        status = "queued" if op == "retry" else "cancelled"
        if op == "retry" and r["status"] == "partial":
            c.execute(delete(db.steps).where(db.steps.c.run_id == rid))
        c.execute(
            db.runs.update()
            .where(db.runs.c.id == rid)
            .values(
                status=status,
                stage=status.capitalize(),
                lease="",
                error="",
                until=0,
                updated=time.time(),
            )
        )
        db.emit(c, u["id"], status, r["kind"].capitalize() + " " + status, "Activity", rid)
    return {"ok": True}


@app.get("/api/export")
def export(u=Depends(auth.actor)):
    data = workspace(u)
    with db.engine.connect() as c:
        for kind in ("job", "document", "snapshot"):
            data[kind] = [
                {k: v for k, v in r.items() if k not in ("vector", "blob")}
                for r in db.rows(c, u["id"], kind)
            ]
    return JSONResponse(
        data, headers={"Content-Disposition": 'attachment; filename="meridian-workspace.json"'}
    )


class Erase(BaseModel):
    confirmation: Literal["DELETE WORKSPACE"]


@app.post("/api/erase")
def erase(v: Erase, u=Depends(auth.actor)):
    o = u["id"]
    with db.tx() as c:
        if any(a["status"] == "sending" for a in db.rows(c, o, "delivery")):
            raise ValueError(
                "A delivery is in flight. Retry erasure once its attempt has finished."
            )
        docs = db.rows(c, o, "document") + db.rows(c, o, "artifact")
        for table in (db.steps,):
            c.execute(
                delete(table).where(
                    table.c.run_id.in_(select(db.runs.c.id).where(db.runs.c.owner == o))
                )
            )
        for table in (db.records, db.runs, db.events):
            c.execute(delete(table).where(table.c.owner == o))
        if db.engine.dialect.name == "postgresql":
            from sqlalchemy import text

            c.execute(text("DELETE FROM passage_search WHERE owner=:owner"), {"owner": o})
        privacy.enqueue(c, o, docs)
        domain.blob_write("erased", o + ".json", json.dumps({"at": time.time()}).encode())
        db.emit(c, o, "privacy", "Workspace data erased", "Profile")
    privacy.sweep()
    return {"ok": True}


if (BASE / "web/dist").is_dir():
    app.mount("/", StaticFiles(directory=BASE / "web/dist", html=True), name="web")
