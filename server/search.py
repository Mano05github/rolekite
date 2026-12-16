"""Versioned embedding generations. PostgreSQL uses native full text and pgvector."""

import json
from sqlalchemy import text
from . import db, domain


def setup(c):
    if db.engine.dialect.name != "postgresql":
        return
    c.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
    c.exec_driver_sql("""CREATE TABLE IF NOT EXISTS passage_search (
        owner text NOT NULL, generation text NOT NULL, claim_id text NOT NULL,
        content text NOT NULL, embedding vector NOT NULL, PRIMARY KEY(owner,generation,claim_id))""")
    c.exec_driver_sql(
        "CREATE INDEX IF NOT EXISTS passage_search_words ON passage_search USING gin(to_tsvector('simple',content))"
    )


def activate(c, owner, profile, revision, cid, pairs):
    docs = db.rows(c, owner, "document")
    active = next((d for d in docs if d["status"] == "active"), None)
    if (
        not active
        or active["id"] != profile
        or active["rev"] != revision
        or db.manifest(c).get("embeddings") != cid
    ):
        return
    generation = db.stable(owner, "index", [profile, revision, cid])
    claims = {x["id"]: x for x in db.rows(c, owner, "claim") if x["document_id"] == profile}
    if {i for i, _ in pairs} != set(claims):
        return
    if db.engine.dialect.name == "postgresql":
        c.execute(
            text("DELETE FROM passage_search WHERE owner=:o AND generation=:g"),
            {"o": owner, "g": generation},
        )
        for rid, v in pairs:
            c.execute(
                text(
                    "INSERT INTO passage_search(owner,generation,claim_id,content,embedding) VALUES(:o,:g,:i,:t,CAST(:v AS vector))"
                ),
                {
                    "o": owner,
                    "g": generation,
                    "i": rid,
                    "t": claims[rid]["text"],
                    "v": json.dumps(v),
                },
            )
    db.put(
        c,
        owner,
        "index",
        {
            "model": cid,
            "profile": profile,
            "profile_rev": revision,
            "vectors": dict(pairs) if db.engine.dialect.name == "sqlite" else {},
        },
        generation,
    )
    db.put(
        c,
        owner,
        "active_index",
        {"generation": generation},
        db.stable(owner, "active_index", "current"),
    )


def current(c, owner):
    active = db.rows(c, owner, "active_index")
    if not active:
        return None
    gen = db.one(c, owner, "index", active[0]["generation"])
    prof = db.one(c, owner, "document", gen["profile"])
    return gen if prof["status"] == "active" and prof["rev"] == gen["profile_rev"] else None


def fetch(query, passages, qvector, gen, owner):
    if not gen or not qvector:
        return domain.retrieve(query, passages)
    if db.engine.dialect.name == "sqlite":
        for p in passages:
            p["vector"] = gen["vectors"].get(p["id"], [])
            p["vector_model"] = gen["model"]
        return domain.retrieve(query, passages, qvector, gen["model"])
    base = " FROM passage_search WHERE owner=:o AND generation=:g "
    args = {"o": owner, "g": gen["id"], "q": query, "v": json.dumps(qvector)}
    with db.engine.connect() as c:
        lexical = (
            c.execute(
                text(
                    "SELECT claim_id"
                    + base
                    + "AND to_tsvector('simple',content) @@ plainto_tsquery('simple',:q) ORDER BY ts_rank(to_tsvector('simple',content),plainto_tsquery('simple',:q)) DESC LIMIT 20"
                ),
                args,
            )
            .scalars()
            .all()
        )
        vector = (
            c.execute(
                text(
                    "SELECT claim_id" + base + "ORDER BY embedding <=> CAST(:v AS vector) LIMIT 20"
                ),
                args,
            )
            .scalars()
            .all()
        )
    from collections import Counter

    lookup = {p["id"]: p for p in passages}
    ranks = Counter()
    for source in (lexical, vector, [p["id"] for p in domain.retrieve(query, passages)]):
        for rank, rid in enumerate(source, 1):
            if rid in lookup:
                ranks[rid] += 1 / (60 + rank)
    return [lookup[i] for i, _ in ranks.most_common(6)]
