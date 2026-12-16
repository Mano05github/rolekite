"""LangGraph nodes. Model outputs are suggestions; domain mutations use typed code."""

import json
import re
import time
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from . import db, domain, models, search, skillset, sources, startups, tracker


def invoke(ctx, role, payload):
    prompts, revision = skillset.load()
    if ctx["bindings"].get("_skills", revision) != revision:
        raise ValueError(
            "This run requires its original skill package. Start a new run with the current skills."
        )
    prompt = prompts[role]
    return models.complete(ctx["bindings"], role, prompt, json.dumps(payload, ensure_ascii=False))


def facts(owner):
    with db.engine.connect() as c:
        prof = next((d for d in db.rows(c, owner, "document") if d["status"] == "active"), None)
        claims = [r for r in db.rows(c, owner, "claim") if prof and r["document_id"] == prof["id"]]
    return prof, claims


def obj(owner, kind, rid):
    with db.engine.connect() as c:
        return db.one(c, owner, kind, rid)


def clean_answer(raw):
    if not raw:
        return {}
    try:
        v = json.loads(
            raw.strip().removeprefix("\x60\x60\x60json").removesuffix("\x60\x60\x60").strip()
        )
        return v if isinstance(v, dict) else {}
    except ValueError:
        return {}


def parse_cv(ctx, s):
    doc = obj(ctx["owner"], "document", ctx["payload"]["id"])
    return {
        "passages": domain.parse_document(doc["name"], domain.blob_read(ctx["owner"], doc["blob"]))
    }


def curate(ctx, s):
    lines = s["passages"]
    suggestion = clean_answer(
        invoke(
            ctx,
            "curation",
            {"passages": [{"n": i, "text": p["text"]} for i, p in enumerate(lines)][:180]},
        )
    )
    chosen = suggestion.get("claim_indices", [])
    if not isinstance(chosen, list):
        chosen = []
    ids = [i for i in chosen if type(i) is int and 0 <= i < len(lines)]
    return {
        "proposed": [
            {**p, "suggested": i in ids if ids else len(p["text"]) >= 12}
            for i, p in enumerate(lines)
        ]
    }


def publish_cv(ctx, s, c):
    d = db.one(c, ctx["owner"], "document", ctx["payload"]["id"])
    if d["status"] == "processing":
        db.put(
            c,
            ctx["owner"],
            "document",
            {**d, "status": "review", "passages": s["proposed"]},
            d["id"],
        )


def index_profile(ctx, s):
    prof, claims = facts(ctx["owner"])
    cid = ctx["bindings"].get("embeddings")
    if not prof:
        return {"profile": "", "vectors": []}
    vectors = []
    if cid:
        for start in range(0, len(claims), 32):
            batch = claims[start : start + 32]
            vectors.extend(
                zip([p["id"] for p in batch], models.embed(cid, [p["text"] for p in batch]))
            )
    return {"profile": prof["id"], "profile_rev": prof["rev"], "vectors": vectors, "index": cid}


def save_index(ctx, s, c):
    if s.get("index") and s["profile"]:
        search.activate(c, ctx["owner"], s["profile"], s["profile_rev"], s["index"], s["vectors"])


def collect(ctx, s):
    p = ctx["payload"]
    owner = ctx["owner"]
    alljobs = []
    fail = []
    success = []
    with db.engine.connect() as c:
        boards = db.rows(c, owner, "source")
        prior = db.rows(c, owner, "job")
    if "job" in p:
        return {"incoming": [p["job"]], "failures": [], "boards": []}
    if p.get("rematch"):
        return {"incoming": prior, "failures": [], "boards": []}
    for src in boards:
        try:
            alljobs += sources.fetch(src)
            success.append(src["id"])
        except Exception:
            fail.append(src["company"] + " board could not be refreshed")
    if not boards and not prior:
        fail.append("Add an employer board or import a posting in Jobs.")
    keys = {j["url"] for j in alljobs}
    alljobs.extend(j for j in prior if j["url"] not in keys and j.get("source_id") not in success)
    return {"incoming": alljobs, "failures": fail, "boards": success}


