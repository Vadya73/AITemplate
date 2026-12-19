# Portability and ownership

Follow the [upgrade procedure](SETUP.md) for existing projects. Keep the receipt with the project.
Never copy another project's runtime data, credentials, permissions, sessions, build caches or decision history.

## Version changes

- Unrecorded legacy installations require a reviewed merge. A current manifest cannot reconstruct an old baseline.
- Version 2 introduced recorded ownership, project checks, explicit review fingerprints and shared workflows.
- Version 3 added bounded context, impact, scope, targeted checks and evaluation counters. Sync after upgrade.
- Version 3.1 moves shared rules and generated labels to English and separates user preferences from project commands.
  Existing project knowledge and glossary entries retain their language. New defaults are chosen during setup.
  No schema change is required for .agent/project.json.

## What travels

Shared rules retain scoped changes, evidence-based reporting, database restrictions, Windows safeguards, C# conventions,
Unity composition and live Editor validation. Workflows are shared through thin Codex and Claude skill entries.
Template checks and documentation generators are portable. The source README, release manifest, installer and release CI stay in the source.
Project maps, configuration, memory, glossary, generated indexes, Claude settings and Obsidian configuration are seeded.
Local choices, permissions and personal workspace state must never enter a release.
Confirm tools, frameworks, SDK versions, localization, serialization, testing and release requirements from the target.
Do not assume any legacy ECS, DI container, Unity package, server layout, account or database access.
