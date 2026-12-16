import io
import math
import os
import re
import zipfile
import shutil
import subprocess
import tempfile
import pycountry
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from xml.sax.saxutils import escape

from docx import Document
from pypdf import PdfReader
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from . import db


def web_url(value, optional=False):
    if not value and optional:
        return ""
    u = urlsplit(value.strip())
    if (
        u.scheme not in ("https", "http")
        or not u.hostname
        or u.username
        or u.password
        or len(value) > 2000
    ):
        raise ValueError("Enter a full public web URL.")
    return urlunsplit((u.scheme, u.netloc.lower(), u.path, u.query, ""))


def storage():
    from azure.identity import DefaultAzureCredential
    from azure.storage.blob import BlobServiceClient

    return BlobServiceClient(
        os.environ["MERIDIAN_BLOB_URL"], credential=DefaultAzureCredential()
    ).get_container_client(os.getenv("MERIDIAN_CONTAINER", "career"))


def local_blob(owner, key):
    target = db.DATA / "blobs" / owner / key
    if os.name == "nt":
        full = target.as_posix()
        return Path("//?/UNC/" + full[2:] if full.startswith("//") else "//?/" + full)
    return target


def blob_write(owner, key, data):
    path = owner + "/" + key
    if os.getenv("MERIDIAN_BLOB_URL"):
        storage().upload_blob(path, data, overwrite=True)
    else:
        target = local_blob(owner, key)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.parent / (db.uid() + ".tmp")
        try:
            tmp.write_bytes(data)
            tmp.replace(target)
        finally:
            tmp.unlink(missing_ok=True)


def blob_read(owner, key):
    if os.getenv("MERIDIAN_BLOB_URL"):
        return storage().download_blob(owner + "/" + key).readall()
    return local_blob(owner, key).read_bytes()


def blob_remove(owner, key):
    if os.getenv("MERIDIAN_BLOB_URL"):
        from azure.core.exceptions import ResourceNotFoundError

        try:
            storage().delete_blob(owner + "/" + key)
        except ResourceNotFoundError:
            pass
    else:
        local_blob(owner, key).unlink(missing_ok=True)


def parse_document(name, data):
    ext = Path(name).suffix.lower()
    pages = []
    if ext == ".pdf" and data.startswith(b"%PDF"):
        doc = PdfReader(io.BytesIO(data))
        if doc.is_encrypted or len(doc.pages) > 80:
            raise ValueError("Provide an unlocked PDF of up to 80 pages.")
        pages = [(f"Page {i + 1}", p.extract_text() or "") for i, p in enumerate(doc.pages)]
        if (
            any(not text.strip() for _, text in pages)
            and shutil.which("tesseract")
            and shutil.which("pdftoppm")
        ):
            with tempfile.TemporaryDirectory() as work:
                inp = Path(work) / "cv.pdf"
                inp.write_bytes(data)
                for i, (anchor, text) in enumerate(pages):
                    if text.strip():
                        continue
                    target = Path(work) / ("page-" + str(i + 1))
                    subprocess.run(
                        [
                            "pdftoppm",
                            "-f",
                            str(i + 1),
                            "-l",
                            str(i + 1),
                            "-singlefile",
                            "-scale-to",
                            "1600",
                            "-png",
                            str(inp),
                            str(target),
                        ],
                        capture_output=True,
                        timeout=25,
                        check=True,
                    )
                    result = subprocess.run(
                        ["tesseract", str(target) + ".png", "stdout"],
                        capture_output=True,
                        timeout=30,
                        check=True,
                    )
                    pages[i] = (anchor + " (OCR)", result.stdout.decode("utf-8", "replace"))
    elif ext == ".docx" and zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(f.file_size for f in z.infolist()) > 35_000_000:
                raise ValueError("Expanded document is too large.")
        doc = Document(io.BytesIO(data))
        pages = [(f"Paragraph {i + 1}", p.text) for i, p in enumerate(doc.paragraphs)]
        pages.extend(
            (f"Table {i + 1}", cell.text)
            for i, t in enumerate(doc.tables)
            for row in t.rows
            for cell in row.cells
        )
    elif ext == ".txt":
        pages = [("Text", data.decode("utf-8-sig"))]
    else:
        raise ValueError("Choose a PDF, DOCX or UTF-8 text document.")
    passages = []
    for anchor, txt in pages:
        lines = [re.sub(r"\s+", " ", l).strip(" •\t") for l in txt.splitlines() if l.strip()]
        for line in lines:
            for start in range(0, min(len(line), 8000), 850):
                fragment = line[start : start + 850]
                if fragment:
                    passages.append({"anchor": anchor, "text": fragment})
            if len(passages) >= 500:
                break
        if len(passages) >= 500:
            break
    if not passages:
        raise ValueError("No readable text found. Upload a searchable PDF, DOCX or text export.")
    return passages