def analyze(ctx, s):
    _, claims = facts(ctx["owner"])
    with db.engine.connect() as c:
        prefs = db.rows(c, ctx["owner"], "preferences")
    focus = prefs[0].get("focus", "") if prefs else ""
    values = [domain.evaluate(j, claims, focus) for j in s["incoming"]]
    # Bound daily enrichment per workspace. Policy evaluation still covers every listing.
    candidates = (
        values[:1]
        if "job" in ctx["payload"]
        else sorted(
            (j for j in values if j.get("open", True) and j["eligibility"] != "Excluded"),
            key=lambda j: (j["eligibility"] == "Eligible", j["rank"]),
            reverse=True,
        )[:5]
    )
    warnings = []
    for j in candidates:
        try:
            detail = clean_answer(
                invoke(
                    ctx, "terms", {"posting": j["posting"][:14000], "decision": j["eligibility"]}
                )
            )
        except ValueError as exc:
            warnings.append("Model enrichment paused. " + str(exc))
            break
        quotes = detail.get("quotes", [])
        j["citations"] = (
            [q for q in quotes if isinstance(q, str) and q in j["posting"]][:4]
            if isinstance(quotes, list)
            else []
        )
        try:
            proof = (
                clean_answer(
                    invoke(
                        ctx,
                        "matching",
                        {
                            "requirements": j["requirements"],
                            "claims": [{"id": p["id"], "text": p["text"]} for p in claims[:60]],
                            "title": j["title"],
                        },
                    )
                )
                if claims
                else {}
            )
        except ValueError as exc:
            warnings.append("Portfolio matching paused. " + str(exc))
            break
        j["suggested_claims"] = (
            [i for i in proof.get("claim_ids", []) if i in {c["id"] for c in claims}]
            if isinstance(proof.get("claim_ids"), list)
            else []
        )
    return {"assessed": values, "enrichment_warnings": warnings}


def publish_jobs(ctx, s, c):
    owner = ctx["owner"]
    current = db.rows(c, owner, "job")
    by_url = {j["url"]: j for j in current}
    by_issuer = {
        (j["issuer"], j["external_id"]): j
        for j in current
        if j.get("issuer") and j.get("external_id")
    }
    seen = set()
    for j in s["assessed"]:
        ident = (j.get("issuer"), j.get("external_id"))
        old = by_issuer.get(ident) or by_url.get(j["url"]) or {}
        rid = old.get("id") or db.stable(owner, "job", j["url"])
        evidence_hash = db.digest([j["posting"], j["url"], j.get("country"), j["eligibility"]])
        val = {
            **old,
            **j,
            "saved": old.get("saved", False),
            "open": True
            if ctx["payload"].get("job") or j.get("source_id") in s["boards"]
            else j.get("open", True),
            "hash": evidence_hash,
            "seen": time.time()
            if ctx["payload"].get("job") or j.get("source_id") in s["boards"]
            else old.get("seen", time.time()),
        }
        db.put(c, owner, "job", val, rid)
        if old.get("hash") != evidence_hash:
            db.put(
                c,
                owner,
                "snapshot",
                {"job_id": rid, "posting": j["posting"], "url": j["url"], "hash": evidence_hash},
                db.stable(owner, "snapshot", rid + evidence_hash),
            )
        seen.add(rid)
        by_url[j["url"]] = {**val, "id": rid}
        by_issuer[ident] = {**val, "id": rid} if all(ident) else {}
    for j in current:
        if j.get("source_id") in s["boards"] and j["id"] not in seen and j.get("open", True):
            db.put(c, owner, "job", {**j, "open": False}, j["id"])
    for msg in [*s["failures"], *s.get("enrichment_warnings", [])]:
        db.emit(c, owner, "partial", msg, "Jobs", ctx["id"])
    db.emit(c, owner, "discovery", f"Reviewed {len(seen)} openings.", "Jobs", ctx["id"])


