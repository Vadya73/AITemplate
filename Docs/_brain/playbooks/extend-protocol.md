# Extend a protocol

Find the owning type, serializer, actual schema, callers, consumers and counterpart repository when applicable.
Check [protocol keys](../registries/ProtocolKeys.md) against source. Numeric keys belong to a specific type.
Never renumber existing fields, reuse retired IDs or assume the next free number from documentation alone.
Confirm compatibility with deployed peers, stored data, missing fields, defaults, nullable values and unknown fields.
Prefer additive changes where supported. Coordinate breaking changes and version gates before dependent work.
Update authoritative definitions, run approved generators and update handlers and paired docs.
Never query databases or apply migrations. Prepare files for the user.
Check round trips, old and new fixtures, malformed inputs and relevant integration paths.
Update protocol_keys, code references and the [reviewed page](document-a-mechanic.md).
