"""Explicit analysis only. No provider starts during checks or installation."""

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from .common import brain, load, project_path
from .context import impact, search
from .preferences import read


def invoke(argv, cwd, timeout, data=""):
    result = subprocess.run(argv, cwd=cwd, input=data, text=True, encoding="utf-8", errors="replace",
                            env={**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
                                 "DOTNET_CLI_UI_LANGUAGE": "en", "DOTNET_NOLOGO": "1"},
                            capture_output=True, timeout=timeout,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        raise ValueError((result.stderr or result.stdout or "Provider failed").strip()[:500])
    return result.stdout.strip()


def helper(root, setup=False):
    source = root / "Scripts/semantic"
    inputs = {p.stem: p.read_bytes() for p in (source / "Program.cs.txt", source / "Analyzer.csproj.txt")}
    key = hashlib.sha256(b"".join(inputs.values())).hexdigest()[:20]
    folder = Path.home() / ".cache/aitemplate/roslyn" / key
    dll = folder / "out/Analyzer.dll"
    if setup:
        folder.mkdir(parents=True, exist_ok=True)
        for name, data in inputs.items():
            (folder / name).write_bytes(data)
        (folder / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>")
        invoke(["dotnet", "build", "Analyzer.csproj", "-o", "out", "--disable-build-servers",
                "-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
                "--configfile", "NuGet.Config", "-v:q"], folder, 120)
    return dll


def rules_for(root):
    rules = load(root).get("architecture", {}).get("rules", [])
    if not isinstance(rules, list) or not rules:
        raise ValueError("Configure architecture.rules in .agent/project.json")
    return rules


def roslyn(root, args):
    if not args.trusted_project:
        raise ValueError("Select a trusted .sln or .csproj with --trusted-project, or use IDE tools")
    project = (root / project_path(args.trusted_project)).resolve()
    if not project.is_relative_to(root) or not project.is_file() or project.suffix.lower() not in (".sln", ".slnx", ".csproj"):
        raise ValueError("Expected an existing project or solution inside this checkout")
    dll = helper(root)
    if not dll.is_file():
        raise ValueError("Run semantic setup separately after reviewing the helper")
    rules = rules_for(root) if args.command == "architecture" else []
    output = invoke(["dotnet", str(dll), str(root), str(project), args.command, args.query, str(args.limit)],
                    root, args.timeout, json.dumps(rules))
    return json.loads(output.splitlines()[-1])


def emit(lines, limit, budget):
    shown = []
    for line in lines:
        if len(shown) >= limit or len(line) + 1 > budget:
            break
        shown.append(line)
        budget -= len(line) + 1
    if len(shown) < len(lines):
        while shown and budget < 14:
            budget += len(shown.pop()) + 1
        shown.append("[truncated]")
    print("\n".join(shown))


def dispatch(root, args):
    if args.command == "cache":
        symbols = brain(root).symbols
        path = symbols.cache_path(root)
        if args.action == "clear":
            path.unlink(missing_ok=True)
        print(f"Symbol cache: {len(symbols.read_cache(path))} files | {path}")
        return 0
    if args.command == "semantic":
        dll = helper(root, args.action == "setup")
        print("Roslyn ready" if dll.is_file() else "Roslyn not set up")
        return int(args.action == "setup" and not dll.is_file())
    mode = read(root).get("analysis", "balanced")
    options = load(root).get("analysis", {}) if mode == "custom" else {}
    if args.limit is None:
        args.limit = options.get("max_results", 24 if mode == "advanced" else 12)
    if args.budget is None:
        args.budget = options.get("budget", 6000 if mode == "advanced" else 2000)
    if not (1 <= args.limit <= 100 and 64 <= args.budget <= 50000 and 1 <= args.timeout <= 180):
        raise ValueError("Expected limit 1..100, budget 64..50000 and timeout 1..180")
    if args.lsp == []:
        raise ValueError("Provide a trusted language server executable")
    if args.lsp and args.trusted_project:
        raise ValueError("Select one provider")
    base = root / "Docs/_brain"
    extra = []
    if args.command in ("architecture", "impact"):
        args.query = project_path(args.query)
        if args.command == "impact":
            extra = [line for _, line in sorted(impact(root, base, args.query), reverse=True)]
            source = (root / args.query).resolve()
            if source.is_relative_to(root) and (root / "Assets").is_dir():
                folder = source if source.is_dir() else source.parent
                while folder != root:
                    boundaries = sorted([*folder.glob("*.asmdef"), *folder.glob("*.asmref")])
                    if boundaries:
                        extra.insert(0, "Unity assembly: " + boundaries[0].relative_to(root).as_posix())
                        break
                    folder = folder.parent
    start = time.perf_counter()
    try:
        if mode == "lightweight":
            raise ValueError("Lightweight mode")
        if args.lsp:
            from .lsp import query
            result = query(root, args)
        else:
            result = roslyn(root, args)
    except (ValueError, OSError, subprocess.SubprocessError, EOFError) as error:
        print("Semantic analysis unavailable:", str(error)[:500], file=sys.stderr)
        if args.command != "architecture":
            hints = extra or [line for _, line in sorted(search(base, args.query), reverse=True)]
            emit(["Approximate index only"] + hints, args.limit, args.budget)
        return 2
    if args.profile:
        print(json.dumps({"elapsed_ms": round((time.perf_counter() - start) * 1000, 1),
                          "helper_peak_bytes": result.get("peakBytes")}), file=sys.stderr)
    warnings = result["warnings"]
    rows = result["rows"]
    source = "LSP" if args.lsp else "Roslyn"
    lines = [source + " | static results only"] + ["Partial: " + w for w in warnings] + extra + rows
    if not rows:
        lines.append("No matching static edges or symbols")
    emit(lines, args.limit + 1, args.budget)
    if args.command == "architecture" and rows:
        return 1
    return 2 if warnings else 0
