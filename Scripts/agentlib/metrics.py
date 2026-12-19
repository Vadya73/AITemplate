"""Extract numeric counters from Codex JSONL without persisting payloads."""

import json


def trace_metrics(path):
    keys = {"input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens"}
    totals = {"turn_count": 0, "command_count": 0, "failed_commands": 0}
    pending = False
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            if not line.strip():
                continue
            event = json.loads(line)
            kind = event["type"]
            if kind in {"error", "turn.failed"}:
                raise ValueError("Failed trace")
            if kind == "turn.started":
                if pending:
                    raise ValueError("Incomplete trace")
                pending = True
            if kind == "turn.completed":
                pending = False
                totals["turn_count"] += 1
                usage = event.get("usage") or {}
                for key in keys.copy():
                    value = usage.get(key)
                    if type(value) is int and value >= 0:
                        totals[key] = totals.get(key, 0) + value
                    else:
                        keys.remove(key)
                        totals.pop(key, None)
            if kind == "item.completed":
                item = event["item"]
                if item["type"] in ("command_execution", "mcp_tool_call", "web_search", "file_change"):
                    totals["observed_tool_items"] = totals.get("observed_tool_items", 0) + 1
                if item["type"] == "command_execution":
                    totals["command_count"] += 1
                    if item.get("exit_code") not in (0, None) or item.get("status") == "failed":
                        totals["failed_commands"] += 1
    if pending or not totals["turn_count"]:
        raise ValueError("Incomplete trace")
    return totals
