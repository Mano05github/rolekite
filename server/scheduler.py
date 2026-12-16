"""Enqueue due searches once; suitable for a scheduled Container Apps Job."""

from . import db, worker

if __name__ == "__main__":
    db.init()
    with db.tx() as connection:
        worker.schedule(connection)
