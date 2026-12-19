"""Rank pointers to evidence without reading source files or document bodies."""

import json
import re

from .common import contains, load, project_path


def words(text):
    split = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    return {word for word in re.findall(r"[^\W_]+", split.casefold()) if len(word) > 1}


def records(base):
    path = base / "index/context.jsonl"
    if not path.is_file():
        raise ValueError("Missing context index. Run sync after installation.")
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            yield json.loads(line)


def search(base, query):
    terms = words(query)
    if not query.strip():
        raise ValueError("Empty context query")
    aliases = {query.strip().casefold()}
    glossary = (base / "glossary.md").read_text(encoding="utf-8").splitlines()
    for row in glossary:
        if not row.startswith("|"):
            continue
        cells = [c.strip(" \x60") for c in row.strip("|").split("|")]
        if len(cells) != 3 or cells[0] in {"User term", "Русский термин"} or not words(cells[0]):
            continue
        term, symbol, note = cells
        if words(term) <= terms or symbol.casefold() in aliases:
            aliases.add(symbol.casefold())
            yield 100, f"term {term} -> {symbol} | {note}"

    expanded = terms.union(*(words(alias) for alias in aliases))

    def rank(value):
        if value.casefold() in aliases:
            return 80
        return min(70, len(words(value) & expanded) * 5)

    with (base / "index/symbols.tsv").open(encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("#") or not line.strip():
                continue
            symbol, kind, owner, path, number = line.rstrip("\n").split("\t")
            score = rank(symbol)
            if score:
                yield score + 2, f"{kind} {symbol} {path}:{number} {owner}".rstrip()
    for doc in records(base):
        score = max(rank(doc[k]) for k in ("title", "hint", "domain", "path"))
        for path in doc["code"]:
            points = rank(path)
            if points:
                yield points + 1, f"code {path}"
            score = max(score, points)
        section, suffix = max(((rank(title), f":{number} {title}") for number, title in doc["sections"]),
                              default=(0, ""))
        if section or score:
            label = doc["status"] + (",stale" if doc["stale"] else "")
            yield max(section, score), f"doc [{label}] {doc['path']}{suffix if section else ''} | {doc['title']}"
            for path in doc["code"]:
                yield max(section, score) - 1, f"code {path}"


def impact(root, base, query):
    path = project_path(query)
    for doc in records(base):
        if any(contains(ref.rstrip("/"), path) or contains(path, ref.rstrip("/")) for ref in doc["code"]):
            yield 10, f"doc {doc['path']} | {doc['title']}"
    verification = load(root).get("verification", {})
    for group in ("fast", "full"):
        for step in verification.get(group, []):
            if any(contains(p, path) or contains(path, p) for p in step.get("paths", [])):
                yield 20, f"{group} {step['name']}"


def show(root, command, query, limit, budget):
    if not 1 <= limit <= 100 or not 64 <= budget <= 50000:
        raise ValueError("Expected limit 1..100 and character budget 64..50000")
    base = root / "Docs/_brain"
    hits = search(base, query) if command == "context" else impact(root, base, query)
    best = {}
    for score, text in hits:
        best[text] = max(score, best.get(text, 0))
    lines = []
    for text in sorted(best, key=lambda x: (-best[x], x)):
        if len(text) + 1 <= budget:
            lines.append(text)
            budget -= len(text) + 1
        if len(lines) == limit:
            break
    if not lines:
        lines.append("Increase --budget." if best else "No indexed match. Check source with rg.")
    print("\n".join(lines))
    return 0
