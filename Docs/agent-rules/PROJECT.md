# Project profile

Fill this in from the destination. Blank fields are unknown. Do not block unrelated work on them.
See [setup](SETUP.md) and [commands](OPERATIONS.md). Keep preferences in .agent/preferences.json.

## Scope

- Product, users, scenarios and platforms: unknown
- Release state, compatibility promises and related repositories: unknown

## Architecture

- Languages, runtimes, engine versions and evidence: unknown
- Installed packages, tools, entry points and startup order: unknown
- Modules, responsibilities and allowed dependencies: unknown
- Data, configuration and translation owners: unknown
- DI, events, timers, UI, assets and legacy restrictions: follow verified existing patterns

## Commands

Store executable argv in .agent/project.json. Record purpose, working directory, environment requirements and last check here.
Set project.name, project.kind and project.configured after adaptation.

| Task | Command | Status |
|---|---|---|
| Product build, tests, lint, formatting and code generation | Unknown | Unverified |
| Environment | `python Scripts/agent.py doctor` | Check after installation |
| Documentation | `python Scripts/agent.py sync` | Check after installation |
| Verification | `python Scripts/agent.py verify fast` or `verify full` | Configure trusted product commands |

## Local exceptions

Record branch and commit conventions, stable IDs, generated files and owners, approved generators, localization and serialization.
Ask about consequential side effects before running unknown generators. Remove resolved questions.

## Knowledge base

Configure title, side, domains, docs and real source roots in Docs/_brain/brain.yaml.
Symbol and coverage roots start at Docs/. Document code paths start at the project root.
Index narrow source trees only. Exclude vendor code, Library, Temp, Packages and caches.
The bundled symbol index supports C#. Use targeted search or an existing language server for other languages.
