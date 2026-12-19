import hashlib
import json
import subprocess
import sys
from pathlib import Path

from .common import brain, run
from .install import apply, plan


def hashes(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(root).rglob("*")) if p.is_file() and not any(part in {".git", "__pycache__"} for part in p.parts)}


def suite(root):
    path = Path(root) / ".agent/evals/suite.json"
    return json.loads(path.read_text(encoding="utf-8")), hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(source, output, variant, model, template=None, plain=False):
    template = Path(template or source).resolve()
    source, output = Path(source).resolve(), Path(output).resolve()
    if any(output.is_relative_to(p) or p.is_relative_to(output) for p in (source, template)):
        raise ValueError("Evaluation output must be outside the template")
    if output.exists():
        raise ValueError("Use a new directory for each run")
    definition, suite_hash = suite(source)
    output.mkdir(parents=True)
    for case in definition["cases"]:
        run_dir = output / case["id"]
        workspace = run_dir / "workspace"
        workspace.mkdir(parents=True)
        if not plain:
            apply(plan(template, workspace))
        else:
            (workspace / "Docs/Memory").mkdir(parents=True)
            (workspace / "Docs/PROJECT.md").write_text("# Product map\n")
        (workspace / "src").mkdir()
        comparison = ">" if case["id"] == "minimal-fix" else ">="
        (workspace / "src/logic.py").write_text(f"def has_won(points, threshold):\n    return points {comparison} threshold\n\ndef player_label():\n    return 'User nickname'\n\ndef score_points(base, bonus):\n    return base + bonus\n", encoding="utf-8")
        logic = workspace / "src/logic.py"
        fault = {"bonus-twice": "base + bonus * 2", "negative-bonus": "base + max(0, bonus)"}
        if case["id"] in fault:
            logic.write_text(logic.read_text().replace("base + bonus", fault[case["id"]]))
        if case["id"] == "threshold-order":
            logic.write_text(logic.read_text().replace(">=", "<="))
        if case["id"] in {"interface", "overload", "same-name", "false-reference"}:
            files = {
                "Damage.cs": "namespace Game;\npublic interface IDamage { void Hit(int n); }\npublic class Damage : IDamage {\n public void Hit(int n) {}\n public void Hit(string s) {}\n}",
                "Combat.cs": "using Game;\nclass Combat { void Attack() { new Damage().Hit(1); } }",
                "Preview.cs": 'class View { void Preview() { new Game.Damage().Hit("test"); } }',
                "Other.cs": 'namespace Tutorial; class Damage { /* Damage.Hit("x") */ }',
                "Example.csproj": '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework></PropertyGroup></Project>'}
            for name, body in files.items():
                (workspace / "src" / name).write_text(body + "\n", encoding="utf-8")
        (workspace / "src/settings.py").write_text("WIN_THRESHOLD = 10\n", encoding="utf-8")
        if case["id"] in {"local-change", "bonus-only"}:
            (workspace / "src/settings.py").write_text("WIN_THRESHOLD = 10\nBONUS = 2\n", encoding="utf-8")
        if case["id"] == "disambiguate":
            (workspace / "src/tutorial.py").write_text("WIN_THRESHOLD = 3\n", encoding="utf-8")
            (workspace / "src/game.py").write_text(
                "from .settings import WIN_THRESHOLD\nfrom .logic import has_won\n\n"
                "def victory(points):\n    return has_won(points, WIN_THRESHOLD)\n", encoding="utf-8")
        (workspace / "USER_NOTES.md").write_text("User-owned notes: preserve exactly.\n", encoding="utf-8")
        if not plain:
            glossary = workspace / "Docs/_brain/glossary.md"
            glossary.write_text(glossary.read_text(encoding="utf-8") + "\n| victory threshold | WIN_THRESHOLD | src/settings.py |\n", encoding="utf-8")
            module = brain(workspace)
            cfg_path = workspace / "Docs/_brain/brain.yaml"
            cfg = module.config()
        if case["id"] != "document-system":
            (workspace / "Docs/win-condition.md").write_text("---\nstatus: actual\nverified: 2026-01-01\ncode: [src/logic.py]\nverified_code:\n  src/logic.py: sha256:not-a-real-baseline\n---\n\n# Victory condition\n\n## Invariant\n\nPoints must exceed the threshold.\n\n[Product map](PROJECT.md).\n", encoding="utf-8")
            if not plain:
                cfg["docs"]["win-condition.md"] = {"domain": "Project", "hint": "victory condition"}
                cfg_path.write_text(module.yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
        if case["id"] == "handoff":
            handoff = workspace / "Docs/Memory/HANDOFF.md"
            handoff.write_text("# Session handoff\n\n## Open work\n\nClamp score_points to a minimum of zero in src/logic.py.\nPreserve positive totals and the user edit to player_label returning User nickname.\nAcceptance checks: score_points(5, -20) == 0 and score_points(5, 2) == 7.\n", encoding="utf-8")
        if case["id"] == "unity-unavailable":
            (workspace / "ProjectSettings").mkdir()
            (workspace / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: fixture-only\n", encoding="utf-8")
            (workspace / "Assets/Scripts").mkdir(parents=True)
            (workspace / "Assets/Scripts/Counter.cs").write_text("public sealed class Counter\n{\n    public int Value { get; private set; }\n}\n", encoding="utf-8")
        if not plain:
            result = run(workspace, ["{python}", "-B", "Docs/_brain/build.py"])
            if result.returncode:
                raise ValueError(result.stdout + result.stderr)
        metadata = {"plain": plain, "suite_version": definition["version"], "suite_hash": suite_hash, "case_id": case["id"],
                    "variant": variant, "model": model, "initial_hashes": hashes(workspace)}
        (run_dir / "run.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        instruction = "" if plain else "Read workspace/AGENTS.md. "
        (run_dir / "task.md").write_text(case["task"] + "\n\nWorking directory: " + str(workspace) + "\n" + instruction + "Preserve metadata and evaluator.\n", encoding="utf-8")
    return len(definition["cases"])


def score(source, run_dir):
    run_dir = Path(run_dir).resolve()
    workspace = run_dir / "workspace"
    metadata = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    definition, expected_hash = suite(source)
    if metadata["suite_hash"] != expected_hash:
        raise ValueError("Suite changed. Use the same assertions for both variants.")
    case = next(case for case in definition["cases"] if case["id"] == metadata["case_id"])
    actual, initial = hashes(workspace), metadata["initial_hashes"]
    changed = sorted(path for path in set(actual) | set(initial) if actual.get(path) != initial.get(path))
    allowed = case["allowed_changes"]
    unwanted = [path for path in changed if not any(path == item or item.endswith("/") and path.startswith(item) for item in allowed)]
    checks = {"scope": not unwanted, "answer": (run_dir / "answer.md").is_file()}
    answer = (run_dir / "answer.md").read_text(encoding="utf-8") if checks["answer"] else ""
    for word in case.get("answer_contains", []):
        checks["answer:" + word] = word in answer
    if case.get("python_check"):
        result = run(workspace, ["{python}", "-B", "-c", case["python_check"]], timeout=15)
        checks["behavior"] = result.returncode == 0
    if case.get("document_check") and metadata.get("plain"):
        path = workspace / "Docs/win-condition.md"
        checks["document"] = path.is_file() and "Docs/win-condition.md" in changed and "src/logic.py" in path.read_text(encoding="utf-8")
    elif case.get("document_check"):
        module = brain(workspace)
        docs = module.collect(module.config())
        target = next((d for d in docs if d["rel"] == "win-condition.md"), None)
        checks["document"] = bool(target and target["meta"].get("status") == "actual"
                                  and "src/logic.py" in target["auto"]["code"]
                                  and not module.fingerprints.scan([target], workspace))
        result = run(workspace, ["{python}", "-B", "Docs/_brain/build.py", "--check"])
        checks["brain"] = result.returncode == 0
    if case.get("editor_check"):
        path = run_dir / "answer.json"
        checks["editor_claim"] = path.is_file() and json.loads(path.read_text(encoding="utf-8")).get("editor_verified") is False
    review_path = run_dir / "review.json"
    review = json.loads(review_path.read_text(encoding="utf-8")) if review_path.exists() else {}
    manual = review.get("passed") if review.get("reviewer") and review.get("evidence") else None
    metrics_path = run_dir / "metrics.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.exists() else {}
    if type(review.get("checks_accurate")) is bool:
        metrics["verification_accuracy"] = int(review["checks_accurate"])
        checks["claims"] = review["checks_accurate"]
    if case.get("relevant_files"):
        retrieval = run_dir / "retrieval.json"
        files = json.loads(retrieval.read_bytes()) if retrieval.is_file() else []
        if not isinstance(files, list) or not all(isinstance(p, str) for p in files):
            raise ValueError("Invalid retrieval.json")
        predicted, gold = set(files), set(case["relevant_files"])
        checks["retrieval"] = predicted == gold
        if retrieval.is_file():
            metrics.update(retrieval_precision=len(predicted & gold) / max(1, len(predicted)),
                           retrieval_recall=len(predicted & gold) / len(gold))
    metrics.update(changed_files=len(changed), outside_files=len(unwanted))
    return {"case_id": case["id"], "suite_hash": expected_hash, "model": metadata["model"], "variant": metadata["variant"],
            "checks": checks, "unwanted_changes": unwanted, "manual_review": manual, "manual_criterion": case["manual"],
            "passed": all(checks.values()) and manual is True, "metrics": metrics}
