"""Compare Git-visible changes against a private, named pre-task snapshot."""

import hashlib
import json
import os
import re
from pathlib import Path

from .common import contains, project_path, run


def snapshot(root):
    def git(*args):
        result = run(root, ["git", "--no-optional-locks", *args])
        if result.returncode:
            raise ValueError(result.stderr.strip() or "Git command failed")
        if "\ufffd" in result.stdout:
            raise ValueError("Git returned an undecodable path")
        return result.stdout

    if Path(git("rev-parse", "--show-toplevel").strip()).resolve() != root:
        raise ValueError("Scope requires the project to be the Git root")
    head = git("rev-parse", "--verify", "HEAD").strip()
    changes = {}
    status = git("status", "--porcelain=v1", "--no-renames", "-z", "-uall")
    for row in filter(None, status.split("\0")):
        name = row[3:]
        path = root / name
        if not path.parent.resolve().is_relative_to(root):
            raise ValueError(f"Outside checkout: {name}")
        digest = hashlib.sha256()
        if path.is_symlink():
            digest.update(os.fsencode(os.readlink(path)))
        elif path.is_file():
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
        elif path.exists():
            raise ValueError(f"Unsupported dirty directory or submodule: {name}")
        changes[name] = [row[:2], digest.hexdigest(), None]
    # Detect a new staged blob even when the working file is unchanged.
    staged = git("diff", "--cached", "--raw", "--no-abbrev", "--no-renames", "-z").split("\0")
    for header, name in zip(staged[::2], staged[1::2]):
        changes[name][2] = header
    return {"root": str(root), "head": head, "changes": changes}


def scope(root, action, task, allow, cache=None):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", task):
        raise ValueError("Use a short alphanumeric task id")
    key = hashlib.sha256(str(root).encode()).hexdigest()
    directory = (cache or Path.home() / ".cache/agent-scopes") / key
    target = directory / (task + ".json")
    if target.resolve().is_relative_to(root) or target.is_symlink():
        raise ValueError("Snapshot must be outside the project")
    if action == "start":
        paths = [project_path(p) for p in allow]
        state = snapshot(root)
        state["allow"] = paths
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        with target.open("x", encoding="utf-8") as handle:
            json.dump(state, handle)
        print(f"Snapshot {task}: {len(state['changes'])} pre-existing paths")
        return 0
    before = json.loads(target.read_text(encoding="utf-8"))
    after = snapshot(root)
    if any(before[k] != after[k] for k in ("root", "head")):
        raise ValueError("Checkout or HEAD changed; review manually")
    old, new = before["changes"], after["changes"]
    changed = sorted(p for p in old.keys() | new.keys() if old.get(p) != new.get(p))
    outside = [p for p in changed if not any(contains(prefix, p) for prefix in before["allow"])]
    print(json.dumps({"changed": changed, "outside": outside,
                      "review_preexisting": [p for p in changed if p in old]}, ensure_ascii=False))
    return int(bool(outside))
