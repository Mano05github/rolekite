"""Run with python -m unittest discover -s tests. All records and credentials are synthetic."""

import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

sandbox = tempfile.TemporaryDirectory()
os.environ["MERIDIAN_DATA"] = sandbox.name
os.environ["DATABASE_URL"] = "sqlite:///" + (Path(sandbox.name) / "integration.db").as_posix()
os.environ["MERIDIAN_INLINE_WORKER"] = "0"
os.environ.pop("MERIDIAN_PUBLIC_URL", None)
os.environ.pop("MERIDIAN_BOOTSTRAP_TOKEN", None)
from fastapi.testclient import TestClient
from server.api import app
from server import db, worker, domain, models


class Journey(unittest.TestCase):
    def setUp(self):
        db.meta.drop_all(db.engine)
        self.cli = TestClient(app)
        self.cli.__enter__()
        self.addCleanup(lambda: self.cli.__exit__(None, None, None))
        self.cli.headers.update({"X-Meridian-Request": "1"})

    def command(self, path, body=None, method="post", **kw):
        hdr = {"Idempotency-Key": db.uid()}
        r = getattr(self.cli, method)(
            "/api/" + path, headers=hdr, **({"json": body} if body is not None else {}), **kw
        )
        self.assertLess(r.status_code, 300, (path, r.text))
        return r.json()

    def drain(self):
        while job := worker.claim():
            worker.process(job)
        data = self.cli.get("/api/workspace").json()
        self.assertFalse([r for r in data["runs"] if r["status"] == "failed"], data["runs"])
        return data

    def test_complete_workspace(self):
        self.command(
            "register", {"email": "owner@example.test", "password": "synthetic-password-214"}
        )
        invite = self.command("admin/invites")["invite"]
        cfg = self.command(
            "admin/models",
            {
                "label": "Test chat",
                "provider": "azure-dated",
                "endpoint": "https://synthetic.openai.azure.com",
                "deployment": "career-test",
                "api_version": "2024-10-21",
                "api_key": "synthetic-test-key",
                "capability": "chat",
            },
        )["id"]
        listing = self.cli.get("/api/admin/models").text
        self.assertNotIn("synthetic-test-key", listing)
        self.assertNotIn("secret_ref", listing)
        self.assertFalse(
            self.cli.post(
                "/api/admin/models/" + cfg + "/activate", json={"purpose": "chat", "expected": 0}
            ).is_success
        )
        with patch.object(
            models,
            "request",
            return_value={"choices": [{"message": {"content": '{"supported": true}'}}]},
        ):
            self.assertTrue(self.command("admin/models/" + cfg + "/test")["ok"])
            self.command(
                "admin/models/" + cfg + "/activate", {"purpose": "verification", "expected": 0}
            )
        self.assertEqual(
            self.cli.post(
                "/api/admin/models/" + cfg + "/activate",
                json={"purpose": "verification", "expected": 0},
            ).status_code,
            409,
        )
        upload = self.command(
            "documents",
            files={
                "file": (
                    "test.txt",
                    b"Built Python APIs with FastAPI and SQL.\nMaintained automated tests for data pipelines.",
                    "text/plain",
                )
            },
        )
        self.drain()
        d = self.cli.get("/api/documents/" + upload["id"]).json()
        self.command(
            "documents/" + d["id"] + "/confirm",
            {
                "rev": d["rev"],
                "claims": [{"index": 0, "text": d["passages"][0]["text"], "shareable": True}],
            },
        )
        self.drain()
        posting = {
            "company": "Example Labs",
            "country": "United Kingdom",
            "title": "Backend Engineer",
            "url": "https://example.test/jobs/123",
            "posting": "Permanent full-time engineering position, remote from India. Build Python APIs. Salary GBP 32,000 per year.",
        }
        self.command("jobs", posting)
        w = self.drain()
        j = w["job"][0]
        self.assertEqual(j["eligibility"], "Eligible")
        self.command("jobs", posting)
        self.assertEqual(len(self.drain()["job"]), 1)
        self.command("jobs/" + j["id"] + "/save", {"saved": True}, "put")
        self.command("messages", {"question": "Which of my projects used FastAPI?"})
        w = self.drain()
        self.assertTrue(next(x for x in w["message"] if x["role"] == "assistant")["citations"])
        self.command("jobs/" + j["id"] + "/packet", {})
        with patch.object(
            models,
            "request",
            return_value={"choices": [{"message": {"content": '{"supported": true}'}}]},
        ):
            w = self.drain()
        a = w["application"][0]
        self.assertEqual(a["status"], "Awaiting review")
        self.command(
            "applications/" + a["id"] + "/approve", {"rev": a["rev"], "digest": a["digest"]}
        )
        self.assertTrue(
            self.cli.get("/api/applications/" + a["id"] + "/download/cv").content.startswith(
                b"%PDF"
            )
        )
        w = self.drain()
        self.command(
            "applications/" + a["id"] + "/stage",
            {
                "rev": w["application"][0]["rev"],
                "status": "Applied",
                "note": "Synthetic manual receipt.",
            },
        )
        comp = self.command(
            "companies",
            {
                "name": "Example Labs",
                "url": "https://example.test/launch",
                "origin": "Product Hunt",
                "signal": "Launched a workflow editor for teams.",
            },
        )
        w = self.drain()
        c = w["company"][0]
        self.assertIn("connect", c["note"])
        self.command(
            "companies/" + comp["id"] + "/outreach",
            {"status": "Note sent", "rev": c["rev"], "note": "Manual send"},
        )
        self.command("reminders", {"title": "Review response", "due": "2027-01-02"})
        self.command("logout")
        self.command(
            "register",
            {
                "email": "candidate@example.test",
                "password": "synthetic-password-789",
                "invite": invite,
            },
        )
        self.assertEqual(self.cli.get("/api/admin/models").status_code, 403)
        self.assertEqual(self.cli.get("/api/documents/" + d["id"]).status_code, 404)
        self.assertEqual(self.cli.get("/api/workspace").json()["job"], [])

    def test_chat_does_not_draft_for_an_ambiguous_employer(self):
        self.command(
            "register", {"email": "routing@example.test", "password": "synthetic-routing-214"}
        )
        for i, title in enumerate(("Backend Engineer", "Data Engineer")):
            self.command(
                "jobs",
                {
                    "company": "Example Labs",
                    "country": "United Kingdom",
                    "title": title,
                    "url": f"https://example.test/jobs/{i}",
                    "posting": "Permanent full-time engineering position, remote from India.",
                },
            )
        self.command("messages", {"question": "Draft the application for the Example Labs job"})
        state = self.drain()
        self.assertFalse(state["application"])
        reply = next(m for m in state["message"] if m["role"] == "assistant")
        self.assertIn("Choose an opening", reply["text"])
        self.assertFalse([r for r in state["runs"] if r["kind"] == "packet"])

    def test_revision_cutover_and_replay(self):
        from server import search

        self.command(
            "register", {"email": "index@example.test", "password": "synthetic-password-234"}
        )
        owner = self.cli.get("/api/session").json()["user"]["id"]
        with db.tx() as c:
            did = db.put(c, owner, "document", {"name": "synthetic", "status": "active"})
            claim = db.put(
                c, owner, "claim", {"document_id": did, "text": "Built an API", "anchor": "Page 1"}
            )
            c.execute(
                db.bindings.insert().values(purpose="embeddings", config_id="model-a", revision=1)
            )
            search.activate(c, owner, did, 1, "model-a", [(claim, [0.1, 0.5])])
            first = search.current(c, owner)
            c.execute(db.bindings.update().values(config_id="model-b", revision=2))
            self.assertEqual(search.current(c, owner)["id"], first["id"])
            search.activate(c, owner, did, 1, "model-b", [(claim, [0.4, 0.6, 0.1])])
            self.assertEqual(search.current(c, owner)["model"], "model-b")
            rid = db.enqueue(c, owner, "discovery", {"rematch": True}, "same")
            self.assertEqual(rid, db.enqueue(c, owner, "discovery", {"rematch": True}, "same"))
            with self.assertRaises(ValueError):
                db.enqueue(c, owner, "discovery", {}, "same")
        ctx = worker.claim()
        with db.tx() as c:
            c.execute(db.runs.update().where(db.runs.c.id == ctx["id"]).values(until=0))
        replacement = worker.claim()
        worker.process(ctx)
        worker.process(replacement)
        self.assertEqual(self.cli.get("/api/workspace").json()["runs"][0]["status"], "done")

    def test_relay_receipt_and_ambiguous_delivery(self):
        import time
        import httpx
        from server import delivery

        self.command(
            "register", {"email": "relay@example.test", "password": "synthetic-password-321"}
        )
        owner = self.cli.get("/api/session").json()["user"]["id"]
        with db.tx() as c:
            doc = db.put(c, owner, "document", {"status": "active"})
            job = db.put(
                c,
                owner,
                "job",
                {
                    "hash": "abc",
                    "eligibility": "Eligible",
                    "open": True,
                    "seen": time.time(),
                    "issuer": "test/board",
                    "external_id": "123",
                },
            )
            path = "proof/cv.pdf"
            domain.blob_write(owner, path, b"%PDF-synthetic")
            a = db.put(
                c,
                owner,
                "application",
                {
                    "status": "Approved",
                    "digest": "a" * 64,
                    "company": "Sample",
                    "job_id": job,
                    "profile_id": doc,
                    "profile_rev": 1,
                    "job_hash": "abc",
                    "destination": "https://example.test/apply",
                    "approved_at": time.time(),
                    "artifacts": {"cv": {"blob": path}},
                },
            )
        with patch.dict(
            os.environ,
            {
                "MERIDIAN_DELIVERY_ADAPTERS": '{"test/board":{"base_url":"https://relay.example.test","token_env":"TEST_RELAY_TOKEN"}}',
                "TEST_RELAY_TOKEN": "synthetic",
            },
        ):
            action = self.command("applications/" + a + "/submit", {"rev": 1, "digest": "a" * 64})[
                "id"
            ]
            self.assertEqual(
                action,
                self.command("applications/" + a + "/submit", {"rev": 1, "digest": "a" * 64})["id"],
            )
            with patch(
                "server.delivery.httpx.put", side_effect=httpx.ReadTimeout("uncertain")
            ) as send:
                delivery.dispatch_one()
                self.assertEqual(send.call_count, 1)
                self.assertFalse(delivery.dispatch_one())
            self.command("applications/" + a + "/reconcile")
            result = httpx.Response(
                200,
                json={"action_id": action, "status": "accepted", "receipt": "synthetic-receipt"},
                request=httpx.Request("GET", "https://relay.example.test"),
            )
            with (
                patch("server.delivery.httpx.get", return_value=result),
                patch("server.delivery.httpx.put") as send,
            ):
                delivery.dispatch_one()
                send.assert_not_called()
            with db.engine.connect() as c:
                self.assertEqual(db.one(c, owner, "application", a)["status"], "Applied")

    def test_global_assignment_and_deletion(self):
        self.command("register", {"email": "admin@example.test", "password": "fixture-admin-234"})
        form = {
            "provider": "openai-compatible",
            "endpoint": "https://api.openai.com",
            "deployment": "fixture",
            "api_key": "fixture-key",
        }

        def create(label, capability="chat"):
            return self.command("admin/models", {**form, "label": label, "capability": capability})[
                "id"
            ]

        def assign(cid, purpose, **values):
            return self.cli.post(
                f"/api/admin/models/{cid}/activate", json={"purpose": purpose, **values}
            )

        old, new, embedding = create("First"), create("Default"), create("Vectors", "embeddings")
        self.assertFalse(assign(new, "all").is_success)
        simple = {"choices": [{"message": {"content": "READY"}}]}
        structured = {"choices": [{"message": {"content": '{"supported": true}'}}]}
        with patch.object(models, "request", return_value=simple):
            self.command(f"admin/models/{new}/test")
        self.assertFalse(assign(new, "all").is_success)
        with patch.object(models, "request", return_value=structured):
            for cid in (old, new):
                self.command(f"admin/models/{cid}/test")
        with patch.object(models, "embed", return_value=[[0.1]]):
            self.command(f"admin/models/{embedding}/test")
        self.assertTrue(assign(embedding, "embeddings").is_success)
        self.assertFalse(assign(embedding, "all").is_success)
        self.assertTrue(assign(old, "writing").is_success)
        self.assertTrue(assign(old, "chat").is_success)
        self.assertEqual(assign(new, "all", expected_bindings={"chat": 1}).status_code, 409)
        self.assertTrue(assign(new, "all", expected_bindings={"chat": 1, "writing": 1}).is_success)
        with db.tx() as c:
            pins = db.manifest(c)
            for role in models.PURPOSES:
                self.assertEqual(
                    models.resolve(pins, role), embedding if role == "embeddings" else new
                )
            owner = c.execute(db.users.select()).mappings().first()["id"]
            rid = db.enqueue(c, owner, "chat", {"question": "fixture"}, "pinned")
        self.assertTrue(assign(old, "writing").is_success)
        with db.engine.connect() as c:
            self.assertEqual(db.manifest(c)["writing"], old)
        path = f"/api/admin/models/{new}"
        self.assertEqual(self.cli.delete(path).status_code, 409)
        self.assertTrue(
            self.cli.request("DELETE", path, json={"expected_bindings": {"all": 1}}).is_success
        )
        self.assertTrue(self.cli.delete(path).is_success)
        self.assertFalse(assign(new, "chat").is_success)
        self.assertFalse(self.cli.post(path + "/test").is_success)
        registry = self.cli.get("/api/admin/models").json()
        self.assertNotIn(new, [r["id"] for r in registry["configs"]])
        self.assertTrue(any("Deleted deployment" in e["summary"] for e in registry["audit"]))
        self.assertEqual({b["purpose"] for b in registry["bindings"]}, {"writing", "embeddings"})
        with db.tx() as c:
            self.assertEqual(models.read_config(new, pinned=True)[0]["id"], new)
            self.assertNotIn("chat", db.manifest(c))
            c.execute(db.runs.update().where(db.runs.c.id == rid).values(status="done"))
            db.purge_removed_models(c)
        with self.assertRaises(ValueError):
            models.read_config(new, pinned=True)
        draft = create("Unused")
        self.assertTrue(self.cli.delete(f"/api/admin/models/{draft}").is_success)
        with self.assertRaises(ValueError):
            models.read_config(draft, pinned=True)

    def test_provider_contract_and_unlimited_usage(self):
        import httpx

        self.command(
            "register", {"email": "model@example.test", "password": "synthetic-password-456"}
        )
        cfg = self.command(
            "admin/models",
            {
                "label": "Provider fixture",
                "provider": "azure-dated",
                "endpoint": "https://fixture.openai.azure.com",
                "deployment": "test",
                "api_version": "2024-10-21",
                "api_key": "synthetic-secret",
                "monthly_tokens": 5000,
            },
        )["id"]
        v, ref = models.read_config(cfg)
        resp = httpx.Response(
            200,
            json={"choices": [{"message": {"content": "READY"}}], "usage": {"total_tokens": 12}},
        )
        with patch("server.models.httpx.post", return_value=resp) as send:
            models.request(v, ref, "probe", {"messages": [{"role": "user", "content": "ready"}]})
            args = send.call_args
            self.assertTrue(args.args[0].endswith("/openai/deployments/test/chat/completions"))
            self.assertEqual(args.kwargs["params"]["api-version"], "2024-10-21")
            self.assertEqual(args.kwargs["headers"]["api-key"], "synthetic-secret")
            models.request({**v, "monthly_tokens": 1}, ref, "probe", {"messages": []})
            self.assertEqual(send.call_count, 2)
        state = self.cli.get("/api/admin/models").json()
        self.assertEqual(state["usage"][cfg], 24)
        self.assertNotIn("monthly_tokens", state["configs"][0])

    def test_search_preferences_accept_long_role_and_skill_lists(self):
        self.command(
            "register", {"email": "preferences@example.test", "password": "fixture-preferences-125"}
        )
        focus = ("Data engineer, ML engineer, Python\n" * 60)[:2000]
        data = {"focus": focus, "daily": True, "time": "08:00"}
        self.command("preferences", data, "put")
        invalid = self.cli.put("/api/preferences", json={**data, "focus": focus + "x"})
        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(
            invalid.json()["detail"], "Preferred role or skills must be 2,000 characters or fewer."
        )
        saved = self.cli.get("/api/workspace").json()["preferences"][0]
        self.assertEqual({key: saved[key] for key in data}, data)

    def test_policy_and_retrieval(self):
        base = {"posting": "Permanent full-time remote from India.", "country": "USA"}
        self.assertEqual(domain.evaluate(base, [])["eligibility"], "Eligible")
        self.assertEqual(
            domain.evaluate(
                {**base, "posting": base["posting"] + " Independent contractor only."}, []
            )["eligibility"],
            "Excluded",
        )
        self.assertEqual(
            domain.evaluate({**base, "posting": "Worldwide remote role with generous salary."}, [])[
                "eligibility"
            ],
            "Clarify",
        )
        self.assertEqual(
            domain.retrieve("Python", [{"text": "Python API"}, {"text": "Graphic design"}])[0][
                "text"
            ],
            "Python API",
        )