def tokens(s):
    return re.findall(r"[a-z0-9][a-z0-9+#.]{1,}", s.lower())


TECH = [
    "python",
    "typescript",
    "javascript",
    "sql",
    "react",
    "fastapi",
    "django",
    "postgresql",
    "azure",
    "aws",
    "docker",
    "kubernetes",
    "rust",
    "golang",
    "java",
    "pytorch",
    "machine learning",
    "langgraph",
    "rag",
    "data analysis",
    "c++",
    "node.js",
]


def terms(text):
    s = " ".join(text.lower().split())

    def find(pattern):
        return re.search(pattern, s, re.I)

    exclude = find(
        r"\b(?:contractor[- ]only|fixed[- ]term only|part[- ]time only|independent contractor|relocation required|(?:cannot|can't|do not|don't|not able to) (?:hire|employ)(?: employees| candidates)? (?:from |in )?india|(?:us|usa|uk|eu)[- ]only|not (?:available|open) (?:to candidates )?in india)\b"
    )
    local = find(
        r"\b(?:remote (?:from|in|within) india|india[- ]based (?:employee|engineer|candidate|role)|(?:employ|hire|hiring) (?:permanent |full[- ]time )?(?:employees|team members|engineers|candidates)?\s*(?:based |located )?(?:in|from) india|india (?:through|via) (?:our |an? )?(?:employer of record|local entity)|remote\s*[-,/|(]\s*india)\b"
    )
    permanent = find(r"\b(?:permanent|indefinite employment)\b")
    full = find(r"\bfull[- ]time\b")
    internship = find(r"\bintern(?:ship)?\b")
    conversion = find(
        r"\b(?:offer|convert|conversion) (?:to |of )?(?:a |an? )?(?:permanent|full[- ]time).{0,70}(?:upon|after|subject to|if)\b"
    )
    unclear = find(
        r"\b(?:not (?:currently )?(?:a )?(?:permanent|full[- ]time|remote)|(?:may|might|could) (?:hire|employ) (?:in |from )?india|eligibility.{0,18}(?:unknown|unconfirmed))\b"
    )
    pay = re.search(
        r"(?:USD|EUR|GBP|INR|[$€£₹])\s*[\d][\d,.]*(?:\s*[kK])?(?:\s*[-–]\s*(?:USD|EUR|GBP|INR|[$€£₹])?\s*[\d][\d,.]*(?:\s*[kK])?)?(?:\s*(?:/|per)\s*(?:year|month|hour|annum))?",
        text,
        re.I,
    )
    return {
        "restriction": exclude.group() if exclude else "",
        "india": local.group() if local else "",
        "permanent": bool(permanent),
        "full_time": bool(full),
        "internship": bool(internship),
        "conversion": bool(conversion),
        "uncertain": bool(unclear),
        "pay": pay.group() if pay else "Undisclosed",
    }


def compensation(text, raw):
    if raw == "Undisclosed":
        return {
            "quoted": raw,
            "currency": "",
            "annual": None,
            "monthly": None,
            "scope": "Unspecified",
            "settlement": "Unconfirmed",
        }
    codes = {"$": "USD", "£": "GBP", "€": "EUR", "₹": "INR"}
    tag = re.match(r"(USD|EUR|GBP|INR|[$€£₹])", raw, re.I)
    currency = codes.get(tag.group(), tag.group().upper()) if tag else ""
    if raw.startswith("$") and not re.search(r"USD|US dollars", text, re.I):
        currency = "$ (currency unconfirmed)"
    nums = [
        float(n.replace(",", "")) * (1000 if suffix else 1)
        for n, suffix in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s*([kK]?)", raw)
    ]
    annual = (
        nums
        if re.search(r"(year|annum)", raw, re.I)
        else [n * 12 for n in nums]
        if re.search(r"month", raw, re.I)
        else None
    )
    scope = (
        "India"
        if re.search(
            r"(?:India[- ](?:specific|based) (?:annual |salary |pay )?(?:band|range|salary)|(?:range|salary|band) (?:applies to|for) India)",
            text,
            re.I,
        )
        else "Unspecified"
    )
    return {
        "quoted": raw,
        "currency": currency,
        "annual": annual,
        "monthly": [round(n / 12, 2) for n in annual] if annual else None,
        "scope": scope,
        "settlement": "Unconfirmed",
    }


