import os
import re
import subprocess
from pathlib import Path


def _git(repo_root, args):
    try:
        result = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=repo_root,
                                capture_output=True, text=True, encoding="utf-8", timeout=45,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return result.stdout if result.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def scan(docs, repo_root, out_dir, link_fn):
    root = _git(repo_root, ["rev-parse", "--show-toplevel"])
    valid_git = bool(root and Path(root.strip()).resolve() == Path(repo_root).resolve())
    paths = {path for doc in docs for path in doc["auto"]["code"]}
    history = _git(repo_root, ["log", "--format=DATE:%cs", "--name-only", "--", *sorted(paths)]) if valid_git and paths else ""
    dates, current = {}, None
    for line in (history or "").splitlines():
        if re.fullmatch(r"DATE:\d{4}-\d{2}-\d{2}", line):
            current = line[5:]
        elif line.strip() and current:
            dates.setdefault(line.strip().replace("\\", "/"), current)
    dirty = set()
    if valid_git:
        for args in (["diff", "--name-only", "-z"], ["diff", "--cached", "--name-only", "-z"],
                     ["ls-files", "--others", "--exclude-standard", "-z"]):
            dirty.update(path.replace("\\", "/") for path in (_git(repo_root, args) or "").split("\0") if path)
    # Git reports files. Roll their latest dates and dirty state up to referenced folders.
    def parents(name):
        while "/" in name:
            name = name.rsplit("/", 1)[0]
            yield name

    latest = {name: (stamp, name) for name, stamp in dates.items()}
    for name, stamp in dates.items():
        for folder in parents(name):
            latest[folder] = max((stamp, name), latest.get(folder, ("", "")))
    changes = {name: name for name in dirty}
    for name in sorted(dirty):
        for folder in parents(name):
            changes.setdefault(folder, name)
    found, notes = {}, []
    if not valid_git or history is None:
        notes.append("Git history unavailable for this root. Commit freshness unknown.")
    for doc in docs:
        verified = doc["meta"].get("verified")
        refs = [Path(p).as_posix() for p in doc["auto"]["code"]]
        missing = [p for p in refs if not os.path.exists(os.path.join(repo_root, p))]
        changed = [changes[p] for p in refs if p in changes]
        newest = max((latest[p] for p in refs if p in latest), default=None)
        reason, stamp, file = None, "—", "—"
        if missing:
            reason, file = "Source path missing", missing[0]
        elif changed:
            reason, file = "Uncommitted changes require review", changed[0]
        elif not verified:
            reason = "No review date"
        elif newest and newest[0] > str(verified):
            reason, stamp, file = "Source committed after review", *newest
        elif refs and any(p not in latest for p in refs):
            reason = "Insufficient Git history for these paths"
        if reason:
            found[doc["id"]] = {"title": doc["meta"]["title"], "link": link_fn(out_dir, doc["path"]),
                                 "verified": verified or "—", "changed": stamp, "file": file, "reason": reason}
    return found, notes
