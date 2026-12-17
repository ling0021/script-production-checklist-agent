"""Replay saved model actions against the current tools and scene files."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

from agent import SYSTEM
from shooting_day import build_checklist
from tools import ROOT, dispatch


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(record):
    reports = record["reports"]
    manifest = record["manifest"]
    require([r["scene_id"] for r in reports] == manifest["scenes"], "Scene order mismatch")
    checks = {
        "program_sha256": sha256((ROOT / "agent.py").read_bytes()).hexdigest(),
        "prompt_sha256": sha256(SYSTEM.encode()).hexdigest(),
        "tools_sha256": sha256((ROOT / "tools.py").read_bytes()).hexdigest(),
        "checklist_sha256": sha256((ROOT / "config/checklist.json").read_bytes()).hexdigest(),
    }
    for report in reports:
        scene = report["scene_id"]
        state = {"requested_scene": scene, "finished": False}
        require(report["experiment"] == "normal", f"{scene}: expected a normal batch run")
        for key in ("tools_sha256", "checklist_sha256"):
            require(report[key] == checks[key], f"{scene}: {key} mismatch")
        for step, entry in enumerate(report["trace"], 1):
            label = f"{scene}, step {step}"
            require(not state["finished"] and step <= report["max_steps"], f"{label}: invalid stop")
            require(step == entry["step"], f"{label}: step number mismatch")
            try:
                proposal = json.loads(entry["model_response"])
                observation = dispatch(proposal, state)
            except (ValueError, TypeError) as error:
                proposal = None
                observation = {"ok": False, "message": "Invalid JSON action: " + type(error).__name__, "data": {}}
            require(proposal == entry["proposal"], f"{label}: proposal mismatch")
            require(observation == entry["observation"], f"{label}: observation mismatch")
        require(report["verified_completion"] is state["finished"], f"{scene}: completion mismatch")
        if state["finished"]:
            require(report["stop_reason"] == "finish_verified", f"{scene}: stop reason mismatch")
            require(report["result"] == state["comparison"], f"{scene}: result mismatch")
        else:
            require("result" not in report, f"{scene}: unexpected result for failed run")
            if report["stop_reason"] == "step_limit":
                require(len(report["trace"]) == report["max_steps"], f"{scene}: incomplete step-limit trace")
            else:
                require(report["stop_reason"] == "model_unavailable_or_invalid_response"
                        and bool(report.get("error"))
                        and len(report["trace"]) < report["max_steps"], f"{scene}: invalid failure record")
    replayed = json.loads(json.dumps(build_checklist(reports, manifest)))
    require(record["checklist"] == replayed, "Saved batch checklist mismatch")
    return {
        "replayed_scenes": len(reports),
        "replayed_steps": sum(len(r["trace"]) for r in reports),
        "verified_finishes": sum(r["verified_completion"] for r in reports),
        "model_driver_matches_current": all(
            r[key] == checks[key] for r in reports for key in ("program_sha256", "prompt_sha256")
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(json.loads(args.run.read_text(encoding="utf-8"))), indent=2))
    except (KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"Audit failed: {error}\n")


if __name__ == "__main__":
    main()
