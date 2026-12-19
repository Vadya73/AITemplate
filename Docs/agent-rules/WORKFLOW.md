# Development workflow

Read only relevant sections. [Root rules](../../AGENTS.md) apply throughout.
Check nested instructions and [project facts](PROJECT.md) when unfamiliar. Use existing conventions unless the user specifies otherwise.

## Communication and scope

Read .agent/preferences.json once if available. Match the user's language when language is auto.
Use docs_language for new project prose, preserve existing languages and identifiers.
Brief answers give results, evidence and limits. Standard adds rationale. Detailed adds relevant tradeoffs.
Share plans according to planning. A plan alone is not a request for approval.
For major work establish acceptance criteria and checks before dependent edits.
Separate evidence from hypotheses. Investigate plausible causes and explain the confirmed one simply.
Group consequential questions with a recommendation. Handle routine reversible details independently.
Do not expand the task to adjacent issues. Complete authorized work through verification.

## Changes and data

- Inspect existing changes, callers and contracts. Preserve user work and behavior outside the task.
- Commit, publish or push only on request. Never reset unrelated edits or use destructive Git operations without authorization.
- Never access local or live databases, use SQL clients or apply or revert migrations. Prepare parameterized SQL and migration files for the user.
- Keep secrets, credentials and machine permissions out of the repo. Review generators before first use.
- Prefer focused modules, explicit dependencies and existing patterns. Aim for roughly 200 lines where natural. Keep cohesive code together.
- Explain non-obvious intent, constraints or workarounds in comments. Avoid redundant narration.
- For dependencies follow ask, follow-project or avoid. Ask before adding when required, respect project policies and prefer current libraries.

## Verification

For tests=behavior cover changed behavior and regressions, when-useful targets meaningful risk, on-request limits authoring to explicit requests.
Always meet applicable project requirements and run relevant existing checks. Never install a test framework by assumption.
Test observable contracts and failures. Follow verification preferences, broaden for risk and report blockers.
Check compilation, tools and Editor behavior before claiming success. Include evidence for UI and generated changes in PRs.
Keep requested commits focused and follow local task numbering.

## Documentation

Update changed documented contracts with the code. Consult [selected sections](../INDEX.md), pitfalls and coverage.
Follow the [playbook](../_brain/playbooks/document-a-mechanic.md) for complex mechanics and non-obvious contracts.
Keep durable decisions in memory, unfinished work in handoff and completed task reports in Git or PRs.
Use sync after documentation, source index or configuration changes. Resolve merge conflicts in the source, then regenerate.
Use relative Markdown links and one source line per sentence where practical. Respect existing language and style.

## Windows

Prefer equivalent native or MCP tools. Group checks, hide background helpers and use rg for targeted search.
Use PowerShell -LiteralPath where appropriate. Verify absolute paths before recursive moves or removals.
Never pass deletion from PowerShell to cmd or construct file operations from command strings.
