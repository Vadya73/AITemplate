"""Project checks and explicit documentation operations. No shell command strings."""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]

from agentlib.common import brain, run
from agentlib import preferences


def attest(document):
    module = brain(ROOT)
    docs = module.collect(module.config())
    path = (ROOT / document).resolve()
    doc = next((doc for doc in docs if Path(doc["path"]) == path), None)
    if doc is None:
        raise ValueError("Register the document in brain.yaml first")
    hashes = {relative: module.fingerprints.code_hash(ROOT, relative) for relative in doc["auto"]["code"]}
    if any(value is None for value in hashes.values()):
        raise ValueError("Cannot attest a missing source path")
    meta = doc["meta"]
    meta.update(verified=date.today().isoformat(), verified_code=hashes, status="actual")
    path.write_bytes((module.frontmatter.dump(meta) + "\n" + doc["body"]).encode("utf-8"))
    result = run(ROOT, ["{python}", "-B", "Docs/_brain/build.py"])
    print(result.stdout + result.stderr)
    return result.returncode


def status(compact=False, domain=None):
    module = brain(ROOT)
    docs = module.collect(module.config())
    if domain:
        docs = [doc for doc in docs if doc["meta"]["domain"] == domain]
        if not docs:
            raise ValueError(f"No documents for domain: {domain}")
    current, notes = module_status(module, docs)
    report = module.fingerprints.scan(docs, ROOT)
    if compact:
        print(f"Documents: {len(docs)}, review: {len(set(report) | set(current))}")
        for key in sorted(set(report) | set(current)):
            reasons = [reason for _, reason in report.get(key, {}).get("reasons", [])]
            if key in current:
                reasons.append(current[key]["reason"])
            print(key, " | ".join(dict.fromkeys(reasons)))
        for note in notes:
            print(note)
        return 0
    print(json.dumps({"documentation": report, "git": current, "notes": notes},
                     ensure_ascii=False, indent=2))
    return 0


def module_status(module, docs):
    import importlib.util
    spec = importlib.util.spec_from_file_location("runtime_stale", ROOT / "Docs/_brain/lib/stale.py")
    diagnostic = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(diagnostic)
    return diagnostic.scan(docs, str(ROOT), str(ROOT / "Docs/_brain/registries"), module.render.link)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    preferences.configure(commands.add_parser("init", help="Set project preferences"))
    doctor = commands.add_parser("doctor", help="Read-only environment and adaptation checks")
    doctor.add_argument("--strict", action="store_true")
    doctor.add_argument("--json", action="store_true")
    verify = commands.add_parser("verify", help="Run configured shell-free checks")
    verify.add_argument("profile", choices=("fast", "full", "affected"))
    verify.add_argument("--compact", action="store_true")
    verify.add_argument("--log", type=Path, help="Create a full UTF-8 check log outside the checkout")
    verify.add_argument("--path", action="append", default=[])
    for action in ("context", "impact"):
        lookup = commands.add_parser(action, help="Find indexed hints by topic or path")
        lookup.add_argument("query")
        lookup.add_argument("--limit", type=int, default=6)
        lookup.add_argument("--budget", type=int, default=1500, help="Maximum output characters")
        if action == "impact":
            lookup.add_argument("--semantic", action="store_true", help="Include direct C# dependencies")
    for action in ("symbol", "references", "callers", "implementations", "architecture"):
        query = commands.add_parser(action)
        query.add_argument("query", help="Qualified symbol, file:line:column or architecture source path")
        query.add_argument("--limit", type=int)
        query.add_argument("--budget", type=int)
    for action in ("symbol", "references", "callers", "implementations", "architecture", "impact"):
        query = commands.choices[action]
        query.add_argument("--trusted-project", help="Allow MSBuild to open this trusted solution/project")
        query.add_argument("--lsp", nargs=argparse.REMAINDER, help="Trusted stdio executable and arguments, last option")
        query.add_argument("--profile", action="store_true", help="Print semantic provider cost to stderr")
        query.add_argument("--timeout", type=int, default=30)
    commands.add_parser("cache").add_argument("action", choices=("status", "clear"))
    commands.add_parser("semantic").add_argument("action", choices=("setup", "status"))
    guard = commands.add_parser("scope", help="Compare Git-visible edits with a named snapshot")
    sub = guard.add_subparsers(dest="action", required=True)
    start = sub.add_parser("start")
    start.add_argument("task")
    start.add_argument("--allow", action="append", required=True)
    sub.add_parser("check").add_argument("task")
    commands.add_parser("sync", help="Explicitly rebuild documentation; writes changed outputs")
    diagnostic = commands.add_parser("status", help="Read-only current Git and document diagnostics")
    diagnostic.add_argument("--compact", action="store_true")
    diagnostic.add_argument("--domain")
    review = commands.add_parser("attest", help="Record a real completed review, then sync")
    review.add_argument("document")
    review.add_argument("--reviewed", action="store_true", required=True, help="Confirm the text was actually checked against code")
    args = parser.parse_args()
    if args.command == "init":
        if sys.stdin is not None:
            sys.stdin.reconfigure(encoding="utf-8")
        return preferences.dispatch(ROOT, args)
    if args.command == "impact" and not args.semantic and (args.trusted_project or args.lsp is not None or args.profile):
        parser.error("Use --semantic to select a provider for impact")
    if args.command in ("symbol", "references", "callers", "implementations", "architecture", "cache", "semantic") or getattr(args, "semantic", False):
        from agentlib.analysis import dispatch
        return dispatch(ROOT, args)
    if args.command in ("context", "impact"):
        from agentlib.context import show
        return show(ROOT, args.command, args.query, args.limit, args.budget)
    if args.command == "scope":
        from agentlib.scope import scope
        return scope(ROOT, args.action, args.task, getattr(args, "allow", []))
    if args.command == "doctor":
        from agentlib.checks import doctor
        rows, code = doctor(ROOT, args.strict)
        print(json.dumps(rows, ensure_ascii=False, indent=2) if args.json else "\n".join(f"{r['status'].upper()} {r['name']}: {r.get('detail', '')}" for r in rows))
        return code
    if args.command == "verify":
        from agentlib.checks import verify
        if args.path and args.profile != "affected":
            parser.error("--path is only valid for affected")
        if args.log:
            if args.log.resolve().is_relative_to(ROOT):
                parser.error("--log must be outside the project")
            with args.log.open("x", encoding="utf-8") as log:
                return verify(ROOT, args.profile, args.compact, args.path, log)
        return verify(ROOT, args.profile, args.compact, args.path)
    if args.command == "sync":
        result = run(ROOT, ["{python}", "-B", "Docs/_brain/build.py"])
        print(result.stdout + result.stderr)
        return result.returncode
    return attest(args.document) if args.command == "attest" else status(args.compact, args.domain)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
