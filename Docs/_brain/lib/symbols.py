import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

PARSER_HASH = hashlib.sha256(Path(__file__).read_bytes()).digest()
TYPE_RE = re.compile(
    r"^\s*(?:\[[^\]]*\]\s*)*(?:(?:public|private|protected|internal|static|sealed|abstract|"
    r"partial|readonly|unsafe)\s+)*(class|struct|interface|enum|record)\s+(\w+)")
METHOD_RE = re.compile(
    r"^\s*(?:(?:public|private|protected|internal|static|async|override|virtual|sealed|"
    r"extern|unsafe|new|partial)\s+)+[\w<>\[\],.?]+\s+(\w+)\s*(?:<[^>(]*>)?\s*\(")
PROP_RE = re.compile(
    r"^\s*(?:(?:public|protected|internal)\s+)(?:(?:static|override|virtual|new)\s+)*"
    r"[\w<>\[\],.?]+\s+([A-Z]\w+)\s*(?:=>|\{\s*get)")
ENUM_RE = re.compile(r"^\s*([A-Za-z_]\w*)\s*(?:=\s*[^,]+?)?,?\s*$")
CONST_RE = re.compile(
    r"^\s*(?:public|internal|protected)\s+(?:static\s+)?(?:readonly\s+|const\s+)"
    r"[\w<>\[\],.?]+\s+([A-Z]\w+)\s*=")

NOISE = {"Start", "Update", "Awake", "OnEnable", "OnDisable", "OnDestroy", "FixedUpdate",
         "LateUpdate", "OnApplicationPause", "OnApplicationFocus", "OnGUI", "OnValidate",
         "ToString", "Equals", "GetHashCode", "Dispose", "OnPointerClick", "OnPointerEnter",
         "OnPointerExit", "OnBeforeSerialize", "OnAfterDeserialize", "if", "for", "foreach",
         "while", "switch", "catch", "using", "lock", "return", "get", "set", "new"}
SKIP_DIRS = {"bin", "obj", "Generated", ".git", "Library", "Temp", "Logs", "node_modules", ".venv", "__pycache__"}


def _depth_delta(line):
    clean = re.sub(r'"[^"]*"|\'[^\']*\'|//.*$', "", line)
    return clean.count("{") - clean.count("}")


def _scan_file(path, rel, data=None):
    rows, stack, depth, block, pending = [], [], 0, False, None
    text = (data if data is not None else Path(path).read_bytes()).decode("utf-8-sig", "ignore")
    for no, line in enumerate(text.splitlines(), 1):
        if block:
            block = "*/" not in line
            continue
        if line.lstrip().startswith("//"):
            continue
        open_at, line_cmt = line.find("/*"), line.find("//")
        if open_at != -1 and (line_cmt == -1 or line_cmt > open_at) and "*/" not in line[open_at:]:
            block = True
            continue
        while stack and stack[-1][1] >= depth:
            stack.pop()
        owner = stack[-1][0] if stack else ""
        hit = TYPE_RE.match(line)
        if hit:
            rows.append((hit.group(2), hit.group(1), owner, rel, no))
            pending = (hit.group(2), hit.group(1))
        elif stack and stack[-1][2] == "enum":
            member = ENUM_RE.match(line.split("//")[0])
            if member and member.group(1) not in NOISE:
                rows.append((member.group(1), "enumval", owner, rel, no))
        else:
            for regex, kind in ((METHOD_RE, "method"), (PROP_RE, "prop"), (CONST_RE, "const")):
                found = regex.match(line)
                if found and found.group(1) not in NOISE and len(found.group(1)) > 2:
                    rows.append((found.group(1), kind, owner, rel, no))
                    break
        delta = _depth_delta(line)
        depth += delta
        if pending and delta > 0:
            stack.append((pending[0], depth - 1, pending[1]))
            pending = None
    return rows


def cache_path(root):
    key = hashlib.sha256(os.fsencode(Path(root).resolve())).hexdigest()
    return Path.home() / ".cache/aitemplate" / key / "symbols.json"


def read_cache(path):
    try:
        data = json.loads(path.read_bytes())
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return {}


def save_cache(path, data):
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            temp = Path(handle.name)
            handle.write(json.dumps(data, separators=(",", ":")).encode())
        temp.replace(path)
    except OSError:
        pass  # Optional cache, including on read-only machines.


def scan(docs_dir, roots, cache=False, stats=None):
    root = Path(docs_dir).resolve().parent
    path = cache_path(root)
    previous = read_cache(path) if cache and roots else {}
    current, rows = {}, []
    reused = 0
    for entry in roots:
        base = (Path(docs_dir) / entry).resolve()
        if not base.is_relative_to(root):
            raise ValueError("Symbol root outside project")
        for folder, dirs, names in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and
                             not os.path.islink(os.path.join(folder, d)) and
                             Path(folder, d).resolve().is_relative_to(root))
            for name in sorted(names):
                if not name.endswith(".cs") or name.endswith(".generated.cs"):
                    continue
                full = Path(folder, name)
                rel = full.relative_to(root).as_posix()
                if full.is_symlink() or rel in current:
                    continue
                data = full.read_bytes()
                if not cache:
                    rows.extend(_scan_file(full, rel, data))
                    current[rel] = None
                    continue
                digest = hashlib.sha256(PARSER_HASH + data).hexdigest()
                record = previous.get(rel)
                if (isinstance(record, list) and len(record) == 2 and record[0] == digest
                        and isinstance(record[1], list) and all(
                            isinstance(r, list) and len(r) == 5 and r[3] == rel and type(r[4]) is int
                            and all(isinstance(v, str) for v in r[:3]) for r in record[1])):
                    reused += 1
                else:
                    record = [digest, _scan_file(full, rel, data)]
                current[rel] = record
                rows.extend(record[1])
    if cache and roots and current != previous:
        save_cache(path, current)
    if stats is not None:
        stats.update(files=len(current), reused=reused, parsed=len(current) - reused)
    return rows


def render(rows):
    out = ["# C# symbols generated by _brain/build.py. Do not edit.",
           "# Heuristic index. Use rg -i SymbolName Docs/_brain/index/symbols.tsv and verify in source.",
           "# symbol\tkind\towner\tpath\tline"]
    seen = set()
    for row in sorted(rows, key=lambda r: (r[0].lower(), r[3], r[4])):
        key = (row[0], row[3], row[4])
        if key in seen:
            continue
        seen.add(key)
        out.append("\t".join(str(part) for part in row))
    return "\n".join(out) + "\n"
