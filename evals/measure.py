"""Evaluate privately labeled JSONL cases without uploading them to a provider."""

import argparse
import json
from pathlib import Path
from server.domain import evaluate, retrieve


def run(rows):
    policy = [r for r in rows if r["kind"] == "eligibility"]
    rag = [r for r in rows if r["kind"] == "retrieval"]
    predictions = [(r["expected"], evaluate(r["job"], [])["eligibility"]) for r in policy]
    tp = sum(a == b == "Eligible" for a, b in predictions)
    predicted = sum(b == "Eligible" for _, b in predictions)
    actual = sum(a == "Eligible" for a, _ in predictions)
    recalled = []
    for r in rag:
        gold = set(r["gold_ids"])
        hits = {p["id"] for p in retrieve(r["query"], r["passages"])}
        if not gold:
            raise ValueError("Each retrieval case needs at least one gold passage.")
        recalled.append(len(gold & hits) / len(gold))
    return {
        "postings": len(policy),
        "questions": len(rag),
        "eligible_precision": tp / predicted if predicted else None,
        "eligible_recall": tp / actual if actual else None,
        "clarification_count": sum(b == "Clarify" for _, b in predictions),
        "correct_policy": sum(a == b for a, b in predictions),
        "lexical_recall_at_6": sum(recalled) / len(recalled) if recalled else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    results = run(
        [
            json.loads(line)
            for line in args.file.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    )
    print(json.dumps(results, indent=2))
    if args.release and not (
        results["postings"] >= 100
        and results["questions"] >= 50
        and (results["eligible_precision"] or 0) >= 0.95
        and (results["lexical_recall_at_6"] or 0) >= 0.9
    ):
        raise SystemExit(1)