def evidence(ctx, s):
    p = ctx["payload"]
    o = ctx["owner"]
    query = p["question"]
    prof, claims = facts(o)
    with db.engine.connect() as c:
        jobs = db.rows(c, o, "job")
        apps = db.rows(c, o, "application")
    selected = next((j for j in jobs if j["id"] == p.get("job_id")), None)
    employer_jobs = []
    if not selected:
        employer_jobs = [
            j
            for j in jobs
            if j.get("company")
            and re.search(r"(?<!\w)" + re.escape(j["company"]) + r"(?!\w)", query, re.I)
        ]
        named = [j for j in employer_jobs if j["title"].casefold() in query.casefold()]
        candidates = named or employer_jobs
        if len(candidates) == 1:
            selected = candidates[0]
    use_profile = bool(re.search(r"\b(my|mine|cv|resume|résumé|profile|my fit)\b", query, re.I))
    eligible = [j for j in jobs if j["eligibility"] == "Eligible" and j.get("open", True)]
    passages = (
        [
            {
                "text": p["text"],
                "label": p["anchor"],
                "target": "Profile",
                "id": p["id"],
                "vector": p.get("vector"),
                "vector_model": p.get("vector_model"),
            }
            for p in claims
        ]
        if use_profile
        else []
    )
    use_jobs = bool(
        selected
        or re.search(
            r"\b(openings?|postings?|my shortlist|my search|saved jobs|my jobs)\b", query, re.I
        )
    )
    relevant_jobs = [selected] if selected else employer_jobs or (jobs[:50] if use_jobs else [])
    for j in relevant_jobs:
        passages.append(
            {
                "text": j["posting"][:2500],
                "label": j["company"] + " · " + j["title"],
                "target": "Jobs/" + j["id"],
                "id": j["id"],
            }
        )
    with db.engine.connect() as c:
        gen = search.current(c, o) if use_profile else None
    qvector = models.embed(gen["model"], [query])[0] if gen else None
    hits = search.fetch(query, passages, qvector, gen, o)
    if selected and not any(x["id"] == selected["id"] for x in hits):
        hits = [passages[-1], *hits][:6]
    return {
        "citations": [
            {k: v for k, v in h.items() if k in ("text", "label", "target", "id")} for h in hits
        ],
        "counts": {
            "open": len([j for j in jobs if j.get("open", True)]),
            "eligible": len(eligible),
            "saved": sum(bool(j.get("saved")) for j in jobs),
            "applied": sum(
                a["status"] in ("Applied", "Interview", "Offer", "Rejected", "Withdrawn")
                and a.get("attested") is not None
                for a in apps
            ),
        },
        "job": selected["id"] if selected else "",
    }


def answer(ctx, s):
    q = ctx["payload"]["question"]
    cit = s["citations"]
    stats = s["counts"]
    owner = ctx["owner"]
    action = ""
    arg = ""
    command = not re.match(
        r"^\s*(how|why|what|when|where|should I|if I|could I|explain|do not|don't)\b", q, re.I
    )
    if command and re.search(
        r"\b(find|discover|search|refresh|run)\b.*\b(jobs|openings|search|boards)\b", q, re.I
    ):
        action = "discovery"
        txt = "I queued a search of your configured boards. Follow its progress in Activity."
    elif command and re.search(
        r"\b(prepare|draft|apply|submit)\b.*\b(application|packet|role|job|there|this)\b", q, re.I
    ):
        if s["job"]:
            action = "packet"
            arg = s["job"]
            txt = "I queued a draft for this opening. Review its evidence and destination in Applications."
        else:
            txt = "Choose an opening in Jobs, then select Ask about this role so I can prepare the right application."
    elif (ledger_answer := tracker.read(owner, q)) is not None and not ctx["payload"].get("job_id"):
        txt, cit = ledger_answer
    elif re.search(r"\b(how many|count|number of)\b", q, re.I) and re.search(
        r"\b(applications?|jobs?|openings?|saved|eligible|applied)\b", q, re.I
    ):
        txt = f"Your workspace has {stats['open']} open listings, {stats['eligible']} confirmed eligible, {stats['saved']} saved and {stats['applied']} recorded as applied."
    else:
        with db.engine.connect() as c:
            history = (
                sorted(db.rows(c, owner, "message"), key=lambda m: m["updated"])[-6:] if cit else []
            )
        txt = invoke(
            ctx,
            "chat",
            {
                "question": q,
                "recent_turns": [{"role": m["role"], "text": m["text"][:1200]} for m in history],
                "records": stats,
                "passages": [{"ref": i + 1, "text": x["text"]} for i, x in enumerate(cit)],
            },
        )
        if txt:
            refs = [int(i) for i in re.findall(r"\[(\d+)\]", txt)]
            if any(i < 1 or i > len(cit) for i in refs) or (
                cit
                and not refs
                and re.search(r"\b(my|cv|eligible|pay|salary|this role)\b", q, re.I)
            ):
                txt = (
                    "The answer could not be tied to a source. Review the available passages below."
                )
        elif cit:
            txt = "Relevant workspace evidence:\n\n" + "\n\n".join(
                f"[{i + 1}] {x['text'][:500]}" for i, x in enumerate(cit[:3])
            )
        else:
            txt = "There is no matching workspace evidence. For open-ended career advice, activate a chat deployment in Settings."
    return {"reply": txt, "action": action, "arg": arg, "citations": cit}


