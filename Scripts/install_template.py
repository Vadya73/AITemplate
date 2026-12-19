"""Install/update a versioned agent template, preserving project-owned data."""

import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
for stream in (sys.stdin, sys.stdout, sys.stderr):
    if stream is not None:
        stream.reconfigure(encoding="utf-8")
from agentlib.install import apply, plan
from agentlib.preferences import initialize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    prompts = parser.add_mutually_exclusive_group()
    prompts.add_argument("--no-input", action="store_true", help="Defer preferences to agent.py init")
    prompts.add_argument("--interactive", action="store_true", help="Ask initial questions even with redirected input")
    parser.add_argument("--update", action="store_true", help="Update using the recorded base hashes")
    parser.add_argument("--accept-merged", action="append", default=[], metavar="PATH", help="Record an explicitly reviewed manual merge; keep its local contents")
    args = parser.parse_args()
    result = plan(Path(__file__).resolve().parents[1], args.destination, args.update, args.accept_merged)
    for relative, action in result["actions"]:
        print(f"PLAN {action.upper()} {relative}")
    for message in result["kept"]:
        print(f"KEEP {message}")
    for message in result["conflicts"]:
        print(f"CONFLICT {message}")
    if result["conflicts"]:
        print("Nothing written. Resolve conflicts and repeat --dry-run.")
        return 1
    if not args.dry_run:
        apply(result)
    print(f"{'Planned' if args.dry_run else 'Written'}: {len(result['actions'])}, version {result['receipt']['template_version']}")
    print("Follow Docs/agent-rules/SETUP.md in the destination.")
    if not args.dry_run and not (args.destination / ".agent/preferences.json").exists():
        if not args.update and not args.no_input and sys.stdin and (args.interactive or sys.stdin.isatty()):
            try:
                initialize(args.destination, interactive=True)
            except (EOFError, KeyboardInterrupt):
                print("Installed. Resume preferences with python Scripts/agent.py init")
        else:
            print("Preferences pending. Ask the user and run python Scripts/agent.py init in the destination.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"Template error: {error}")
