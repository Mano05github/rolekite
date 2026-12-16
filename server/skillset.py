import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills"


@lru_cache
def load():
    raw = (ROOT / "manifest.json").read_text(encoding="utf-8")
    roles = json.loads(raw)["roles"]
    prompts = {}
    h = hashlib.sha256(raw.encode())
    for role, skills in sorted(roles.items()):
        blocks = []
        for name in skills:
            if not re.fullmatch(r"[a-z0-9-]+", name):
                raise ValueError("Invalid skill name in manifest.")
            block = (ROOT / name / "SKILL.md").read_text(encoding="utf-8")
            h.update(block.encode())
            blocks.append(block)
        prompts[role] = "\n".join(blocks)
    return prompts, h.hexdigest()
