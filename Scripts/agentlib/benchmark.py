"""Local and opt-in. Excludes product code and model calls."""

import math
import statistics
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from .common import brain, run


def timed(fn, *args, **kwargs):
    start = time.perf_counter()
    result = fn(*args, **kwargs)
    return result, round((time.perf_counter() - start) * 1000, 3)


def benchmark(root, baseline, repeats, sizes):
    if not 3 <= repeats <= 101 or not all(1 <= n <= 20000 for n in sizes):
        raise ValueError("Use 3..101 repetitions and sizes 1..20000")
    results = {"repeats": repeats, "commands": {}, "index": [], "regressions": []}
    variants = {"candidate": root}
    if baseline:
        variants["baseline"] = baseline.resolve()
    for command in (["context", "Architecture"], ["impact", "Scripts/agent.py"]):
        samples = {key: [] for key in variants}
        for i in range(repeats):
            for key, path in list(variants.items())[::1 if i % 2 else -1]:
                proc, ms = timed(run, path, ["{python}", "-B", "Scripts/agent.py", *command])
                if proc.returncode:
                    raise ValueError(proc.stderr)
                samples[key].append(ms)
        row = {k: {"median_ms": statistics.median(v), "p95_ms": sorted(v)[math.ceil(.95 * repeats)-1]}
               for k, v in samples.items()}
        if baseline:
            ratio = row["candidate"]["median_ms"] / row["baseline"]["median_ms"]
            row["delta_percent"] = round(100 * (ratio - 1), 2)
            if ratio > 1.10:
                results["regressions"].append(command[0])
        results["commands"][command[0]] = row

    symbols = brain(root).symbols
    for n in sizes:
        with tempfile.TemporaryDirectory() as home:
            folder = Path(home)
            docs, src = folder / "Docs", folder / "src"
            docs.mkdir()
            src.mkdir()
            for i in range(n):
                (src / f"T{i}.cs").write_text(f"public class T{i}\n{{\n" +
                    "".join(f" public int Method{j}() => {j};\n" for j in range(10)) + "}\n")
            info = {"files": n}
            with patch.object(symbols, "cache_path", return_value=folder / "test.json"):
                for phase in ("cold", "warm", "edit", "uncached"):
                    if phase == "edit":
                        (src / "T0.cs").write_text("public class Renamed {}\n")
                    stats = {}
                    rows, ms = timed(symbols.scan, str(docs), ["../src"], cache=phase != "uncached", stats=stats)
                    info[phase] = {"ms": ms, **stats}
                    if phase == "edit":
                        edited = symbols.render(rows)
                    if phase == "uncached" and edited != symbols.render(rows):
                        raise ValueError("Incremental result differs from full scan")
                info["cache_bytes"] = (folder / "test.json").stat().st_size
            results["index"].append(info)
    return results


def report(root, folders):
    from .evals import score, suite
    cases = suite(root)[0]["cases"]
    groups = {}
    seen = set()
    model = None
    for folder in folders:
        if folder.resolve() in seen:
            raise ValueError("Repeated run directory")
        seen.add(folder.resolve())
        batch = [score(root, folder / case["id"]) for case in cases]
        model = model or batch[0]["model"]
        variant = batch[0]["variant"]
        if any(r["model"] != model or r["variant"] != variant for r in batch):
            raise ValueError("Expected matched settings and one variant per directory")
        groups.setdefault(variant, []).extend(batch)
    summary = {}
    for key, batch in groups.items():
        fields = sorted(set().union(*(row["metrics"] for row in batch)))
        metrics = {}
        for field in fields:
            values = [r["metrics"].get(field) for r in batch if type(r["metrics"].get(field)) in (int, float)]
            if values:
                metrics[field] = {"n": len(values), "median": statistics.median(values), "sum": sum(values)}
        reviewed = sum(r["manual_review"] is not None for r in batch)
        passed = sum(r["passed"] for r in batch)
        summary[key] = {"tasks": len(batch), "reviewed": reviewed, "passed": passed,
                        "success_rate": passed / len(batch) if reviewed == len(batch) else None, "metrics": metrics}
    return {"model": model, "variants": summary}


def markdown(data):
    lines = ["# Agent evaluation", "", "Model settings: " + data["model"]]
    for name, result in data["variants"].items():
        lines.extend(["", "## " + name, "", f"Reviewed {result['reviewed']}/{result['tasks']}, passed {result['passed']}",
                      "", "| Metric | Samples | Median | Sum |", "|---|---:|---:|---:|"])
        for field, info in result["metrics"].items():
            lines.append(f"| {field} | {info['n']} | {info['median']} | {info['sum']} |")
    return "\n".join(lines)
