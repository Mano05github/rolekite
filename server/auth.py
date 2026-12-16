import hashlib
import hmac
import os
import secrets
import threading
import time
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from . import db

router = APIRouter(prefix="/api")
COOKIE = "meridian_session"
PUBLIC = os.getenv("MERIDIAN_PUBLIC_URL", "").rstrip("/")
attempts = defaultdict(list)
lock = threading.Lock()


def passwd(p, salt=None):
    salt = salt or secrets.token_hex(16)
    return (
        salt
        + ":"
        + hashlib.scrypt(
            p.encode(), salt=salt.encode(), n=2**15, r=8, p=1, maxmem=64 * 1024**2
        ).hex()
    )


def token_hash(t):
    return hashlib.sha256(t.encode()).hexdigest()


def actor(request: Request):
    with db.engine.connect() as c:
        user = (
            c.execute(
                select(db.users.c.id, db.users.c.email, db.users.c.role)
                .join(db.sessions, db.sessions.c.owner == db.users.c.id)
                .where(
                    db.sessions.c.token == token_hash(request.cookies.get(COOKIE, "")),
                    db.sessions.c.expires > time.time(),
                )
            )
            .mappings()
            .first()
        )
    if not user:
        raise HTTPException(401, "Sign in to your workspace.")
    return dict(user)


def admin(user=Depends(actor)):
    if user["role"] != "admin":
        raise HTTPException(403, "Administrator access required.")
    return user


def cookie(c, response, uid):
    key = secrets.token_urlsafe(40)
    c.execute(
        db.sessions.insert().values(
            token=token_hash(key), owner=uid, expires=time.time() + 12 * 3600
        )
    )
    c.execute(delete(db.sessions).where(db.sessions.c.expires < time.time()))
    response.set_cookie(
        COOKIE,
        key,
        httponly=True,
        secure=PUBLIC.startswith("https://"),
        samesite="lax",
        max_age=12 * 3600,
        path="/",
    )


def starter_boards(c, uid):
    for adapter, board, company, country in (
        ("greenhouse", "figma", "Figma", "United States"),
        ("ashby", "elevenlabs", "ElevenLabs", ""),
    ):
        db.put(
            c,
            uid,
            "source",
            {"provider": adapter, "board": board, "company": company, "country": country},
            db.stable(uid, "source", adapter + "/" + board),
        )


def guard_attempt(request):
    ip = request.client.host if request.client else ""
    with lock:
        recent = [t for t in attempts[ip] if t > time.time() - 300]
        if len(recent) >= 25:
            raise HTTPException(429, "Try signing in again in five minutes.")
        attempts[ip] = [*recent, time.time()]


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=240)
    password: str = Field(min_length=1, max_length=256)
    invite: str = Field(default="", max_length=256)


@router.get("/session")
def session(request: Request):
    with db.engine.connect() as c:
        setup = c.execute(select(db.users.c.id).limit(1)).first() is None
    try:
        u = actor(request)
    except HTTPException:
        u = None
    return {
        "user": u,
        "setup": setup,
        "oidc": bool(os.getenv("MERIDIAN_OIDC_DISCOVERY")),
        "bootstrap_required": bool(os.getenv("MERIDIAN_BOOTSTRAP_TOKEN") or PUBLIC),
    }


