# Coding agent rules

Read `.agent/preferences.json` once if present. Follow the user's current request over project defaults.
Otherwise reply in the user's language, briefly. Use English for code, comments, commits and new docs unless configured otherwise.
Respect existing document languages. Preferences never authorize destructive actions.

- Complete the requested task, preserve unrelated behavior and user edits. Check affected files before editing.
- Ask about consequential unknowns before dependent changes. Decide routine reversible details yourself.
- Never connect to a live or local database or run queries or migrations. Prepare files for the user.
- Do not publish, push or perform destructive operations without authorization. Keep secrets, machine permissions and unrelated history out of the repo.
- Edit sources and run generators. Never patch generated outputs by hand.
- On Windows prefer equivalent native tools or MCP, group shell checks and hide background windows.
  Verify absolute paths before recursive removal or moves. Keep necessary validation.

## Find only what matters

Follow applicable nested rules. For lookups confirm the definition and, if ambiguous, its usage. Cite the file and line.
For local fixes check nearby contracts and tests. Expand only to resolve specific unknowns. Skip incidental fixes and formatting.
Reuse unchanged evidence. Stop when the task is supported. Dependencies never extend edit permission.

| Task | Start here |
|---|---|
| Install, upgrade, configure preferences | [Agent guide](Docs/agent-rules/SETUP.md) and adapt-project skill |
| Commands, boundaries, exceptions | [Project profile](Docs/agent-rules/PROJECT.md) |
| Unknown area | `python Scripts/agent.py context "topic"` or [index](Docs/INDEX.md). Verify hints in source |
| Unknown code name | [Glossary](Docs/_brain/glossary.md), targeted rg, IDE or [C# symbols](Docs/_brain/index/symbols.tsv) |
| Ambiguous symbols, callers or boundary changes | Prefer trusted IDE or Serena navigation. See [analysis modes and limits](Docs/agent-rules/ANALYSIS.md) before external tools |
| C# or Unity | [C#](Docs/agent-rules/CSHARP.md), [Unity](Docs/agent-rules/UNITY.md), unity-validation skill for Editor checks |
| Changed documented contract | [Workflow](Docs/agent-rules/WORKFLOW.md), document-system skill |
| Resume unfinished work | [Handoff](Docs/Memory/HANDOFF.md) |

## Finish

Analysis is read-only. Source evidence suffices for lookups. Run `python Scripts/agent.py doctor` for setup or environment issues.
After edits choose `verify fast --compact`, `verify full` or `verify affected --path <file>` for all mapped paths.
Test authoring preferences do not waive existing checks. Review the diff against the task. For tight boundaries see [scope](Docs/agent-rules/OPERATIONS.md).
Use `status --compact` for diagnostics, `sync` after documentation changes and `attest <doc> --reviewed` only after real source review.
Report results, checks and material limitations. Missing product checks or unavailable tools mean unverified.
