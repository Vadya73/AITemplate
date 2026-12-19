"""Prepare isolated agent tasks, score artifacts and compare matching runs. No model calls."""

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
from agentlib.evals import prepare, score
from agentlib.metrics import trace_metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("prepare")
    new.add_argument("output", type=Path)
    setup = new.add_mutually_exclusive_group()
    setup.add_argument("--template", type=Path, help="Trusted alternative template release")
    setup.add_argument("--plain", action="store_true", help="No template infrastructure")
    new.add_argument("--variant", required=True)
    new.add_argument("--model", required=True, help="Exact agent/model/settings label for a fair comparison")
    check = commands.add_parser("score")
    check.add_argument("run", type=Path)
    metrics = commands.add_parser("metrics", help="Extract counters from codex exec --json")
    metrics.add_argument("--elapsed-seconds", type=float)
    metrics.add_argument("--files-inspected", type=int)
    metrics.add_argument("trace", type=Path)
    metrics.add_argument("--run", type=Path, help="Create metrics.json beside an evaluation workspace")
    compare = commands.add_parser("compare")
    compare.add_argument("baseline", type=Path)
    compare.add_argument("candidate", type=Path)
    bench = commands.add_parser("benchmark")
    bench.add_argument("--baseline", type=Path, help="Trusted checkout for side-by-side CLI timings")
    bench.add_argument("--repeats", type=int, default=21)
    bench.add_argument("--sizes", nargs="+", type=int, default=[100, 1000, 10000])
    summary = commands.add_parser("report")
    summary.add_argument("folders", nargs="+", type=Path)
    summary.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    if args.command == "benchmark":
        from agentlib.benchmark import benchmark
        data = benchmark(ROOT, args.baseline, args.repeats, args.sizes)
        print(json.dumps(data, indent=2))
        return int(bool(data["regressions"]))
    if args.command == "report":
        from agentlib.benchmark import markdown, report as summarize
        data = summarize(ROOT, args.folders)
        print(markdown(data) if args.markdown else json.dumps(data, indent=2))
        return 0
    if args.command == "metrics":
        import math
        totals = trace_metrics(args.trace)
        for key in ("elapsed_seconds", "files_inspected"):
            value = getattr(args, key)
            if value is not None:
                if not math.isfinite(value) or value < 0:
                    raise ValueError(f"Invalid {key}")
                totals[key] = value
        data = json.dumps(totals, indent=2, sort_keys=True)
        if args.run:
            if not (args.run / "run.json").is_file():
                raise ValueError("Expected an evaluation directory with run.json")
            with (args.run / "metrics.json").open("x", encoding="utf-8") as handle:
                handle.write(data + "\n")
        print(data)
        return 0
    if args.command == "prepare":
        print(f"Prepared {prepare(ROOT, args.output, args.variant, args.model, args.template, args.plain)} cases. Run each task.md in its workspace using your agent.")
        return 0
    if args.command == "score":
        report = score(ROOT, args.run)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["passed"] else 1
    left, right = score(ROOT, args.baseline), score(ROOT, args.candidate)
    if any(left[key] != right[key] for key in ("suite_hash", "model", "case_id")):
        raise ValueError("Comparison requires identical suite, model/settings and case")
    delta = {key: value - left["metrics"][key] for key, value in right["metrics"].items()
             if type(value) in (int, float) and type(left["metrics"].get(key)) in (int, float)}
    print(json.dumps({"baseline": left, "candidate": right, "delta": delta}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        sys.exit(f"Evaluation error: {error}")
