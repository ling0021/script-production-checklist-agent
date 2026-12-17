# Cross-Scene Production Checklist Agent

Individual final project · Ling Yang · CSYE 7374

The agent turns fictional script scenes into a shooting-day checklist. A local Qwen model extracts characters, locations, props and actions. Python checks quotes against the source scene and groups recurring props and locations using identities a person approves. Other matches stay available for review.

## Run the final project

Use Python 3.10+ and Ollama. Download the model once with `ollama pull qwen3:8b`. Start `ollama serve` in a separate terminal if the Ollama service is not already running. On Windows, substitute `python` for `python3` if needed.

From the repository root:

```sh
python3 shooting_day.py --output runs/final_run.json
python3 evaluate_final.py runs/final_run.json
```

The default input, `examples/shoot_day.json`, lists four registered scenes and human-approved identities. Each approval names the scene and the phrase expected in it. Python requires every approved mention to have a checked quote before merging. A failed scene is listed separately, and the batch status indicates partial results. New reports go under `runs/`.

## Check the submitted evidence

These commands use the saved runs and need no model service:

```sh
python3 -m unittest discover -s tests -v
python3 audit_final.py evidence/final/run.json
python3 audit_final.py evidence/final/run_initial.json
python3 evaluate_final.py evidence/final/run.json
python3 evaluate_final.py evidence/final/run_initial.json
```

The audit replays recorded actions with the source files and tools, verifies tool returns and stop reasons, and rebuilds each saved checklist. The initial experiment used a different model-driver fingerprint. Its original model invocation is available as a saved trace for replay.

The evaluator compares exact-name and human-approved grouping using the same extracted mentions. The handwritten fixture reference marks which pairs represent the same prop or location. The approval list includes identities also in the reference, so the comparison tests enforcement of those approvals. The first and corrected runs had 11/14 and 10/14 matches against expected mentions, respectively. Verified finishes increased from 3/4 to 4/4, while correct approved pairs decreased from three to two. The corrected prompt used wording from the development scenes, including “wooden table,” “silver camera” and “workbench.”

## Check new scenes

The three gallery and market scenes were written after the final prompt was fixed. Their identities and scoring reference were set before running the model. The gallery and market banners share a name and represent distinct assets. The two gallery banner mentions refer to the same object and intentionally remain unapproved.

```sh
python3 run_holdout.py run --manifest examples/holdout_day.json --output runs/holdout.json
python3 run_holdout.py score runs/holdout.json --reference examples/holdout_reference.json
python3 run_holdout.py audit evidence/final/holdout_run.json
python3 run_holdout.py score evidence/final/holdout_run.json --reference examples/holdout_reference.json
```

## Mini project history

The single-scene mini project and its original documentation can be reproduced at commit `5cd5367`. Use a separate checkout of that commit to run its historical `verify_reports.py` against its original evidence and fingerprints.

The final report and presentation materials are delivered separately from this repository.
