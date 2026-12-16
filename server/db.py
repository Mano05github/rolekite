"""Persistence shared by the API, scheduler and LangGraph worker."""

import hashlib
import json
import os
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import (
    Column,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    create_engine,
    event,
    select,
)
from sqlalchemy.pool import NullPool

DATA = Path(os.getenv("MERIDIAN_DATA", ".meridian")).resolve()
DATA.mkdir(parents=True, exist_ok=True)
URL = os.getenv("DATABASE_URL", f"sqlite:///{(DATA / 'workspace.db').as_posix()}")
engine = create_engine(URL, poolclass=NullPool, pool_pre_ping=True)
meta = MetaData()


def col(name, type_=String, **kw):
    return Column(name, type_, nullable=False, **kw)


users = Table(
    "users",
    meta,
    col("id", primary_key=True),
    col("email", unique=True),
    col("password"),
    col("role"),
    col("created", Float),
)
sessions = Table(
    "sessions",
    meta,
    col("token", primary_key=True),
    Column("owner", ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    col("expires", Float),
)
records = Table(
    "records",
    meta,
    col("id", primary_key=True),
    Column("owner", ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    col("kind"),
    col("value", JSON),
    col("revision", Integer),
    col("created", Float),
    col("updated", Float),
)
Index("records_workspace_kind", records.c.owner, records.c.kind, records.c.updated)
runs = Table(
    "runs",
    meta,
    col("id", primary_key=True),
    col("owner"),
    col("kind"),
    col("command_key"),
    col("fingerprint"),
    col("payload", JSON),
    col("bindings", JSON),
    col("status"),
    col("stage"),
    col("error", Text),
    col("lease"),
    col("until", Float),
    col("attempt", Integer),
    col("created", Float),
    col("updated", Float),
    UniqueConstraint("owner", "command_key"),
)
Index("claimable_runs", runs.c.status, runs.c.until, runs.c.created)
steps = Table(
    "run_steps",
    meta,
    col("run_id", primary_key=True),
    col("node", primary_key=True),
    col("value", JSON),
)
events = Table(
    "events",
    meta,
    Column("seq", Integer, primary_key=True, autoincrement=True),
    col("owner"),
    col("run_id"),
    col("stage"),
    col("summary", Text),
    col("target"),
    col("at", Float),
)
Index("events_owner_seq", events.c.owner, events.c.seq)
configs = Table(
    "model_revisions",
    meta,
    col("id", primary_key=True),
    col("value", JSON),
    col("secret_ref"),
    col("probe"),
    col("detail"),
    col("created", Float),
)
bindings = Table(
    "model_bindings",
    meta,
    col("purpose", primary_key=True),
    col("config_id"),
    col("revision", Integer),
)
settings = Table("platform_settings", meta, col("name", primary_key=True), col("value"))
usage = Table(
    "model_usage",
    meta,
    col("id", primary_key=True),
    col("config_id"),
    col("purpose"),
    col("tokens", Integer),
    col("elapsed", Float),
    col("at", Float),
)
purges = Table(
    "blob_purges",
    meta,
    col("id", primary_key=True),
    col("owner"),
    col("path"),
    col("attempt", Integer),
    col("due", Float),
)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def sqlite_options(db, _):
        db.execute("PRAGMA busy_timeout=20000")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")


def init():
    with tx() as c:
        meta.create_all(c)
        from . import search

        search.setup(c)
        if not c.execute(select(settings.c.name).where(settings.c.name == "schema")).first():
            c.execute(settings.insert().values(name="schema", value="1"))


@contextmanager
def tx():
    with engine.connect() as c:
        if engine.dialect.name == "sqlite":
            c.exec_driver_sql("BEGIN IMMEDIATE")
        else:
            c.begin()
            # Serialize short domain mutations, including first-admin registration.
            c.exec_driver_sql("SELECT pg_advisory_xact_lock(8694317)")
        try:
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise


def uid():
    return uuid.uuid4().hex


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def stable(owner, kind, key):
    return digest([owner, kind, key])[:32]


def emit(c, owner, stage, summary, target="", run_id=""):
    c.execute(
        events.insert().values(
            owner=owner, stage=stage, summary=summary, target=target, run_id=run_id, at=time.time()
        )
    )


def unpack(r):
    return {**r["value"], "id": r["id"], "rev": r["revision"], "updated": r["updated"]}


def rows(c, owner, kind):
    q = (
        select(records)
        .where(records.c.owner == owner, records.c.kind == kind)
        .order_by(records.c.updated.desc())
    )
    return [unpack(r) for r in c.execute(q).mappings()]


def one(c, owner, kind, rid):
    q = select(records).where(records.c.owner == owner, records.c.kind == kind, records.c.id == rid)
    r = c.execute(q).mappings().first()
    if not r:
        raise LookupError("Record unavailable.")
    return unpack(r)


def put(c, owner, kind, val, rid=None, expected=None):
    rid = rid or uid()
    existing = c.execute(select(records).where(records.c.id == rid)).mappings().first()
    if existing and (existing["owner"] != owner or existing["kind"] != kind):
        raise LookupError("Record unavailable.")
    version = existing["revision"] if existing else 0
    if expected is not None and version != expected:
        raise ValueError("This record changed. Refresh and review the current version.")
    clean = {k: v for k, v in val.items() if k not in ("id", "rev", "updated")}
    now = time.time()
    if existing:
        c.execute(
            records.update()
            .where(records.c.id == rid)
            .values(value=clean, revision=version + 1, updated=now)
        )
    else:
        c.execute(
            records.insert().values(
                id=rid, owner=owner, kind=kind, value=clean, revision=1, created=now, updated=now
            )
        )
    return rid


def manifest(c):
    from .models import PURPOSES

    chosen = dict(c.execute(select(bindings.c.purpose, bindings.c.config_id)).all())
    default = chosen.pop("all", None)
    if default:
        for purpose in PURPOSES:
            if purpose != "embeddings":
                chosen.setdefault(purpose, default)
        return chosen
    if chosen.get("chat"):
        details = c.execute(
            select(configs.c.detail).where(configs.c.id == chosen["chat"])
        ).scalar_one_or_none()
        if details and "structured JSON" in details:
            chosen["_structured"] = chosen["chat"]
    return chosen


def purge_removed_models(c):
    retired = dict(
        c.execute(
            select(configs.c.id, configs.c.value["capability"].as_string()).where(
                configs.c.probe == "deleted"
            )
        ).all()
    )
    if not retired:
        return
    pending = c.execute(
        select(runs.c.bindings, runs.c.kind, runs.c.status).where(runs.c.status != "done")
    )
    protected = set()
    for pins, kind, status in pending:
        protected.update(pins.values())
        if kind == "chat" and status == "running":
            # A query may already have read an older live embedding generation.
            protected.update(
                cid for cid, capability in retired.items() if capability == "embeddings"
            )
    removable = retired.keys() - protected
    if removable:
        c.execute(configs.delete().where(configs.c.id.in_(removable)))


def enqueue(c, owner, kind, payload, key):
    from .skillset import load

    f = digest([kind, payload])
    old = (
        c.execute(select(runs).where(runs.c.owner == owner, runs.c.command_key == key))
        .mappings()
        .first()
    )
    if old:
        if old["fingerprint"] != f:
            raise ValueError("This command key already belongs to a different request.")
        return old["id"]
    rid = uid()
    now = time.time()
    c.execute(
        runs.insert().values(
            id=rid,
            owner=owner,
            kind=kind,
            command_key=key,
            fingerprint=f,
            payload=payload,
            bindings={**manifest(c), "_skills": load()[1], "_graph": "1"},
            status="queued",
            stage="Queued",
            error="",
            lease="",
            until=0,
            attempt=0,
            created=now,
            updated=now,
        )
    )
    emit(c, owner, "queued", kind.title() + " queued", "Activity", rid)
    return rid
