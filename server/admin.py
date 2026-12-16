import time
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import func, select
from . import db, models
from .auth import admin

router = APIRouter(prefix="/api/admin", dependencies=[Depends(admin)])


class ConfigForm(BaseModel):
    label: str = Field(min_length=1, max_length=100)
    provider: Literal["azure-dated", "azure-v1", "openai-compatible"]
    endpoint: str = Field(max_length=500)
    deployment: str = Field(min_length=1, max_length=128)
    api_version: str = Field(default="", max_length=45)
    auth: Literal["key", "identity"] = "key"
    api_key: SecretStr | None = None
    previous: str = ""
    capability: Literal["chat", "embeddings"] = "chat"


class Activate(BaseModel):
    purpose: str
    expected: int = 0
    expected_bindings: dict[str, int] | None = None


class DeleteDeployment(BaseModel):
    expected_bindings: dict[str, int] = Field(default_factory=dict)


def audit(c, user, summary):
    db.emit(c, "__admin__", "admin", summary, "Settings", user["id"])


@router.get("/models")
def listing():
    with db.engine.connect() as c:
        recs = c.execute(
            select(db.configs)
            .where(db.configs.c.probe != "deleted")
            .order_by(db.configs.c.created.desc())
        ).mappings()
        items = [
            {
                **{k: v for k, v in r["value"].items() if k != "monthly_tokens"},
                "id": r["id"],
                "configured": bool(r["secret_ref"]) or r["value"]["auth"] == "identity",
                "probe": r["probe"],
                "detail": r["detail"],
            }
            for r in recs
        ]
        binds = [dict(r) for r in c.execute(select(db.bindings)).mappings()]
        from datetime import datetime, timezone

        start = (
            datetime.now(timezone.utc)
            .replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            .timestamp()
        )
        counts = dict(
            c.execute(
                select(db.usage.c.config_id, func.sum(db.usage.c.tokens))
                .where(db.usage.c.at >= start)
                .group_by(db.usage.c.config_id)
            ).all()
        )
        log = [
            {"summary": r.summary, "at": r.at}
            for r in c.execute(
                select(db.events.c.summary, db.events.c.at)
                .where(db.events.c.owner == "__admin__")
                .order_by(db.events.c.seq.desc())
                .limit(30)
            )
        ]
    return {
        "configs": items,
        "bindings": binds,
        "usage": counts,
        "audit": log,
        "purposes": models.PURPOSES,
    }


@router.post("/models")
def save(v: ConfigForm, u=Depends(admin)):
    conf = models.check_config(v.model_dump(exclude={"api_key", "previous"}))
    secret = ""
    if v.auth == "identity" and not v.provider.startswith("azure"):
        raise ValueError("Managed identity needs an Azure adapter.")
    if v.api_key and v.api_key.get_secret_value().strip():
        secret = models.store_secret(v.api_key.get_secret_value().strip())
    elif v.previous and v.auth == "key":
        old, ref = models.read_config(v.previous)
        if old["endpoint"] != conf["endpoint"] or old["provider"] != conf["provider"]:
            raise ValueError("Enter a new key when changing endpoints or adapters.")
        secret = ref
    if v.auth == "key" and not secret:
        raise ValueError("Enter an API key.")
    rid = db.uid()
    with db.tx() as c:
        c.execute(
            db.configs.insert().values(
                id=rid,
                value=conf,
                secret_ref=secret,
                probe="untested",
                detail="",
                created=time.time(),
            )
        )
        audit(c, u, "Created deployment revision for " + v.label)
    return {"id": rid}


