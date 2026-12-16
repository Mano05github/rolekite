import logging
import os
import threading
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy import and_, or_, select
from . import agents, db, privacy

log = logging.getLogger("meridian.worker")
LEASE = 100


def schedule(c):
    today = datetime.now(ZoneInfo("Asia/Kolkata"))
    for r in c.execute(
        select(db.records.c.owner, db.records.c.value).where(db.records.c.kind == "preferences")
    ).mappings():
        p = r["value"]
        if p.get("daily") and today.strftime("%H:%M") >= p.get("time", "08:00"):
            db.enqueue(c, r["owner"], "discovery", {}, "daily/" + today.date().isoformat())
            if os.getenv("MERIDIAN_PRODUCTHUNT_TOKEN"):
                db.enqueue(
                    c, r["owner"], "startups", {}, "daily-launches/" + today.date().isoformat()
                )


def claim(interactive=False):
    now = time.time()
    with db.tx() as c:
        q = select(db.runs).where(
            or_(
                db.runs.c.status == "queued",
                and_(db.runs.c.status == "running", db.runs.c.until < now),
            )
        )
        if interactive:
            q = q.where(db.runs.c.kind.in_(("chat", "intake", "packet")))
        q = q.order_by(db.runs.c.created).limit(1)
        row = c.execute(q).mappings().first()
        if not row:
            return None
        ctx = dict(row)
        ctx["lease"] = db.uid()
        c.execute(
            db.runs.update()
            .where(db.runs.c.id == ctx["id"])
            .values(
                status="running",
                lease=ctx["lease"],
                until=now + LEASE,
                attempt=ctx["attempt"] + 1,
                updated=now,
            )
        )
        return ctx


def locked(ctx):
    return and_(
        db.runs.c.id == ctx["id"], db.runs.c.lease == ctx["lease"], db.runs.c.status == "running"
    )


def process(ctx):
    finished = threading.Event()

    def beat():
        while not finished.wait(22):
            with db.tx() as c:
                if not c.execute(
                    db.runs.update().where(locked(ctx)).values(until=time.time() + LEASE)
                ).rowcount:
                    return

    heart = threading.Thread(target=beat, daemon=True)
    heart.start()

    def step(name, fn, commit, values):
        with db.tx() as c:
            if not c.execute(select(db.runs.c.id).where(locked(ctx))).first():
                raise ValueError("Run no longer active.")
            old = c.execute(
                select(db.steps.c.value).where(
                    db.steps.c.run_id == ctx["id"], db.steps.c.node == name
                )
            ).scalar_one_or_none()
            if old is not None:
                return {**values, **old}
            c.execute(db.runs.update().where(locked(ctx)).values(stage=name, updated=time.time()))
            db.emit(c, ctx["owner"], "working", name, "Activity", ctx["id"])
        output = fn(ctx, values)
        merged = {**values, **output}
        with db.tx() as c:
            if not c.execute(select(db.runs.c.id).where(locked(ctx))).first():
                raise ValueError("Run no longer active.")
            if commit:
                commit(ctx, merged, c)
            c.execute(db.steps.insert().values(run_id=ctx["id"], node=name, value=output))
        return merged

    status = "done"
    error = ""
    try:
        agents.execute(ctx, step)
    except (ValueError, LookupError) as e:
        status = "failed"
        error = str(e)[:350]
    except Exception as e:
        status = "failed"
        error = "The workflow could not finish. Check the input or provider and retry."
        log.error("Run %s failed (%s)", ctx["id"], type(e).__name__)
    finally:
        finished.set()
    with db.tx() as c:
        if status == "done" and ctx["kind"] == "discovery":
            source_result = c.execute(
                select(db.steps.c.value).where(
                    db.steps.c.run_id == ctx["id"], db.steps.c.node == "Check employer boards"
                )
            ).scalar_one_or_none()
            if source_result and source_result.get("failures"):
                status = "partial"
            analysis = c.execute(
                select(db.steps.c.value).where(
                    db.steps.c.run_id == ctx["id"], db.steps.c.node == "Evaluate openings"
                )
            ).scalar_one_or_none()
            if analysis and analysis.get("enrichment_warnings"):
                status = "partial"
        if c.execute(
            db.runs.update()
            .where(locked(ctx))
            .values(
                status=status, error=error, stage=status.capitalize(), updated=time.time(), until=0
            )
        ).rowcount:
            db.emit(
                c,
                ctx["owner"],
                status,
                error or (ctx["kind"].capitalize() + " " + status),
                "Activity",
                ctx["id"],
            )


def loop(stop, interactive=False):
    nxt = 0
    while not stop.is_set():
        try:
            if not interactive and time.monotonic() >= nxt:
                with db.tx() as c:
                    db.purge_removed_models(c)
                    if os.getenv("MERIDIAN_EXTERNAL_SCHEDULER") != "1":
                        schedule(c)
                privacy.sweep()
                nxt = time.monotonic() + 60
            job = claim(interactive)
            if job:
                process(job)
                continue
        except Exception as e:
            log.error("Worker iteration failed (%s)", type(e).__name__)
        stop.wait(0.65)


if __name__ == "__main__":
    db.init()
    stop = threading.Event()
    threading.Thread(target=loop, args=(stop, True), daemon=True).start()
    loop(stop)
