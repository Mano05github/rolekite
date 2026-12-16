"""Versioned, server-only model access. Only trusted hosts receive credentials."""

import os
import re
import time
from urllib.parse import quote, urlsplit

import httpx
from cryptography.fernet import Fernet
from sqlalchemy import select
from . import db

PURPOSES = (
    "chat",
    "curation",
    "research",
    "terms",
    "matching",
    "writing",
    "verification",
    "embeddings",
)


def protected_file(name, generate):
    target = db.DATA / name
    try:
        with target.open("xb") as f:
            f.write(generate())
        if os.name != "nt":
            target.chmod(0o600)
    except FileExistsError:
        pass
    return target.read_bytes()


def vault():
    from azure.identity import DefaultAzureCredential
    from azure.keyvault.secrets import SecretClient

    return SecretClient(os.environ["MERIDIAN_VAULT_URL"], DefaultAzureCredential())


def store_secret(value):
    if not value:
        return ""
    if os.getenv("MERIDIAN_VAULT_URL"):
        s = vault().set_secret("meridian-" + db.uid(), value)
        return "kv:" + s.name + ":" + s.properties.version
    cipher = Fernet(protected_file("local-secret.key", Fernet.generate_key))
    return "enc:" + cipher.encrypt(value.encode()).decode()


def reveal(ref):
    if ref.startswith("kv:"):
        _, name, version = ref.split(":")
        return vault().get_secret(name, version).value
    if ref.startswith("enc:"):
        return (
            Fernet(protected_file("local-secret.key", Fernet.generate_key))
            .decrypt(ref[4:].encode())
            .decode()
        )
    return ""


def endpoint(raw):
    u = urlsplit(raw.strip())
    host = (u.hostname or "").lower()
    allowed = set(os.getenv("MERIDIAN_MODEL_HOSTS", "").lower().split(","))
    trusted = (
        host == "api.openai.com"
        or host.endswith(
            (".openai.azure.com", ".cognitiveservices.azure.com", ".services.ai.azure.com")
        )
        or host in allowed
    )
    if not (
        u.scheme == "https"
        and trusted
        and host
        and not u.username
        and not u.password
        and u.port in (None, 443)
        and not u.query
        and not u.fragment
        and re.fullmatch(r"[/\w.-]*", u.path)
        and ".." not in u.path
    ):
        raise ValueError(
            "Use an approved HTTPS model host. Additional hosts are configured with MERIDIAN_MODEL_HOSTS."
        )
    return raw.strip().rstrip("/")


def check_config(v):
    v = dict(v)
    v["endpoint"] = endpoint(v["endpoint"])
    if not re.fullmatch(r"[\w.:-]{1,128}", v["deployment"]):
        raise ValueError("Enter a valid deployment or model name.")
    if v["provider"] == "azure-dated" and not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}(-preview)?", v["api_version"]
    ):
        raise ValueError("A dated Azure deployment needs an API version.")
    if v["provider"] != "azure-dated" and v["api_version"]:
        raise ValueError("This adapter does not use an API version.")
    return v


def request(config, ref, task, payload):
    path = "embeddings" if task == "embeddings" else "chat/completions"
    base = endpoint(config["endpoint"])
    headers = {}
    params = {}
    if config["provider"] == "azure-dated":
        url = f"{base}/openai/deployments/{quote(config['deployment'], safe='')}/{path}"
        params["api-version"] = config["api_version"]
    else:
        suffix = "/openai/v1" if config["provider"] == "azure-v1" else "/v1"
        if not base.endswith("/v1"):
            base += suffix
        url = base + "/" + path
    if config.get("auth") == "identity":
        from azure.identity import DefaultAzureCredential

        token = (
            DefaultAzureCredential().get_token("https://cognitiveservices.azure.com/.default").token
        )
        headers["Authorization"] = "Bearer " + token
    elif config["provider"].startswith("azure"):
        headers["api-key"] = reveal(ref)
    else:
        headers["Authorization"] = "Bearer " + reveal(ref)
    if config["provider"] != "azure-dated":
        payload = {**payload, "model": config["deployment"]}
    if task != "embeddings":
        payload = {**payload, "max_completion_tokens": 1200}
    start = time.monotonic()
    for attempt in range(3):
        try:
            r = httpx.post(
                url,
                params=params,
                headers=headers,
                json=payload,
                timeout=35,
                follow_redirects=False,
            )
        except httpx.RequestError:
            if attempt == 2:
                raise ValueError("Model endpoint unavailable.") from None
            time.sleep(0.4 * 2**attempt)
            continue
        if r.status_code in (429, 502, 503, 504) and attempt < 2:
            time.sleep(
                min(
                    4,
                    float(r.headers.get("retry-after", "1"))
                    if r.headers.get("retry-after", "1").isdigit()
                    else 1,
                )
            )
            continue
        if not r.is_success:
            raise ValueError(
                f"Model request returned HTTP {r.status_code}. Check deployment, credentials, limits and API version."
            )
        try:
            result = r.json()
        except ValueError:
            raise ValueError("The provider did not return a JSON response.") from None
        actual = (result.get("usage") or {}).get("total_tokens")
        if isinstance(actual, int) and actual >= 0:
            with db.tx() as c:
                c.execute(
                    db.usage.insert().values(
                        id=db.uid(),
                        config_id=config["id"],
                        purpose=task,
                        tokens=actual,
                        elapsed=time.monotonic() - start,
                        at=time.time(),
                    )
                )
        return result
    raise ValueError("Model request exhausted its retry limit.")


def read_config(cid, *, pinned=False):
    with db.engine.connect() as c:
        row = c.execute(select(db.configs).where(db.configs.c.id == cid)).mappings().first()
    if not row or (row["probe"] == "deleted" and not pinned):
        raise ValueError("Model configuration no longer exists.")
    return {**row["value"], "id": cid}, row["secret_ref"]


def resolve(bind, purpose):
    return bind.get(purpose) or (
        None if purpose in ("embeddings", "chat") else bind.get("_structured")
    )


def complete(bind, purpose, instructions, evidence):
    cid = resolve(bind, purpose)
    if not cid:
        return None
    v, secret = read_config(cid, pinned=True)
    data = {
        "messages": [
            {"role": "system", "content": instructions},
            {"role": "user", "content": evidence[:64000]},
        ]
    }
    if purpose != "chat":
        data["response_format"] = {"type": "json_object"}
    result = request(v, secret, purpose, data)
    try:
        text = result["choices"][0]["message"]["content"]
    except (IndexError, KeyError, TypeError):
        raise ValueError("Provider returned an unreadable completion.") from None
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Provider returned an empty completion.")
    return text.strip()


def embed(cid, texts):
    if not texts:
        return []
    v, secret = read_config(cid, pinned=True)
    result = request(v, secret, "embeddings", {"input": texts})
    try:
        data = [row["embedding"] for row in sorted(result["data"], key=lambda r: r["index"])]
        if (
            len(data) != len(texts)
            or not data[0]
            or any(
                len(x) != len(data[0]) or not all(isinstance(n, (int, float)) for n in x)
                for x in data
            )
        ):
            raise ValueError()
    except (KeyError, TypeError, IndexError, ValueError):
        raise ValueError("Provider returned invalid embedding dimensions.") from None
    return data
