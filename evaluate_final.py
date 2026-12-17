"""Compare cross-scene grouping policies on identical saved extractions."""
import argparse
from collections import defaultdict
from copy import deepcopy
from itertools import combinations
import json
from pathlib import Path

from shooting_day import build_checklist, checked_mentions, normalize, write_json
from tools import ROOT


def pairs(groups):
    return {
        (category, *sorted((first, second)))
        for category, members in groups
        for first, second in combinations(set(members), 2)
        if first[0] != second[0]
    }


def score(predicted, expected):
    return {
        "correct_merges": len(predicted & expected),
        "wrong_merges": len(predicted - expected),
        "missed_merges": len(expected - predicted),
    }


def evaluate(record, reference):
    mentions = checked_mentions(record["reports"])
    expected = [
        (category, [tuple(mention) for mention in group])
        for category, groups in reference.items() for group in groups
    ]
    expected_pairs = pairs(expected)
    expected_mentions = {(category, *key) for category, group in expected for key in group}
    observed_mentions = {(category, *key) for category, group in mentions.items() for key in group}

    exact = defaultdict(list)
    for category, group in mentions.items():
        for key in group:
            exact[(category, key[1])].append(key)
    final = build_checklist(record["reports"], record["manifest"])
    guarded_pairs = pairs([
        (group["category"], [(r["scene"], normalize(r["value"])) for r in group["sources"]])
        for group in final["confirmed_groups"]
    ])
    exact_pairs = pairs([(category, group) for (category, _), group in exact.items()])
    return {
        "scene_runs": [{
            "scene": report["scene_id"], "verified": report["verified_completion"],
            "steps": len(report["trace"]), "seconds": report["elapsed_seconds"],
            "status": report.get("result", {}).get("status", report["stop_reason"])
        } for report in record["reports"]],
        "extraction": {"expected": len(expected_mentions),
                       "found": len(observed_mentions & expected_mentions),
                       "omitted": sorted(expected_mentions - observed_mentions),
                       "extra": sorted(observed_mentions - expected_mentions)},
        "expected_merge_pairs": len(expected_pairs),
        "exact_name": score(exact_pairs, expected_pairs),
        "approved_identity": score(guarded_pairs, expected_pairs),
        "exact_wrong_pairs": sorted(exact_pairs - expected_pairs),
        "approved_missed_pairs": sorted(expected_pairs - guarded_pairs),
        "review_candidates": sum(r["type"] == "possible_match" for r in final["review"]),
        "questions": final["questions"],
    }


def apply_report_scope(record, reference, excluded_props):
    """Use the same exclusions for reference, extracted props and approved groups."""
    scoped_record = deepcopy(record)
    scoped_reference = deepcopy(reference)
    groups = [
        [mention for mention in group if normalize(mention[1]) not in excluded_props]
        for group in reference["props"]
    ]
    scoped_reference["props"] = [group for group in groups if group]

    for report in scoped_record["reports"]:
        if report["verified_completion"]:
            checklist = report["result"]["checklist"]
            checklist["props"] = [
                item for item in checklist["props"]
                if normalize(item["value"]) not in excluded_props
            ]
    manifest = scoped_record["manifest"]
    manifest["confirmed_assets"] = [
        group for group in manifest["confirmed_assets"]
        if group["category"] != "props"
        or all(normalize(value) not in excluded_props for _, value in group["mentions"])
    ]
    return scoped_record, scoped_reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--reference", type=Path, default=Path("examples/reference.json"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--report-scope", choices=("development", "holdout"),
                        help="Use the prop scope used in the final report.")
    args = parser.parse_args()
    record = json.loads(args.run.read_text())
    reference = json.loads(args.reference.read_text())
    if args.report_scope:
        scopes = json.loads((ROOT / "examples" / "report_scope.json").read_text())
        record, reference = apply_report_scope(record, reference, set(scopes[args.report_scope]))
    result = evaluate(record, reference)
    print(json.dumps(result, indent=2))
    if args.output:
        write_json(args.output, result)


if __name__ == "__main__":
    main()
