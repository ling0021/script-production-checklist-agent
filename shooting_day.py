"""Build a cross-scene checklist from verified model runs and human-approved identities."""
import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
import re

from agent import run
from tools import ROOT, SCENES

GROUP_CATEGORIES = ("locations", "props")


def normalize(value):
    return " ".join(value.casefold().split())


def checked_mentions(reports):
    """Read back quotes from the registered scenes before using them."""
    mentions = {category: {} for category in GROUP_CATEGORIES}
    for report in reports:
        if not report["verified_completion"]:
            continue
        scene_id = report["scene_id"]
        text = (ROOT / "scenes" / SCENES[scene_id]).read_text(encoding="utf-8")
        for category in GROUP_CATEGORIES:
            for item in report["result"]["checklist"][category]:
                value, quote = item["value"], item["evidence"]
                if quote not in text or not re.search(
                    r"(?<!\w)" + re.escape(value) + r"(?!\w)", quote, re.I
                ):
                    raise ValueError(f"Unsupported evidence in {scene_id}: {value}")
                if normalize(value) in {"the item", "the one", "item"}:
                    continue
                key = (scene_id, normalize(value))
                mentions[category].setdefault(key, {"scene": scene_id, **item})
    return mentions


def build_checklist(reports, manifest):
    mentions = checked_mentions(reports)
    used = {category: set() for category in GROUP_CATEGORIES}
    confirmed = []
    review = []
    for group in manifest["confirmed_assets"]:
        category = group["category"]
        keys = [(scene, normalize(name)) for scene, name in group["mentions"]]
        if len(keys) != len(set(keys)) or used[category].intersection(keys):
            raise ValueError(f"Overlapping approved mentions: {group['label']}")
        absent = [key for key in keys if key not in mentions[category]]
        if absent:
            review.append({"type": "missing_approved_evidence", "label": group["label"],
                           "missing": absent})
            continue
        used[category].update(keys)
        confirmed.append({"category": category, "label": group["label"],
                          "sources": [mentions[category][key] for key in keys]})

    separate = []
    for category, entries in mentions.items():
        handled_pairs = set()
        for group in confirmed:
            if group["category"] != category:
                continue
            keys = [(row["scene"], normalize(row["value"])) for row in group["sources"]]
            handled_pairs.update(frozenset(pair) for pair in combinations(keys, 2))
        for key, row in entries.items():
            if key not in used[category]:
                separate.append({"category": category, **row})
        for (left, a), (right, b) in combinations(entries.items(), 2):
            if left[0] == right[0] or frozenset((left, right)) in handled_pairs:
                continue
            if category == "locations":
                similar = left[1] == right[1]
            else:
                common = set(left[1].split()) & set(right[1].split())
                similar = len(common) >= 2 or left[1] == right[1]
            if similar:
                review.append({"type": "possible_match", "category": category, "sources": [a, b]})

    questions = [
        {"scene": report["scene_id"], "question": question}
        for report in reports if report["verified_completion"]
        for question in report["result"]["questions"]
    ]
    failures = [
        {"scene": report["scene_id"], "reason": report["stop_reason"]}
        for report in reports if not report["verified_completion"]
    ]
    return {"status": "partial" if failures else "needs_review" if questions or review else "ready",
            "confirmed_groups": confirmed, "separate_mentions": separate, "review": review,
            "questions": questions, "failed_scenes": failures}


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "examples/shoot_day.json")
    parser.add_argument("--output", type=Path, default=Path("runs/final_run.json"))
    parser.add_argument("--model", default="qwen3:8b")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    scenes = manifest["scenes"]
    if not scenes or len(scenes) != len(set(scenes)) or any(scene not in SCENES for scene in scenes):
        parser.error("Manifest must name unique registered scenes.")
    reports = [run(scene, model=args.model) for scene in scenes]
    result = build_checklist(reports, manifest)
    write_json(args.output, {"manifest": manifest, "reports": reports, "checklist": result})
    for group in result["confirmed_groups"]:
        print(f"MERGED {group['category']}: {group['label']}")
        for row in group["sources"]:
            print(f"  [{row['scene']}] {row['evidence']}")
    for item in result["review"]:
        if item["type"] == "possible_match":
            print("REVIEW " + " / ".join(f"{r['scene']}: {r['value']}" for r in item["sources"]))
        else:
            print(f"REVIEW {item['label']}: approved source missing from extraction")
    for item in result["questions"]:
        print(f"QUESTION [{item['scene']}] {item['question']}")
    print(f"Status: {result['status']} | Saved to {args.output}")
    return int(bool(result["failed_scenes"]))


if __name__ == "__main__":
    raise SystemExit(main())
