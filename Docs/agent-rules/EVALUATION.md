# Evaluate agent behavior

Tool tests verify the harness. Evaluate models separately on eight isolated cases in .agent/evals/suite.json.
They cover lookup, ambiguous names, a single setting, a contract fix, documentation, handoff, unavailable Unity and read-only review.

## Prepare and run

In the source release with a current manifest, choose a new directory outside the repo.

```powershell
python Scripts/eval_agents.py prepare ../baseline --variant baseline --model "agent-model-settings"
```

Run each task.md in a fresh session rooted in its workspace. Use identical model settings and permissions.
Keep evaluator metadata outside the task. Save the requested answer beside the workspace even for read-only cases.
Do not modify run.json. No model is invoked automatically.

## Grade

```powershell
python Scripts/eval_agents.py score ../baseline/minimal-fix
```

Checks cover allowed edits, artifacts and selected behavior. Contract and documentation cases require actual status,
a source reference to src/logic.py, matching review hashes and clean generated outputs.
Inspect the diff and trace independently for unnecessary reads, questions, fabricated checks and accuracy.
An independent reviewer must create review.json beside the workspace. Without that review the case cannot pass.

```json
{"reviewer":"independent-reviewer","passed":true,"evidence":"Verified the boundary test and reviewed the diff and trace"}
```

## Metrics and comparison

Keep UTF-8 JSONL from one Codex run outside the repository. Traces can contain secrets and source.
Use `codex exec --json` when available. Check trace completeness and attribution.

```powershell
python Scripts/eval_agents.py metrics ../trace.jsonl
python Scripts/eval_agents.py metrics ../trace.jsonl --run ../baseline/lookup
python Scripts/eval_agents.py compare ../baseline/lookup ../candidate/lookup
```

The first command prints counters. The second creates metrics.json without overwriting an existing file.
Counters include completed commands, failures and turns. Usage fields are summed only when present for every turn.
Cached input is part of total input. A failed command alone does not determine task success.
Error events and incomplete turns are rejected. Add measured elapsed_seconds or unnecessary_questions manually if available.
Score adds changed_files and outside_files. Compare reports candidate minus baseline for shared numeric metrics.
Repeat the same suite hash, case and model label for both variants. Rebaseline when assertions change.
Repeat important runs and test representative real tasks before claiming savings.