def save_reply(ctx, s, c):
    o = ctx["owner"]
    if s["action"]:
        db.enqueue(c, o, s["action"], {"id": s["arg"]} if s["arg"] else {}, ctx["id"] + "/action")
    db.put(
        c,
        o,
        "message",
        {"role": "assistant", "text": s["reply"], "citations": s["citations"], "run": ctx["id"]},
        db.stable(o, "message", ctx["id"]),
    )


def research(ctx, s):
    comp = obj(ctx["owner"], "company", ctx["payload"]["id"])
    prof, claims = facts(ctx["owner"])
    proof = next((x["text"] for x in claims if x.get("shareable")), None)
    packet = {
        "company": comp["name"],
        "signal": comp["signal"],
        "source": comp["url"],
        "proof": proof,
    }
    response = clean_answer(invoke(ctx, "research", packet))
    quotes = response.get("quotes", [])
    supported = (
        [x for x in quotes if isinstance(x, str) and x in comp["signal"]]
        if isinstance(quotes, list)
        else []
    )
    greeting = "Hello" + (" " + comp["contact_name"] if comp.get("contact_name") else "") + ","
    note = (
        greeting
        + " I came across "
        + comp["name"]
        + " and would like to connect about your engineering work."
    )
    follow = (
        proof + " " if proof else ""
    ) + "Does your team hire permanent employees working remotely from India?"
    return {
        "company_id": comp["id"],
        "quotes": supported,
        "note": note,
        "follow": follow,
        "profile_id": prof["id"] if prof else "",
    }


def save_research(ctx, s, c):
    o = ctx["owner"]
    comp = db.one(c, o, "company", s["company_id"])
    db.put(
        c,
        o,
        "company",
        {
            **comp,
            "note": s["note"],
            "follow": s["follow"],
            "quotes": s["quotes"],
            "profile_id": s["profile_id"],
        },
        comp["id"],
    )


def draft(ctx, s):
    o = ctx["owner"]
    j = obj(o, "job", ctx["payload"]["id"])
    prof, claims = facts(o)
    if not prof or not claims:
        raise ValueError("Confirm at least one CV claim in Profile & CV first.")
    if not j.get("open", True) or j["eligibility"] == "Excluded":
        raise ValueError("This opening is closed or excluded.")
    keyed = {p["id"]: p for p in claims}
    recommended = [v for v in j["requirements"].values() if v in keyed]
    model = clean_answer(
        invoke(
            ctx,
            "writing",
            {
                "job": j["title"],
                "posting": j["posting"][:6000],
                "approved": [{"id": i, "text": p["text"]} for i, p in keyed.items()][:80],
            },
        )
    )
    proposed = model.get("claim_ids", [])
    ids = list(
        dict.fromkeys(
            [i for i in proposed if isinstance(i, str) and i in keyed]
            if isinstance(proposed, list)
            else []
        )
    )
    ids = (ids or list(dict.fromkeys(recommended)) or list(keyed))[:12]
    body = [keyed[i]["text"] for i in ids]
    return {
        "job_id": j["id"],
        "job_hash": j["hash"],
        "profile_id": prof["id"],
        "profile_rev": prof["rev"],
        "title": j["title"],
        "company": j["company"],
        "destination": j["url"],
        "lines": body,
        "claim_ids": ids,
        "letter": "I am applying for "
        + j["title"]
        + " at "
        + j["company"]
        + ".\n\n"
        + "\n".join(body[:3])
        + "\n\nI would welcome a discussion about the role.",
    }