def evaluate(job, claims, focus=""):
    text = job["posting"]
    t = terms(text)
    country = job.get("country", "").strip().lower()
    aliases = {"uk": "GB", "u.k.": "GB", "u.s.": "US", "u.s.a.": "US"}
    try:
        iso = pycountry.countries.lookup(aliases.get(country, country)).alpha_2 if country else ""
    except LookupError:
        iso = ""
    remote = bool(re.search(r"\bremote\b|work(?:ing)? from home|work from anywhere", text, re.I))
    conflict = bool(
        re.search(
            r"(?:on[- ]site|office)[- ]only|not (?:a )?remote|india.{0,35}(?:only as contractors?|contractors? only)|only (?:as )?(?:independent )?contractors? (?:from|in) india",
            text,
            re.I,
        )
    )
    if t["restriction"] or iso == "IN" or conflict:
        status = "Excluded"
        reason = t["restriction"] or (
            "Hiring company is based in India."
            if iso == "IN"
            else "The posting contains an on-site or contractor-only restriction."
        )
    elif not iso or not t["india"] or t["uncertain"] or not remote:
        status = "Clarify"
        reason = "Confirm the hiring company's country and whether it employs people working remotely from India."
    elif t["internship"]:
        status = "Conditional" if t["conversion"] else "Clarify"
        reason = "Check the written full-time conversion criteria."
    elif t["permanent"] and t["full_time"]:
        status = "Eligible"
        reason = "The posting documents work from India and permanent full-time employment."
    else:
        status = "Clarify"
        reason = "Ask whether this opening is permanent full-time employment in India."
    needed = [k for k in TECH if re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", text.lower())]
    proof = {
        k: next(
            (
                c["id"]
                for c in claims
                if re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", c["text"].lower())
            ),
            None,
        )
        for k in needed
    }
    matched = sum(bool(x) for x in proof.values())
    score = round(100 * matched / len(needed)) if needed else None
    comp = compensation(text, t["pay"])
    early = (
        True
        if re.search(
            r"junior|entry[- ]level|early[- ]career|new grad",
            job.get("title", "") + " " + text,
            re.I,
        )
        else False
        if re.search(r"senior|principal|staff engineer", job.get("title", ""), re.I)
        else None
    )
    focus_tokens = set(tokens(focus))
    body = set(tokens(job.get("title", "") + " " + text))
    feature = {
        "skills": (45, None if score is None else score / 100),
        "early career": (20, early),
        "official board": (15, 1 if job.get("source_id") else None),
        "India pay band": (
            10,
            1 if comp["scope"] == "India" and comp["currency"] in ("USD", "EUR", "GBP") else None,
        ),
        "preferences": (
            5,
            len(focus_tokens & body) / len(focus_tokens)
            if focus_tokens
            else int(country in ("uk", "us", "usa", "united kingdom", "united states")),
        ),
        "freshness": (5, 0 if job.get("open") is False else 1),
    }
    known = sum(weight for weight, value in feature.values() if value is not None)
    rank = round(
        100 * sum(weight * value for weight, value in feature.values() if value is not None) / known
    )
    return {
        **job,
        "eligibility": status,
        "reason": reason,
        "terms": t,
        "requirements": proof,
        "fit": score,
        "pay": t["pay"],
        "compensation": comp,
        "rank": rank,
        "coverage": known,
    }


def retrieve(query, passages, qvector=None, model_id=""):
    if not passages:
        return []
    words = tokens(query)
    docs = [Counter(tokens(p["text"])) for p in passages]
    avg = sum(sum(x.values()) for x in docs) / max(1, len(docs)) or 1
    df = Counter(w for d in docs for w in d)
    ranks = []
    for i, d in enumerate(docs):
        score = sum(
            math.log(1 + (len(docs) - df[w] + 0.5) / (df[w] + 0.5))
            * d[w]
            * 2.2
            / (d[w] + 1.2 * (0.25 + 0.75 * sum(d.values()) / avg))
            for w in set(words)
            if d[w]
        )
        if score:
            ranks.append((score, i))
    lists = [sorted(ranks, reverse=True)[:20]]
    if qvector:
        ranked = []
        for i, p in enumerate(passages):
            v = p.get("vector") or []
            if p.get("vector_model") == model_id and len(v) == len(qvector):
                norm = math.sqrt(sum(a * a for a in v) * sum(a * a for a in qvector)) or 1
                ranked.append((sum(a * b for a, b in zip(v, qvector)) / norm, i))
        lists.append(sorted(ranked, reverse=True)[:20])
    fused = Counter()
    for ranklist in lists:
        for n, (_, i) in enumerate(ranklist, 1):
            fused[i] += 1 / (60 + n)
    return [passages[i] for i, _ in fused.most_common(6)]


def pdf_bytes(title, paras):
    from reportlab.pdfgen.canvas import Canvas

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf)
    styles = getSampleStyleSheet()
    items = [Paragraph(escape(title), styles["Title"]), Spacer(1, 14)]
    for p in paras:
        items.extend(
            [Paragraph(escape(p).replace("\n", "<br/>"), styles["BodyText"]), Spacer(1, 8)]
        )

    def stable_canvas(*args, **kwargs):
        kwargs["invariant"] = 1
        return Canvas(*args, **kwargs)

    doc.build(items, canvasmaker=stable_canvas)
    return buf.getvalue()
