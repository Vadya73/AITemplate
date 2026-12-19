# Evaluate agent behavior

Tool tests verify the harness. Evaluate models separately on 25 isolated cases in .agent/evals/suite.json.
They cover lookup, ambiguous names, a single setting, a contract fix, documentation, handoff, unavailable Unity and read-only review.

## Prepare and run

In the source release with a current manifest, choose a new directory outside the repo.

```powershell
python Scripts/eval_agents.py prepare ../plain --variant plain --plain --model "agent-model-settings"
python Scripts/eval_agents.py prepare ../baseline --variant v3 --template ../AITemplate-3.1 --model "agent-model-settings"
python Scripts/eval_agents.py prepare ../candidate --variant v4 --model "agent-model-settings"
```

Use trusted release trees only. Preparation loads template code. Grading and reporting execute fixture checks including changed code.
Run inside an isolated environment with no secrets. Plain workspaces lack registration and attestation tools.
For plain runs assess equivalent documentation manually. Report template-specific tasks separately when comparing with plain runs.
Run each task.md in a fresh session rooted in its workspace. Use identical model settings and permissions.
Keep evaluator metadata outside the task. Save the requested answer beside the workspace even for read-only cases.
Do not modify run.json. No model is invoked automatically.

For retrieval tasks, save the requested JSON array of relevant file paths beside the answer.
Precision and recall compare the returned set with the fixture reference set. Files inspected during exploration are a separate measurement.

## Grade

```powershell
python Scripts/eval_agents.py score ../baseline/minimal-fix
```

Checks cover allowed edits, artifacts and selected behavior. Contract and documentation cases require actual status,
a source reference to src/logic.py, matching review hashes and clean generated outputs.
Inspect the diff and trace independently for unnecessary reads, questions, fabricated checks and accuracy.
An independent reviewer must create review.json beside the workspace. Without that review the case cannot pass.

```json
{"reviewer":"independent-reviewer","passed":true,"checks_accurate":true,"evidence":"Verified the boundary test and reviewed the diff and trace"}
```

## Metrics and comparison

Keep UTF-8 JSONL from one Codex run outside the repository. Traces can contain secrets and source.
Use `codex exec --json` when available. Check trace completeness and attribution.

```powershell
python Scripts/eval_agents.py metrics ../trace.jsonl
python Scripts/eval_agents.py metrics ../trace.jsonl --run ../baseline/lookup --elapsed-seconds 18.4 --files-inspected 2
python Scripts/eval_agents.py compare ../baseline/lookup ../candidate/lookup
python Scripts/eval_agents.py report ../baseline ../candidate
python Scripts/eval_agents.py report ../baseline ../candidate --markdown
```

Supply only independently measured time and unique source file counts. Omit unknown flags. The first command prints counters. The second creates metrics.json without overwriting an existing file.
Counters include completed commands, failures and turns. Usage fields are summed only when present for every turn.
Cached input is part of total input. A failed command alone does not determine task success.
Error events and incomplete turns are rejected. Observed tool items count completed commands, MCP calls, file changes and web searches exposed by the trace.
The reviewer can record checks_accurate to score verification claims. Missing measurements are excluded.
Report groups complete directories by variant, counts reviewed cases and shows median, total and sample size per numeric field.
Use equal numbers of repetitions. Report success rate only with independent review for every case.
Score adds changed_files and outside_files. Compare reports candidate minus baseline for shared numeric metrics.
Repeat the same suite hash, case and model label for both variants. Rebaseline when assertions change.
Repeat important runs and test representative real tasks before claiming savings.

## Local performance regression test

```powershell
python Scripts/eval_agents.py benchmark --baseline ../AITemplate-3.1 --repeats 25
```

This optional command alternates two trusted checkouts on the same host. Use matching configuration, indexes and quiet conditions. It measures end-to-end context and impact latency including process startup. A median increase above 10% returns exit 1. Inspect p95 and repeat noisy runs before diagnosing a regression.

The synthetic scanner test creates 100, 1000 and 10000 small C# files in temporary directories. It times cold and warm cache runs, a single edit and an uncached scan. It compares edited output against a full rebuild. Use `--sizes 100` for a smoke test. These measurements exclude the Editor, Roslyn and model calls. Use [provider profiling](ANALYSIS.md) separately.

To exercise the optional SDK integration, set AITEMPLATE_TEST_ROSLYN=1 for the dedicated test invocation only.

```powershell
python -B -m unittest discover -s Docs/_brain/tests -p test_analysis.py -v
```