def verify(ctx, s):
    _, claims = facts(ctx["owner"])
    known = {x["id"]: x["text"] for x in claims}
    if any(known.get(i) != t for i, t in zip(s["claim_ids"], s["lines"])):
        raise ValueError("Profile changed. Prepare a new packet.")
    response = clean_answer(
        invoke(
            ctx,
            "verification",
            {
                "lines": s["lines"],
                "sources": [known[i] for i in s["claim_ids"]],
                "destination": s["destination"],
            },
        )
    )
    if models.resolve(ctx["bindings"], "verification") and response.get("supported") is not True:
        raise ValueError(
            "The verifier could not confirm the packet. Review the selected profile claims."
        )
    return {"verified": True}


def save_packet(ctx, s, c):
    o = ctx["owner"]
    j = db.one(c, o, "job", s["job_id"])
    p = db.one(c, o, "document", s["profile_id"])
    if p["status"] != "active" or p["rev"] != s["profile_rev"] or j["hash"] != s["job_hash"]:
        raise ValueError("Inputs changed during preparation. Prepare again.")
    rid = db.stable(o, "application", j["id"])
    existing = next((a for a in db.rows(c, o, "application") if a["id"] == rid), {})
    if existing.get("attested") or existing.get("status") in ("Submitting", "Delivery unconfirmed"):
        raise ValueError("This application already has a delivery record.")
    import hashlib

    body = {
        k: s[k]
        for k in (
            "job_id",
            "job_hash",
            "profile_id",
            "profile_rev",
            "title",
            "company",
            "destination",
            "lines",
            "claim_ids",
            "letter",
            "verified",
        )
    }
    files = {}
    for key, title, lines in (
        ("cv", "Candidate experience", s["lines"]),
        ("letter", "Application letter", [s["letter"]]),
    ):
        content = domain.pdf_bytes(title, lines)
        checksum = hashlib.sha256(content).hexdigest()
        path = "packets/" + rid + "/" + checksum + ".pdf"
        domain.blob_write(o, path, content)
        db.put(
            c,
            o,
            "artifact",
            {"blob": path, "sha256": checksum, "application": rid},
            db.stable(o, "artifact", path),
        )
        files[key] = {"blob": path, "sha256": checksum}
    body["artifacts"] = files
    body["digest"] = db.digest(body)
    db.put(c, o, "application", {**body, "status": "Awaiting review", "attested": None}, rid)
    db.emit(c, o, "review", "Application ready for review", "Applications/" + rid, ctx["id"])


class State(TypedDict):
    values: dict


GRAPHS = {
    "startups": [("Read recent launches", startups.collect, startups.publish)],
    "intake": [("Read CV", parse_cv, None), ("Extract claims", curate, publish_cv)],
    "index": [("Index approved evidence", index_profile, save_index)],
    "discovery": [
        ("Check employer boards", collect, None),
        ("Evaluate openings", analyze, publish_jobs),
    ],
    "chat": [("Retrieve evidence", evidence, None), ("Answer question", answer, save_reply)],
    "research": [("Research company", research, save_research)],
    "packet": [("Prepare application", draft, None), ("Verify claims", verify, save_packet)],
}


def execute(ctx, step):
    graph = StateGraph(State)
    prev = START
    for name, fn, commit in GRAPHS[ctx["kind"]]:

        def node(state, label=name, run_fn=fn, save=commit):
            return {"values": step(label, run_fn, save, state["values"])}

        graph.add_node(name, node)
        graph.add_edge(prev, name)
        prev = name
    graph.add_edge(prev, END)
    graph.compile().invoke({"values": {}})
