import logging
import time
from sqlalchemy import delete, select
from . import db, domain


def enqueue(c, owner, files):
    for item in files:
        path = item["blob"]
        key = db.stable(owner, "purge", path)
        if not c.execute(select(db.purges.c.id).where(db.purges.c.id == key)).first():
            c.execute(
                db.purges.insert().values(
                    id=key, owner=owner, path=path, attempt=0, due=time.time()
                )
            )


def sweep(limit=50):
    with db.engine.connect() as c:
        todo = (
            c.execute(select(db.purges).where(db.purges.c.due <= time.time()).limit(limit))
            .mappings()
            .all()
        )
    for r in todo:
        try:
            domain.blob_remove(r["owner"], r["path"])
            with db.tx() as c:
                c.execute(delete(db.purges).where(db.purges.c.id == r["id"]))
        except Exception as e:
            logging.getLogger("meridian.privacy").warning(
                "Blob purge deferred (%s)", type(e).__name__
            )
            with db.tx() as c:
                c.execute(
                    db.purges.update()
                    .where(db.purges.c.id == r["id"])
                    .values(
                        attempt=r["attempt"] + 1,
                        due=time.time() + min(3600, 2 ** min(r["attempt"] + 1, 10)),
                    )
                )
