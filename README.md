# Cross-Scene Production Checklist Agent

Individual final project · Ling Yang · CSYE 7374

The agent turns fictional script scenes into a shooting-day checklist. A local Qwen model extracts characters, locations, props and actions. Python checks quotes against the source scene and groups recurring props and locations using identities a person approves. Other matches stay available for review.

## Run the final project

Use Python 3.10+ and Ollama. Download the model once with `ollama pull qwen3:8b`. Start `ollama serve` in a separate terminal if the Ollama service is not already running. On Windows, substitute `python` for `python3` if needed.

From the repository root:

```sh
python3 shooting_day.py --output runs/final_run.json
python3 evaluate_final.py runs/final_run.json --report-scope development
```

The default input, `examples/shoot_day.json`, lists four registered scenes and human-approved identities. Each approval names the scene and the phrase expected in it. Python requires every approved mention to have a checked quote before merging. A failed scene is listed separately, and the batch status indicates partial results. New reports go under `runs/`.

## Check the submitted evidence

These commands use the saved runs and need no model service:

```sh
python3 -m unittest discover -s tests -v
python3 audit_final.py evidence/final/run.json
python3 audit_final.py evidence/final/run_initial.json
python3 evaluate_final.py evidence/final/run.json --report-scope development
python3 evaluate_final.py evidence/final/run_initial.json --report-scope development
```

The audit replays recorded actions with the source files and tools, verifies tool returns and stop reasons, and rebuilds each saved checklist. The initial experiment used a different model-driver fingerprint. Its original model invocation is available as a saved trace for replay.

The evaluator compares exact-name and human-approved grouping on identical
extractions. The reference lists which cross-scene pairs represent the same
prop or setting. The human approvals overlap the reference, so scores test
how the program applies those approvals. The report's scope is defined in
`examples/report_scope.json` and applied to both policies and the reference.

| Run | Verified scene finishes | Expected prop and location mentions found |
| --- | ---: | ---: |
| Initial | 3/4 | 9/10 |
| Corrected | 4/4 | 10/10 |

The corrected run recorded one extra location by treating a relative position
as a named setting. Exact-name grouping produced six wrong pairs and
human-approved grouping produced zero. Both policies missed one of three true
pairs. Report scores are saved as `evidence/final/report_*_metrics.json`.
Earlier scores are preserved and can be reproduced without `--report-scope`.

## Check new scenes

The three gallery and market scenes were written after the final prompt was fixed. Their identities and scoring reference were set before running the model. The gallery and market banners share a name and represent distinct assets. The two gallery banner mentions refer to the same object and intentionally remain unapproved.

```sh
python3 run_holdout.py run --manifest examples/holdout_day.json --output runs/holdout.json
python3 run_holdout.py score runs/holdout.json --reference examples/holdout_reference.json --report-scope holdout
python3 run_holdout.py audit evidence/final/holdout_run.json
python3 run_holdout.py score evidence/final/holdout_run.json --reference examples/holdout_reference.json --report-scope holdout
```

The new-scene run found all 8 expected mentions and finished all 3 scenes.
Exact-name grouping produced 2 wrong pairs. Human-approved grouping produced
0 wrong pairs and missed 1 of the 3 true pairs.

## Mini project history

The single-scene mini project and its original documentation can be reproduced at commit `5cd5367`. Use a separate checkout of that commit to run its historical `verify_reports.py` against its original evidence and fingerprints.

The final report and presentation materials are delivered separately from this repository.
