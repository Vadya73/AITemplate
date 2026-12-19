# Document a subsystem

Document complex behavior, integrations, persistence, external contracts and decisions that span files.
Update an existing page if its contract changed. Skip new pages for obvious one-off UI fixes.

1. Find related [pages](../../INDEX.md), [pitfalls](../registries/Pitfalls.md) and [coverage](../registries/Coverage.md).
2. Copy the [template](../templates/mechanic.md) into Docs/. Describe facts and rationale without copying entire code blocks.
3. Register the Docs-relative path, domain and hint in brain.yaml. Set an explicit stable id when needed.
4. Add real repository-relative inputs to code. Supply tables, config_keys, resources, protocol_keys and handlers as needed.
5. Link neighbors with relative Markdown. For subpages set parent to a registered id and link the child from its parent.
6. Compare prose with code and run `python Scripts/agent.py attest Docs/<page>.md --reviewed` only after a complete review.
   For incomplete work use partial or missing status and leave verified empty.
7. For ordinary regeneration run `python Scripts/agent.py sync`, then `python Docs/_brain/build.py --check`.

## Metadata

Maintain status, owner, code, registry arrays, server_doc, client_doc and custom YAML fields in source.
Attest writes verified and verified_code. Commit dates and generator runs are not reviews.
The generator derives id, title, domain, hint, side, related and parent from configuration and content.

## Structure

Keep owners, flow, invariants, failure handling and key paths on the main page.
Move bulky reference tables and scenarios to children around 2500 words.
Put each confirmed pitfall on its own line beginning with ⚠. Flag hypotheses and keep secrets out.
Add verified user terminology to the [glossary](../glossary.md).
