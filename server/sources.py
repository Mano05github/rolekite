import html
import re
import httpx
from html.parser import HTMLParser
from .domain import web_url


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, s):
        self.parts.append(s)


def plain(s):
    p = Text()
    p.feed(html.unescape(s or ""))
    return " ".join(" ".join(p.parts).split())[:30000]


def fetch(source):
    board = source["board"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", board):
        raise ValueError("Invalid board identifier.")
    kind = source["provider"]
    if kind == "greenhouse":
        url = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs"
        params = {"content": "true"}
    elif kind == "lever":
        url = f"https://api.lever.co/v0/postings/{board}"
        params = {"mode": "json", "limit": 100}
    elif kind == "ashby":
        url = f"https://api.ashbyhq.com/posting-api/job-board/{board}"
        params = {"includeCompensation": "true"}
    else:
        raise ValueError("Unknown job board.")

    def get(p):
        with httpx.stream("GET", url, params=p, timeout=18, follow_redirects=False) as resp:
            resp.raise_for_status()
            data = bytearray()
            for part in resp.iter_bytes():
                data.extend(part)
                if len(data) > 16_000_000:
                    raise ValueError("Board exceeds the import size limit.")
        import json

        return json.loads(data)

    result = get(params)
    data = result if kind == "lever" else result["jobs"]
    if kind == "lever":
        while len(data) and len(data) % 100 == 0 and len(data) < 1000:
            more = get({**params, "skip": len(data)})
            if not more:
                break
            data.extend(more)
    if len(data) > 1000 or (kind == "lever" and len(data) >= 1000):
        raise ValueError("Board exceeds the configured complete-feed limit.")
    out = []
    for r in data:
        if kind == "greenhouse":
            title, link, body = r["title"], r["absolute_url"], plain(r.get("content", ""))
            loc = r.get("location", {}).get("name", "")
        elif kind == "ashby":
            title, link, body = (
                r["title"],
                r["jobUrl"],
                r.get("descriptionPlain") or plain(r.get("descriptionHtml", "")),
            )
            loc = r.get("location", "")
        else:
            title, link, body = (
                r["text"],
                r["hostedUrl"],
                r.get("descriptionPlain", "")
                + " "
                + " ".join(plain(x.get("content", "")) for x in r.get("lists", [])),
            )
            loc = r.get("categories", {}).get("location", "")
        out.append(
            {
                "title": title[:240],
                "url": web_url(link),
                "posting": (loc + "\n" + body)[:30000],
                "company": source["company"],
                "country": source.get("country", ""),
                "issuer": f"{kind}/{board}",
                "external_id": str(r.get("id") or link),
                "source_id": source["id"],
            }
        )
    return out
