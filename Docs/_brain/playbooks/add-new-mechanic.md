# Add a mechanic

1. Confirm the observable behavior, boundaries and failure cases. Locate the closest existing implementation.
2. Check [architecture](../../ARCHITECTURE.md), owners, [pitfalls](../registries/Pitfalls.md), related contracts and tests.
3. Trace entry points, state transitions, lifetime, persistence, events, configuration and UI. Identify compatibility risks.
4. Implement the smallest complete change in the owning module. Reuse project conventions and avoid unrelated refactors.
5. Check the normal flow, retries, cancellation, invalid inputs, reload and existing behavior where relevant.
6. [Document](document-a-mechanic.md) lasting contracts and update glossary entries. Run the relevant project checks.
