# Agent CLI reference

Run `python Scripts/agent.py <command>` from the project root with Python 3.10+ and PyYAML.
Review executable project commands before first use. Never put secrets in configuration.

| Command | Behavior |
|---|---|
| init | Ask for [preferences](SETUP.md) and save them in the project |
| init --show | Read saved choices or display unsaved defaults |
| init --defaults | Fill missing choices, preserving saved ones |
| doctor [--strict] [--json] | Inspect environment, metadata, adaptation and settings. Strict treats warnings as errors |
| context "topic" | Rank glossary entries, C# symbols, document metadata, headings and code paths |
| impact src/file.py | Find explicitly linked docs and checks by path |
| status [--compact] [--domain Project] | Inspect review fingerprints and Git history, including nested files. Default output is JSON |
| sync | Rebuild derived frontmatter and indexes, writing only changes |
| attest Docs/page.md --reviewed | Record a completed review and code hashes, then sync |
| verify fast | Check documentation, links, skills and fast product steps |
| verify full | Include fast, full and enabled tooling tests |
| verify affected --path src/file.py | Select applicable fast steps. Repeat --path for every affected file |

## Optional tools

See [code analysis](ANALYSIS.md) for semantic setup, symbol, references, callers, implementations, impact --semantic, architecture, cache status and cache clear.
See [evaluation](EVALUATION.md) for benchmarks and reports.

## Search

Context and impact read local indexes without opening source files. Use `--limit 6 --budget 1500` to tune output.
Limits are 1–100 results and 64–50000 characters including LF. Search splits camel case and matches words case-insensitively.
Try alternate terms for inflected words. Confirm definitions, references and public consumers with targeted search or an IDE.
A stale label reflects the last sync. Missing matches do not establish that no dependency exists.
Use status for current diagnostics. Git history can be incomplete. Hash equality cannot verify prose or undeclared dependencies.

## Scope

From a Git root with an existing HEAD, use a unique task ID of 1–64 letters, digits, hyphens or underscores.

```powershell
python Scripts/agent.py scope start fix42 --allow src/shop --allow tests/test_shop.py
python Scripts/agent.py scope check fix42
```

Paths are literal, repository-relative and include descendants. Named snapshots in `~/.cache/agent-scopes/` contain Git state, paths and hashes.
Start never overwrites a snapshot. Remove obsolete snapshots when no longer needed.
Check compares staged, unstaged and untracked changes. Exit 1 indicates an error or out-of-scope edits.
Review files in review_preexisting even after success. HEAD changes invalidate the comparison.
Concurrent changes are included. Ignored files and reads are invisible. Scope neither blocks actions nor rolls them back.

## Executable checks

In `.agent/project.json`, verification.fast and verification.full are arrays of trusted steps. Example for an existing Python test:

```json
{
  "name": "Feature tests",
  "paths": ["src/feature", "tests/test_feature.py"],
  "argv": ["{python}", "-B", "-m", "unittest", "tests.test_feature"],
  "cwd": ".",
  "timeout_seconds": 60
}
```

Only name and argv are required. Arguments run without a shell. Use a suitable interpreter for batch files.
The runner substitutes {python} and {root}. The working directory must stay inside the project.
Never configure migrations, database connections, publication or releases as checks.
Steps without paths always run in their profile. For affected checks, any unmapped input triggers all fast steps.
Keep shared checks global. Fast and full always ignore path filtering. Use broader checks for shared dependencies.
All profiles include infrastructure checks. The release also validates its manifest and always runs tooling tests in full.
Installed projects opt into tooling tests with verification.tooling_tests. Additional commands may have side effects.
Exit 0 means the selected checks passed, 1 indicates failure, 2 means missing product checks in an installation.
Use --compact for shortened output per step. Add --log ../unique.log to save completed output in a new UTF-8 file outside the project.
Logs may contain secrets. Never infer absence of warnings from a shortened report.

## Stop hook

Claude settings point to a check-only hook. Verify registration in the actual client.
Configure hook.mode as check or off. The hook never runs sync. By default it reports issues.
With enforce enabled it can block Stop once. A repeated stop_hook_active event avoids a blocking loop.
Successful checks can be cached in the system temp directory using paths, sizes and modification times.
The hook still scans inputs. Disable hook.cache or run verify after restoring files with unchanged size and timestamps.
Manual checks and CI bypass this cache. Group timeouts are positive seconds up to 1800.
Use environment permissions to enforce access limits. Markdown and shell matching cannot protect credentials.

## Releases

See [installation and upgrades](SETUP.md). The release manifest contains a version, ownership and SHA-256 per path.
Managed tools can update against the receipt baseline. Seed files belong to the destination.
Local edits are checked again before writes. The installer does not automatically delete retired files or restore local deletions.