@router.post("/models/{cid}/test")
def probe(cid: str, u=Depends(admin)):
    conf, ref = models.read_config(cid)
    ok = True
    try:
        if conf["capability"] == "embeddings":
            dims = len(models.embed(cid, ["Meridian synthetic connection test"])[0])
            msg = f"Embedding probe passed · {dims} dimensions"
        else:
            res = models.request(
                conf,
                ref,
                "probe",
                {"messages": [{"role": "user", "content": "Return only the word READY."}]},
            )
            if not res.get("choices", [{}])[0].get("message", {}).get("content"):
                raise ValueError("The deployment did not return chat text.")
            msg = "Chat completion probe passed"
            try:
                import json

                result = models.request(
                    conf,
                    ref,
                    "probe",
                    {
                        "messages": [
                            {
                                "role": "user",
                                "content": "Return a JSON object with the boolean field supported set to true.",
                            }
                        ],
                        "response_format": {"type": "json_object"},
                    },
                )
                if json.loads(result["choices"][0]["message"]["content"]).get("supported") is True:
                    msg = "Chat and structured JSON probes passed"
            except (ValueError, KeyError, IndexError, AttributeError):
                pass
    except (ValueError, KeyError, IndexError) as e:
        ok = False
        msg = str(e)[:240]
    with db.tx() as c:
        updated = c.execute(
            db.configs.update()
            .where(db.configs.c.id == cid, db.configs.c.probe != "deleted")
            .values(probe="passed" if ok else "failed", detail=msg)
        )
        if not updated.rowcount:
            raise HTTPException(404, "This deployment has been deleted.")
        audit(c, u, ("Passed" if ok else "Failed") + " connection test · " + conf["label"])
    return {"ok": ok, "detail": msg}


@router.post("/models/{cid}/activate")
def activate(cid: str, v: Activate, u=Depends(admin)):
    if v.purpose != "all" and v.purpose not in models.PURPOSES:
        raise ValueError("Unknown assignment.")
    with db.tx() as c:
        row = c.execute(select(db.configs).where(db.configs.c.id == cid)).mappings().first()
        if not row or row["probe"] != "passed":
            raise ValueError("Test this revision successfully before activation.")
        if (v.purpose == "embeddings") != (row["value"]["capability"] == "embeddings"):
            raise ValueError("Deployment capability does not match this assignment.")
        if v.purpose not in ("embeddings", "chat") and "structured JSON" not in row["detail"]:
            raise ValueError("This agent requires a successful structured JSON probe.")
        if v.purpose == "all":
            roles = db.bindings.c.purpose != "embeddings"
            previous = dict(
                c.execute(select(db.bindings.c.purpose, db.bindings.c.revision).where(roles)).all()
            )
            if previous != (v.expected_bindings or {}):
                raise HTTPException(409, "Assignments changed. Reopen the dialog to review them.")
            c.execute(db.bindings.delete().where(roles, db.bindings.c.purpose != "all"))
        old = (
            c.execute(select(db.bindings).where(db.bindings.c.purpose == v.purpose))
            .mappings()
            .first()
        )
        rev = old["revision"] if old else 0
        if v.expected != rev:
            raise HTTPException(409, "Assignment has changed. Refresh Settings.")
        if old:
            c.execute(
                db.bindings.update()
                .where(db.bindings.c.purpose == v.purpose)
                .values(config_id=cid, revision=rev + 1)
            )
        else:
            c.execute(db.bindings.insert().values(purpose=v.purpose, config_id=cid, revision=1))
        audit(
            c,
            u,
            "Assigned "
            + row["value"]["label"]
            + " to "
            + ("all AI tasks" if v.purpose == "all" else v.purpose),
        )
        if v.purpose == "embeddings":
            for uid in c.execute(select(db.users.c.id)).scalars():
                db.enqueue(c, uid, "index", {}, "embedding/" + cid + "/" + str(rev + 1))
    return {"ok": True, "revision": rev + 1}


@router.delete("/models/{cid}")
def delete_deployment(cid: str, v: DeleteDeployment | None = None, u=Depends(admin)):
    with db.tx() as c:
        row = c.execute(select(db.configs).where(db.configs.c.id == cid)).mappings().first()
        if not row or row["probe"] == "deleted":
            return {"ok": True}
        assigned = db.bindings.c.config_id == cid
        current = dict(
            c.execute(select(db.bindings.c.purpose, db.bindings.c.revision).where(assigned)).all()
        )
        if current != (v.expected_bindings if v else {}):
            raise HTTPException(409, "Assignments changed. Reopen the dialog to review them.")
        c.execute(db.bindings.delete().where(assigned))

        # New searches immediately fall back to lexical retrieval if this index loses its model.
        generations = select(db.records.c.id).where(
            db.records.c.kind == "index", db.records.c.value["model"].as_string() == cid
        )
        c.execute(
            db.records.delete().where(
                db.records.c.kind == "active_index",
                db.records.c.value["generation"].as_string().in_(generations),
            )
        )
        c.execute(db.configs.update().where(db.configs.c.id == cid).values(probe="deleted"))
        db.purge_removed_models(c)
        audit(c, u, "Deleted deployment revision · " + row["value"]["label"])
    return {"ok": True}
