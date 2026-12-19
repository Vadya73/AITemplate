<h1 align="center">AITemplate</h1>

<p align="center"><strong>Shared project rules, searchable documentation and repeatable checks for Codex and Claude Code.</strong></p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#upgrade">Upgrade</a> ·
  <a href="Docs/agent-rules/SETUP.md">Agent setup guide</a> ·
  <a href="Docs/agent-rules/OPERATIONS.md">CLI reference</a>
</p>

Install AITemplate in an existing repository so both agents can find the same code, follow the same conventions and run the same checks. Rules and project knowledge live in plain text alongside your code.

## How it works

Suppose you ask an agent to fix a rounding error at checkout. In a project with payment docs and tests configured, the agent can narrow the task in three steps.

| Step | Command | Result |
| --- | --- | --- |
| Find the rule | `python Scripts/agent.py context "rounding"` | Relevant headings, source paths and symbols |
| Trace the change | `python Scripts/agent.py impact src/payments` | Documents and checks linked to that directory |
| Test the fix | `python Scripts/agent.py verify affected --path src/payments --compact` | Matching tests, shared checks and a short report |

The [Second Brain](Docs/_brain/README.md) indexes Markdown, a glossary and optional C# symbols locally. It flags pages for review when their linked source files change. No hosted index or MCP server is required.

## Code analysis

Use the built-in index for quick lookups. For overloaded methods, interface implementations and dependency checks, [enable Roslyn or connect an existing language server](Docs/agent-rules/ANALYSIS.md). Semantic tools run on demand. Normal setup requires no .NET SDK.

| Question | Tool |
| --- | --- |
| Who calls this overload? | `callers` |
| Which classes implement this interface? | `implementations` |
| What depends on this file? | `impact --semantic` |
| Does the UI reference a forbidden module? | `architecture` |

[Local performance measurements](BENCHMARKS.md) cover CLI latency, incremental indexing and Roslyn startup.

## Quick start

You need **Python 3.10+** and an existing project. Clone AITemplate **beside** your project. Replace `MyApp` below with your project's folder name.

```sh
git clone https://github.com/Vadya73/AITemplate.git
cd AITemplate
```

### Option A. Ask your agent

Open the AITemplate folder in Codex or Claude Code and paste this request.

> Follow Docs/agent-rules/SETUP.md to install AITemplate in ../MyApp. Preview the changes, preserve existing rules and ask me for my preferences. Configure checks from the project's existing commands, then verify the installation.

### Option B. Use the terminal

Preview the file changes from the AITemplate folder.

```sh
python Scripts/install_template.py ../MyApp --dry-run
```

If the plan looks right, install and follow the prompts. The installer leaves your README and ignore rules intact. [Resolve conflicts](Docs/agent-rules/SETUP.md#legacy-migration-without-a-receipt) before retrying.

```sh
python Scripts/install_template.py ../MyApp
cd ../MyApp
python -m pip install -r Docs/_brain/requirements.txt
python Scripts/agent.py doctor
```

In **MyApp**, fill in the [project profile](Docs/agent-rules/PROJECT.md), register documents and source roots in [brain.yaml](Docs/_brain/brain.yaml), and add your build or test commands to [.agent/project.json](.agent/project.json).

```sh
python Scripts/agent.py sync
python Scripts/agent.py verify fast --compact
```

**Exit code 2** means the selected profile has no product checks. Add a [verification step](Docs/agent-rules/OPERATIONS.md#executable-checks) and run it again.

## Project preferences

Run `python Scripts/agent.py init` in your project to change preferences, or `init --show` to inspect them.

| Setting | Options |
| --- | --- |
| Replies and new documentation | Choose each language separately. The wizard supports English and Russian prompts and accepts other language names |
| Answer length and planning | Brief, standard or detailed replies. Plans for complex tasks, always or on request |
| Writing tests | When behavior changes, when useful or only on request |
| Running checks | Based on risk, fast or full |
| New dependencies | Ask first, follow project conventions or avoid additions |
| Code analysis | Lightweight, balanced (default), advanced or custom |

These choices are shared through `.agent/preferences.json`. Existing project requirements still apply.

## Upgrade

Keep `.agent/template-lock.json` in your project. It records the installed version and lets the installer distinguish local edits from upstream changes.

From a **newer AITemplate checkout**, preview the update. Review the plan before running the second command.

```sh
python Scripts/install_template.py ../MyApp --update --dry-run
python Scripts/install_template.py ../MyApp --update
```

Project preferences, documentation and memory survive updates. In MyApp, run `python Scripts/agent.py sync` and `python Scripts/agent.py verify fast --compact` again.

For [conflicting edits](Docs/agent-rules/SETUP.md#upgrade-a-recorded-installation) or [older installations without a lock file](Docs/agent-rules/SETUP.md#legacy-migration-without-a-receipt), follow the migration instructions.

## Reference

- [Agent rules](AGENTS.md) and [Claude Code integration](CLAUDE.md)
- [Scope checks](Docs/agent-rules/OPERATIONS.md#scope) for spotting edits outside the task
- [Agent evaluation](Docs/agent-rules/EVALUATION.md) with 25 scenarios, benchmarks and Codex token metrics
- [C# conventions](Docs/agent-rules/CSHARP.md) and [Unity Editor workflow](Docs/agent-rules/UNITY.md)

<details>
<summary>Maintaining a template release</summary>

Run these commands only in the template source. Replace the version with the intended release number and review the manifest before distribution.

```sh
python Scripts/agent.py sync
python Scripts/refresh_manifest.py --version 4.0.0
python Scripts/agent.py verify full
```

</details>
