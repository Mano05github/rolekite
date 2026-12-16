"""Source imports are observations. A funding or launch signal never creates a vacancy."""

import csv
import io
from urllib.parse import urlsplit
from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel, Field
from . import auth, db, domain

router = APIRouter(prefix="/api")


@router.post("/companies/import")
def import_leads(file: UploadFile = File(...), u=Depends(auth.actor)):
    raw = file.file.read(512001)
    if len(raw) > 512000:
        raise ValueError("Use a CSV under 500 KB.")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if not {"name", "url", "signal"}.issubset(reader.fieldnames or []):
        raise ValueError(
            "CSV needs name, url and signal columns; origin and contact information are optional."
        )
    data = list(reader)
    if not 1 <= len(data) <= 250:
        raise ValueError("Import 1 to 250 companies per file.")
    prepared = []
    for i, r in enumerate(data, 2):
        name = (r.get("name") or "").strip()
        signal = (r.get("signal") or "").strip()
        if not name or not signal or len(name) > 150 or len(signal) > 10000:
            raise ValueError(f"Check the name and signal on row {i}.")
        url = domain.web_url(r.get("url", ""))
        contact = domain.web_url(r.get("contact_url", ""), True)
        if contact and urlsplit(contact).hostname not in ("linkedin.com", "www.linkedin.com"):
            raise ValueError(f"Unexpected contact URL on row {i}.")
        prepared.append(
            {
                "name": name,
                "url": url,
                "signal": signal,
                "origin": (r.get("origin") or "Other")[:120],
                "contact_name": (r.get("contact_name") or "")[:140],
                "contact_url": contact,
            }
        )
    o = u["id"]
    count = 0
    with db.tx() as c:
        for item in prepared:
            rid = db.stable(
                o, "company", item["name"].casefold() + "|" + urlsplit(item["url"]).hostname
            )
            try:
                old = db.one(c, o, "company", rid)
            except LookupError:
                old = {}
            if old and all(old.get(k) == v for k, v in item.items()):
                continue
            db.put(
                c,
                o,
                "company",
                {
                    **old,
                    **item,
                    "status": old.get("status", "Researching"),
                    "history": old.get("history", []),
                },
                rid,
            )
            db.enqueue(c, o, "research", {"id": rid}, "csv/" + rid + "/" + db.digest(item))
            count += 1
        db.emit(c, o, "import", f"Imported {count} company leads", "Companies")
    return {"imported": count}


class Screening(BaseModel):
    rev: int
    answers: dict[str, str] = Field(max_length=30)


@router.put("/applications/{rid}/answers")
def answers(rid: str, v: Screening, u=Depends(auth.actor)):
    o = u["id"]
    if any(not k.strip() or len(k) > 400 or len(a) > 4000 for k, a in v.answers.items()):
        raise ValueError("Invalid screening question or answer.")
    with db.tx() as c:
        pkt = db.one(c, o, "application", rid)
        if pkt["status"] not in ("Awaiting review", "Approved"):
            raise ValueError("Only a current undelivered packet can be edited.")
        updated = {
            **pkt,
            "answers": v.answers,
            "status": "Awaiting review",
            "approved_at": None,
            "approved_by": None,
        }
        updated["digest"] = db.digest(
            {
                k: updated.get(k)
                for k in (
                    "job_id",
                    "job_hash",
                    "profile_id",
                    "profile_rev",
                    "destination",
                    "artifacts",
                    "lines",
                    "letter",
                    "answers",
                )
            }
        )
        db.put(c, o, "application", updated, rid, v.rev)
        db.emit(c, o, "review", "Screening answers revised; review required", "Applications/" + rid)
    return {"ok": True}


@router.get("/jobs/{rid}")
def job_detail(rid: str, u=Depends(auth.actor)):
    with db.engine.connect() as c:
        j = db.one(c, u["id"], "job", rid)
        snapshots = [
            {"id": x["id"], "updated": x["updated"], "url": x["url"], "posting": x["posting"]}
            for x in db.rows(c, u["id"], "snapshot")
            if x["job_id"] == rid
        ][:5]
    return {**j, "history": snapshots}


@router.get("/jobs")
def job_page(
    q: str = "",
    eligibility: str = "",
    saved: bool = False,
    cursor: str = "",
    limit: int = 50,
    u=Depends(auth.actor),
):
    if not 1 <= limit <= 100:
        raise ValueError("Page size must be between 1 and 100.")
    with db.engine.connect() as c:
        jobs = db.rows(c, u["id"], "job")

    def visible(j):
        if saved and not j["saved"]:
            return False
        if eligibility == "Closed" and j.get("open", True):
            return False
        if eligibility not in ("", "Closed") and (
            j["eligibility"] != eligibility or not j.get("open", True)
        ):
            return False
        return q.casefold() in (j["title"] + " " + j["company"]).casefold()

    jobs = sorted(
        (j for j in jobs if visible(j)),
        key=lambda j: (
            not j.get("open", True),
            j["eligibility"] != "Eligible",
            -j.get("rank", 0),
            j["id"],
        ),
    )
    start = next((i + 1 for i, j in enumerate(jobs) if j["id"] == cursor), 0)
    part = jobs[start : start + limit]
    return {
        "items": [{k: v for k, v in j.items() if k not in ("posting", "citations")} for j in part],
        "total": len(jobs),
        "next": part[-1]["id"] if start + limit < len(jobs) else None,
    }