@router.post("/register")
def register(v: Credentials, req: Request, res: Response):
    guard_attempt(req)
    email = v.email.strip().lower()
    if "@" not in email or len(v.password) < 12:
        raise ValueError("Use an email address and a password of at least 12 characters.")
    hashed = passwd(v.password)
    with db.tx() as c:
        first = c.execute(select(db.users.c.id).limit(1)).first() is None
        if first:
            boot = os.getenv("MERIDIAN_BOOTSTRAP_TOKEN", "")
            local = req.url.hostname in ("localhost", "127.0.0.1", "::1", "testserver")
            peer = req.client.host if req.client else ""
            if boot and not hmac.compare_digest(boot, v.invite):
                raise HTTPException(403, "Bootstrap token required.")
            if not boot and (
                PUBLIC or not local or peer not in ("localhost", "127.0.0.1", "::1", "testclient")
            ):
                raise HTTPException(
                    403, "Set a deployment bootstrap token to initialize this server."
                )
        else:
            key = "invite/" + token_hash(v.invite)
            expiry = c.execute(
                select(db.settings.c.value).where(db.settings.c.name == key)
            ).scalar_one_or_none()
            if not expiry or float(expiry) < time.time():
                raise HTTPException(403, "A current invitation is required.")
            c.execute(delete(db.settings).where(db.settings.c.name == key))
        if c.execute(select(db.users.c.id).where(db.users.c.email == email)).first():
            raise ValueError("An account with that address already exists.")
        uid = db.uid()
        c.execute(
            db.users.insert().values(
                id=uid,
                email=email,
                password=hashed,
                role="admin" if first else "candidate",
                created=time.time(),
            )
        )
        starter_boards(c, uid)
        db.emit(c, uid, "account", "Workspace created", "Profile")
        cookie(c, res, uid)
    return {"ok": True}


@router.post("/login")
def login(v: Credentials, request: Request, response: Response):
    guard_attempt(request)
    with db.engine.connect() as c:
        u = (
            c.execute(select(db.users).where(db.users.c.email == v.email.strip().lower()))
            .mappings()
            .first()
        )
    stored = u["password"] if u and ":" in u["password"] else "unknown:invalid"
    if not hmac.compare_digest(passwd(v.password, stored.split(":")[0]), stored) or not u:
        raise HTTPException(401, "Email or password is incorrect.")
    with db.tx() as c:
        cookie(c, response, u["id"])
    return {"ok": True}


@router.post("/logout")
def logout(request: Request, response: Response):
    with db.tx() as c:
        c.execute(
            delete(db.sessions).where(
                db.sessions.c.token == token_hash(request.cookies.get(COOKIE, ""))
            )
        )
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.post("/admin/invites")
def invite(u=Depends(admin)):
    token = secrets.token_urlsafe(24)
    with db.tx() as c:
        c.execute(
            db.settings.insert().values(
                name="invite/" + token_hash(token), value=str(time.time() + 86400)
            )
        )
        db.emit(c, "__admin__", "admin", "Candidate invitation created", "Settings")
    return {"invite": token, "expires_in_hours": 24}


def oidc_client():
    from authlib.integrations.starlette_client import OAuth

    if not PUBLIC or not os.getenv("MERIDIAN_OIDC_DISCOVERY"):
        raise HTTPException(404, "OIDC is not configured.")
    oauth = OAuth()
    return oauth.register(
        "meridian",
        server_metadata_url=os.environ["MERIDIAN_OIDC_DISCOVERY"],
        client_id=os.environ["MERIDIAN_OIDC_CLIENT_ID"],
        client_secret=os.environ["MERIDIAN_OIDC_CLIENT_SECRET"],
        client_kwargs={"scope": "openid profile email"},
    )


@router.get("/sso")
async def sso(req: Request):
    return await oidc_client().authorize_redirect(req, PUBLIC + "/api/sso/callback")


@router.get("/sso/callback")
async def sso_callback(req: Request):
    from fastapi.responses import RedirectResponse

    token = await oidc_client().authorize_access_token(req)
    claims = token["userinfo"]
    principal = claims["sub"]
    uid = db.stable(claims["iss"], "oidc", principal)
    allowed = set(filter(None, os.getenv("MERIDIAN_OIDC_USERS", "").split(",")))
    admins = set(filter(None, os.getenv("MERIDIAN_OIDC_ADMINS", "").split(",")))
    if principal not in allowed | admins:
        raise HTTPException(403, "This identity is not assigned to Meridian.")
    role = "admin" if principal in admins else "candidate"
    res = RedirectResponse("/")
    with db.tx() as c:
        if not c.execute(select(db.users.c.id).where(db.users.c.id == uid)).first():
            c.execute(
                db.users.insert().values(
                    id=uid, email="oidc:" + principal, password="", role=role, created=time.time()
                )
            )
            starter_boards(c, uid)
        else:
            c.execute(db.users.update().where(db.users.c.id == uid).values(role=role))
        cookie(c, res, uid)
    return res
