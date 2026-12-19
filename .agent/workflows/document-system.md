# Document a subsystem

Use for lasting contracts, integrations or mechanics. Keep typo fixes lightweight.
Find the relevant page through [the index](../../Docs/INDEX.md) and inspect the source it describes.
Explain state ownership, flow, invariants, failures and extension points. Keep accurate existing material and flag assumptions.
Follow the [playbook](../../Docs/_brain/playbooks/document-a-mechanic.md). Use repository-relative code paths.
After comparing text to source run `python Scripts/agent.py attest Docs/<page>.md --reviewed`.
For incomplete work use partial status, no new verification date and `python Scripts/agent.py sync`.
Run `python Scripts/agent.py verify fast`. Fix inputs, never generated files. For analysis only, report findings without writing.
