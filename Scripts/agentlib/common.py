import json
import os
import subprocess
import sys
from pathlib import Path, PureWindowsPath


def project_path(value):
    if not isinstance(value, str) or not value.strip() or PureWindowsPath(value).anchor:
        raise ValueError(f"Expected a relative project path: {value!r}")
    parts = value.replace("\\", "/").rstrip("/").split("/")
    if any(p in {"", ".", ".."} or any(char in p for char in ":*?") for p in parts):
        raise ValueError(f"Invalid project path: {value!r}")
    return "/".join(parts)


def contains(prefix, path):
    return path == prefix or path.startswith(prefix + "/")


def is_template(root):
    path = Path(root) / "template.json"
    if not path.is_file() or (Path(root) / ".agent/template-lock.json").exists():
        return False
    return json.loads(path.read_text(encoding="utf-8")).get("kind") == "coding-agent-template"


def load(root):
    config = json.loads((Path(root) / ".agent/project.json").read_text(encoding="utf-8-sig"))
    if config.get("schema_version") != 1:
        raise ValueError("Unsupported schema_version in .agent/project.json")
    if not isinstance(config.get("verification", {}).get("tooling_tests", False), bool):
        raise ValueError("verification.tooling_tests requires a boolean")
    for group in ("fast", "full"):
        for step in config.get("verification", {}).get(group, []):
            if not isinstance(step.get("argv"), list) or not step["argv"] or not all(isinstance(x, str) for x in step["argv"]):
                raise ValueError("A check needs a nonempty argv array of strings")
            if not isinstance(step.get("name"), str):
                raise ValueError("A check needs a name")
            if "paths" in step:
                if not isinstance(step["paths"], list) or not step["paths"]:
                    raise ValueError("paths must be a non-empty list")
                step["paths"] = [project_path(p) for p in step["paths"]]
    options = config.get("analysis", {})
    if not isinstance(options, dict):
        raise ValueError("analysis must be an object")
    for field, low, high in (("budget", 64, 50000), ("max_results", 1, 100)):
        value = options.get(field, low)
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"analysis.{field} must be {low}..{high}")
    architecture = config.get("architecture", {})
    if not isinstance(architecture, dict) or not isinstance(architecture.get("rules", []), list):
        raise ValueError("Expected architecture.rules array")
    for rule in architecture.get("rules", []):
        if not isinstance(rule, dict) or not isinstance(rule.get("forbid"), list) or not rule["forbid"]:
            raise ValueError("Each rule needs from and a nonempty forbid list")
        rule["from"] = project_path(rule.get("from"))
        rule["forbid"] = [project_path(p) for p in rule["forbid"]]
    hook = config.get("hook", {})
    if hook.get("mode", "check") not in ("off", "check"):
        raise ValueError("hook.mode must be off or check. Run sync explicitly")
    for field in ("enforce", "cache"):
        if field in hook and not isinstance(hook[field], bool):
            raise ValueError(f"hook.{field} requires a boolean")
    for group in ("verification", "hook"):
        timeout = config.get(group, {}).get("timeout_seconds", 30)
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout <= 1800:
            raise ValueError(f"{group}.timeout_seconds must be positive and at most 1800")
    return config


def run(root, argv, timeout=120, cwd="."):
    root = Path(root).resolve()
    working = (root / cwd).resolve()
    if not working.is_dir() or not working.is_relative_to(root):
        raise ValueError(f"Working directory outside project or missing: {cwd}")
    arguments = [part.replace("{python}", sys.executable).replace("{root}", str(root)) for part in argv]
    return subprocess.run(arguments, cwd=working, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, shell=False,
                          env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"},
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def brain(root):
    import importlib.util
    path = Path(root) / "Docs/_brain/build.py"
    spec = importlib.util.spec_from_file_location("project_brain", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
