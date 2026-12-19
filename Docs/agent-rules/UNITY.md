# Unity projects

Check ProjectSettings/ProjectVersion.txt and Packages/manifest.json plus packages-lock.json.
Do not infer packages or change the render pipeline based on another project.

## Editor access

Use the existing main Editor. Verify projectPath and supported commands before using a CLI or MCP bridge.
Never copy the project or Library for verification without explicit user direction.
Inspect hierarchies, components, serialized values and real UI geometry in the live Editor.
Use Undo and save relevant scenes and prefabs. Treat raw Unity YAML as a last resort.
Preserve asset GUIDs and .meta files. Do not clear caches on speculation.
If the Editor stops responding and normal connection checks fail, explain the blocker and ask the user to reopen or restart it.
Continue independently authorized work. Do not claim Editor verification from file inspection.

## Components

Use [composition](../Guides/UNITY_COMPOSITION_GUIDE.md). Separate input and controllers from domain logic.
Prefer private serialized references, read-only properties and small public APIs.
Cache dependencies outside Update and FixedUpdate. Prefer TryGetComponent for dynamic lookup.
Subscribe in OnEnable and unsubscribe in OnDisable or match the actual lifetime.
Supply conditions through predicates or existing project mechanisms. Use Component and Controller suffixes and On-prefixed events where conventional.
Group Inspector fields with Header. Use Odin attributes only if installed and conventional.
Order events, constants, serialized settings and dependencies, private fields, properties, callbacks, public and private methods.
Order callbacks as Awake, OnEnable, Start, Update, FixedUpdate, OnDisable, OnDestroy.

## Checks and multiplayer

Verify compilation, Console and relevant EditMode or PlayMode scenarios. Check UI in Game view or a real prefab.
Use virtual players under Library/VP only for intended multiplayer checks when installed.
They may share Assets. Stop Play Mode before script edits and avoid concurrent writes to shared assets.
Never commit Library/VP. See the project profile for test account rules.
