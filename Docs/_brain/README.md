# Second Brain

Use [the index](../INDEX.md) or `python Scripts/agent.py context "topic"` to find evidence.
Load only useful sections. Check referenced code and current tests. The index is a navigation aid.
The repository root can serve as an Obsidian vault. Keep links relative and avoid machine-specific workspace settings.

## Sources

- brain.yaml defines the project title, side, domains, registered docs, hints, parent hierarchy, roots and optional data map.
- Document keys are relative to Docs/. Source references in code arrays are relative to the project root.
- [Glossary](glossary.md) connects user terminology to identifiers. Keep project vocabulary in its original language.
- [Playbooks](playbooks/) cover documentation, mechanics, resources, localization and protocols.
- [Memory](../Memory/) separates long-lived decisions from unfinished work.
- data entries have what and when fields. Only open specific authorized files. Never query a database.

## Generate and check

Install dependencies with `python -m pip install -r Docs/_brain/requirements.txt`.
From the root run `python Scripts/agent.py sync` after source changes.
Use `python Docs/_brain/build.py --check` to check reproducibility and links without writing.
Use `python Scripts/agent.py status --compact` for current diagnostics.
Follow the [review procedure](playbooks/document-a-mechanic.md) before recording verification.

The generator derives metadata, navigation, section ranges, DATA, registries, context.jsonl and symbols.tsv.
Edit inputs and regenerate after merges. Reports are deterministic and independent of Git history and current date.
Date and code fingerprints belong to an explicit human or agent review. Ordinary sync cannot establish accuracy.
Directory references hash nested files and can be costly. Prefer narrow paths.

## Registries and limits

Protocol keys are scoped to a type. Resource names and handler matches are hints.
Supply explicit metadata for arbitrary names, tables, configuration and integrations. Warning lines feed Pitfalls.
Coverage records paths and modules mentioned in docs. It cannot prove completeness.
Stale records missing review or changed inputs. Check Git separately for commits and dirty paths.
The heuristic C# index may miss complex declarations, overloads and serialized Unity references.
Verify exact usage in source, a language server or the Editor. Exclude generated, vendor and cache trees from scan roots.
See [CLI reference](../agent-rules/OPERATIONS.md) for path filters and optional counterpart links in brain.yaml.
