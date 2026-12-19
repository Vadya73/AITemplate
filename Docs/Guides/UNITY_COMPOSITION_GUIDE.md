# Unity composition guide

## Split a feature

Describe the feature in one sentence. Identify state owners, inputs, conditions, actions, outputs and lifetime.
Separate decisions from execution so AI, player input and tests can invoke the same action.
Keep Unity adapters thin. Put reusable decisions in ordinary classes when that simplifies testing.

For a door, the controller interprets input. An access policy decides whether the door can open.
The door owns state and publishes changes. Audio and animation react independently.
Keep a direct method call when an action needs an immediate result.

## Apply SOLID deliberately

Give each component one reason to change. Add behaviors through composition when variants are real.
A substitute must preserve its contract. Keep interfaces small and depend on the capability a caller needs.
Choose inheritance for genuine substitutability or a shared algorithm with explicit variation points.
Avoid inheritance solely to share fields. Avoid abstractions without a current use.

## Dependencies and events

Assign stable references in the Inspector or through the project's composition root. Validate required references early.
Cache lookups outside hot paths. Serialize private settings and expose intent through commands and read-only state.
Define event ownership, subscription lifetime, ordering and cleanup. Avoid hidden global state and circular event chains.
For pooled objects test repeated enable, disable and reuse. Reset transient state and cancel pending work at the correct lifetime boundary.

## Checklist

- Each component has a clear responsibility and owner.
- Input and AI can change independently of execution.
- Dependencies are visible. Events do not duplicate or leak subscriptions.
- Conditions, failure paths and state transitions have focused checks.
- Prefab overrides, serialization and actual Editor behavior are preserved.
- Names explain actions. Comments explain unusual constraints.
