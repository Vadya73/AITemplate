# C# conventions

Use the project's actual language version and target runtime.

- PascalCase for types, public methods and properties. camelCase for parameters and locals.
- Prefix private fields, including serialized fields, with an underscore. Use IName for interfaces.
- Prefer one primary type per matching file. Keep methods focused and dependencies explicit.
- Put bodies of if, for, foreach and while on separate lines. Follow surrounding brace style.
- Use XML summaries for non-obvious public contracts. Avoid inherited framework suffixes and unsupported ECS assumptions.

```csharp
if (condition)
{
    return;
}
```

Pair subscriptions with lifetime-matched cleanup. Handle cancellation and disposal. Never swallow errors in empty catches.
Preserve stable numeric IDs in [protocols and saves](../_brain/playbooks/extend-protocol.md).
Verify actual serialization, DI and generation tools before using them.
