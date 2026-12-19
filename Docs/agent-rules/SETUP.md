# Agent guide for installation, upgrade and setup

Run installer commands from a trusted release directory containing `template.json` and `Scripts/install_template.py`.
Use a separate existing destination. Installed projects do not ship the installer. Obtain the intended release path from the user if unknown.
Confirm the destination root, inspect applicable rules and review the current diff, including untracked files.
Keep product code, secrets, machine permissions and unrelated history untouched.

## Choose a route

| Destination state | Action |
|---|---|
| No template files or receipt | Fresh install |
| Matching `.agent/template-lock.json` | Compare template_id and template_version with the release. Upgrade an older version. For the same version check for drift or resume setup |
| Existing rules or old template without a receipt | Follow legacy migration below |
| Different template_id, broken receipt or newer installed release | Resolve provenance or version before writing. Never guess a baseline |

## Fresh install

```powershell
python Scripts/install_template.py "D:/Projects/Game" --dry-run
python Scripts/install_template.py "D:/Projects/Game" --no-input
```

Inspect the plan before applying. A conflict prevents all writes. If the destination already has rules, use legacy migration.
An interactive terminal install without `--no-input` asks the questions below. Chat agents should ask in chat and pass the answers to init.
Use `--interactive` for a fresh install with redirected answers. Dry runs and upgrades never prompt.
The target README and ignore rules remain intact. Merge useful entries from `.agent/ignore.example` selectively.

## Upgrade a recorded installation

```powershell
python Scripts/install_template.py "D:/Projects/Game" --update --dry-run
python Scripts/install_template.py "D:/Projects/Game" --update
```

Review PLAN, KEEP and CONFLICT before applying. Project-owned seed files such as brain.yaml, project.json, memory and glossary retain local values.
Preferences live outside the release manifest. Check new configuration options against local settings manually.
Managed files update when their recorded baseline still matches. Review local deletions and retired files separately.
If both versions changed, compare the released file, installed file and previous release when available.
Preserve local constraints and merge required upstream changes in the destination. Never accept a path without reviewing its final contents.
Repeat the plan with one flag per reviewed path, then use exactly those flags when applying.

```powershell
python Scripts/install_template.py "D:/Projects/Game" --update --accept-merged "AGENTS.md" --dry-run
python Scripts/install_template.py "D:/Projects/Game" --update --accept-merged "AGENTS.md"
```

Acceptance keeps the target text and records the incoming baseline. Do not edit the receipt manually.
A 2.x upgrade needs sync to rebuild the local context index. Keep existing project prose in its original language.
Confirm the new receipt version and repeat the update dry run. Investigate any unexpected writes.

## Legacy migration without a receipt

First look for a trustworthy receipt in the same project's history. Only restore one that belongs to this installation.
Otherwise compare the fresh dry run with existing rules, workflows, scripts and knowledge.
Never fabricate hashes, force an overwrite or delete conflicting files to satisfy the installer.
If the old template has no reliable baseline, merge required files individually, preserving project data.
Use the release manifest as a checklist. Skip unrelated existing files. Document manual ownership and unresolved conflicts.
A manual migration remains manual until a genuine installation baseline is established. Do not report automatic upgrade support.

## Ask once during initialization

From the destination, inspect `.agent/preferences.json` if present. Reuse answers and explicit user instructions.
Ask the language question first in its own message. Offer English, Russian and Other, labeled in both English and Russian.
For Other request a language name or code. Switch immediately to the selected language for every subsequent question,
answer option, explanation and confirmation. In particular use Russian throughout after Russian is selected.
Group remaining missing questions in a short message and offer defaults. The terminal wizard includes English and Russian prompts.
Custom languages use English terminal prompts. A chat agent should translate the remaining questions into the selected language.
Do not ask for preferences on every task. For an older installation without preferences, ask during its first adaptation.
These values are shared project defaults. Do not store private information.

| Ask the user | Setting | Choices, default first |
|---|---|---|
| Which language should I use for replies? | language | English, Russian or Other with a name or code. Explicit --defaults uses auto to match the user |
| Which language for new project docs? | docs_language | English, Russian or Other. Preserve existing file language |
| How much detail in answers? | detail | brief, standard, detailed |
| When should I add or update tests? | tests | behavior for changed behavior, when-useful for risk-based coverage, on-request only when asked |
| Which existing checks should I run? | verification | risk-based, fast, full |
| When should I share a plan? | planning | complex, always, on-request |
| How should I handle new dependencies? | dependencies | ask before adding, follow-project conventions, avoid additions |
| Which [code analysis mode](ANALYSIS.md) should I use? | analysis | balanced, lightweight, advanced, custom |

Use `python Scripts/agent.py init` in a terminal, or pass choices directly from chat.
The example illustrates syntax. Do not infer the user's answers from it.

```powershell
python Scripts/agent.py init --language ru --docs-language en --detail brief --tests behavior --verification risk-based --planning complex --dependencies ask --analysis balanced
python Scripts/agent.py init --show
```

Upgrades from 3.x preserve saved preferences. A missing analysis choice uses balanced. Do not install providers or grant project trust during upgrade.
Flags change only named settings and fill missing keys with defaults. Use `init --defaults` when defaults are accepted.
Enter keeps the displayed value in interactive mode. Existing product checks and explicit requirements still apply.
Planning means showing a plan, without adding an approval gate. Dependencies remain subject to project permissions.
Preferences do not authorize releases, database access or destructive operations.

## Adapt and verify in the destination

1. Confirm Python 3.10+ and PyYAML. If needed use `python -m pip install -r Docs/_brain/requirements.txt` in the project environment.
2. Run `python Scripts/agent.py doctor`. Inspect existing build, CI and test entry points. Ask only about consequential gaps.
3. On initial adaptation fill the [profile](PROJECT.md), product map, architecture and brain.yaml with verified facts.
   Configure trusted argv checks in .agent/project.json. Set project.name, kind and configured only after real adaptation.
   On upgrade preserve existing facts and commands. Never rerun onboarding from scratch.
4. Run `python Scripts/agent.py sync`, then `python Scripts/agent.py context "known term"`, `python Scripts/agent.py doctor` and `python Scripts/agent.py verify fast --compact`.
   Use full checks when appropriate. Exit 2 means missing product checks. Inspect the diff, including generated output.
5. Confirm the client actually loads rules, skills and hooks. Report the installed version, retained customizations, checks and unresolved items.
   See [CLI reference](OPERATIONS.md) and [migration notes](MIGRATION.md).
