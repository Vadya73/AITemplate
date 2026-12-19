# Code navigation and analysis

Start with the smallest source that can settle the question. Use an existing IDE or Serena session for repeated navigation when available. Resolve the qualified symbol first, then ask for references or implementations in the relevant module. Check tool capabilities before assuming support. No MCP registration is required.

| Task | Initial evidence | Suggested initial tokens |
|---|---|---:|
| Minimal | Exact line | 500 |
| Local | Definition and nearby contract | 1,500 |
| Focused | Relevant callers and tests | 3,000 |
| Extended | Module boundaries and affected contracts | 6,000 |
| Deep audit | Explicitly requested dependency paths | 12,000 |

These estimates guide reading across tools. CLI `--budget` counts characters, including line breaks. Expand only for a specific unresolved question. Reuse unchanged evidence. A dependency never expands edit permission. Avoid repeat checks on identical inputs unless investigating instability.

## Modes

Choose with `python Scripts/agent.py init --analysis balanced`. Missing settings in 3.x use balanced. Mode selection alone starts no process.

| Mode | Navigation behavior |
|---|---|
| lightweight | Local hints only. Skip external providers |
| balanced | Prefer available IDE navigation when exact binding matters. CLI default 12 results and 2,000 characters |
| advanced | Inspect direct callers and architectural boundaries for changes across modules. Default 24 results and 6,000 characters |
| custom | Set `analysis.max_results` and `analysis.budget` in .agent/project.json |

Override with `--limit` (1 to 100), `--budget` (64 to 50000) and `--timeout` (1 to 180 seconds, default 30).
Impact keeps its existing 6 results and 1500 characters by default. No automatic server startup in install, context, sync, doctor, standard verification or Stop hooks.

## C# with Roslyn

Review the release and helper sources before setup. Use a compatible .NET SDK with dotnet-format and its MSBuild host (tested with SDK 10.0.103). SDK layouts can vary. Setup builds the helper outside the repository in `~/.cache/aitemplate/roslyn` with package feeds cleared. Repeat setup after changing helper versions or SDKs. Status checks the cached binary's presence.

**Open only trusted projects.** MSBuild can execute project code during loading, including imported targets. Review referenced projects and build files. Do not opt in for an unknown checkout or a strictly read-only review. Do not infer trust from repository settings. Use existing build inputs. The CLI never requests a product restore or Editor startup.

```powershell
python Scripts/agent.py semantic setup
python Scripts/agent.py semantic status
python Scripts/agent.py symbol Damage.Hit --trusted-project Game.sln
python Scripts/agent.py references "Damage.Hit(int)" --trusted-project Game.sln
python Scripts/agent.py callers Core/Damage.cs:18:17 --trusted-project Game.sln
python Scripts/agent.py implementations IDamage --trusted-project Game.sln
python Scripts/agent.py impact Core/Damage.cs --semantic --trusted-project Game.sln --profile
```

Use a project-relative .sln, .slnx (if supported) or .csproj. A single project can miss consumers in other projects.
Coordinates are one-based with UTF-16 columns. Prefer positions for generics, overloads and partial types.
Each invocation loads a fresh workspace. Limit investigation to the affected path. Use `--profile` for elapsed milliseconds and peak helper working set in bytes on stderr. This excludes separate MSBuild hosts.

Impact adds incoming static references and outgoing resolved names to document and check mappings. Follow another edge only if needed. No transitive graph is persisted. Limit warnings, missing projects, generated code, unresolved references, reflection, dynamic calls and conditional compilation constrain coverage. A zero result never proves deletion safe.

For Unity use existing project files and prefer an available Editor bridge for validation. Impact reports the nearest .asmdef or .asmref as a hint. Check assembly constraints, serialized UnityEvents, scenes and prefabs separately when relevant. Never regenerate Unity projects or load Library as a source root for navigation.

## Other languages

Use a trusted stdio language server already installed on the machine. Pass its executable and arguments last. The server may load plugins, create caches or access networks according to its own configuration.

```powershell
python Scripts/agent.py references src/main.py:8:5 --lsp pyright-langserver --stdio
```

Position queries support definition (`symbol`), references, implementations and incoming calls when the server implements them. Servers may still be indexing. Use a running IDE for complex workspaces. Only local locations inside the checkout are shown.

## Module boundaries

Add optional rules to .agent/project.json. Paths are project-relative and match whole path segments.

```json
{
  "architecture": {
    "rules": [{"from": "UI", "forbid": ["Data", "Infrastructure/Storage"]}]
  }
}
```

Run `python Scripts/agent.py architecture UI --trusted-project Game.sln` explicitly. Checks resolve direct C# name references in selected sources. Review implicit calls, reflection, missing assemblies and dependencies outside the selection separately. No inferred text match blocks work.

Exit 0 means the query ran, 1 indicates a violation or command error and 2 indicates unavailable or partial analysis, including ambiguous symbols. Check truncation markers. Local fallback hints are approximate. Never report a failed query as a clean check.

## Local index and memory

During sync, configured C# roots are enumerated and hashed. The parser reuses unchanged per-file rows from a project-specific JSON cache outside Git. Source text stays out of the cache. Paths and identifiers may be sensitive. Renames, deletions, edits and parser changes invalidate affected entries. Verification rescans independently. The cache reduces parsing work, not file reads.

```powershell
python Scripts/agent.py cache status
python Scripts/agent.py cache clear
```

Clear removes only this checkout's symbol cache. It does not remove shared Roslyn binaries or scope snapshots.

Create optional pages in Docs/Memory only for durable, verified knowledge. Use the [documentation workflow](WORKFLOW.md) to register them in brain.yaml with domain Memory, specific search hints and real code paths. Use [the playbook](../_brain/playbooks/document-a-mechanic.md) for review. Avoid transcripts and duplicate rules.

| Page | Keep |
|---|---|
| INVARIANTS.md | Constraint, reason, evidence and test that protects it |
| KNOWN_ISSUES.md | Reproduction, affected version, confirmed limitation and removal condition |
| PATTERNS.md | Recurring convention, boundaries and a canonical example |

Use `context` to find relevant sections. Recheck stale facts in source before relying on them.
