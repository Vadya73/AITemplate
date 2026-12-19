"""Short-lived, explicit stdio LSP client for position-based navigation."""

import json
import subprocess
import threading
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

from .common import project_path


def exchange(process, root, method, params, counter):
    def send(message):
        body = json.dumps({"jsonrpc": "2.0", **message}).encode()
        process.stdin.write(f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
        process.stdin.flush()

    request = {"method": method, "params": params}
    if counter is None:
        send(request)
        return
    send({**request, "id": counter})
    while True:
        size = 0
        while True:
            header = process.stdout.readline(8192)
            if not header:
                raise EOFError("Language server stopped or timed out")
            if header in (b"\r\n", b"\n"):
                break
            if header.lower().startswith(b"content-length:"):
                size = int(header.split(b":")[1])
        if not 0 < size <= 16_777_216:
            raise ValueError("Invalid or oversized LSP message")
        msg = json.loads(process.stdout.read(size))
        if "method" in msg and "id" in msg:
            if msg["method"] == "workspace/configuration":
                send({"id": msg["id"], "result": [None for _ in msg["params"]["items"]]})
            elif msg["method"] == "workspace/workspaceFolders":
                send({"id": msg["id"], "result": [{"uri": root.as_uri(), "name": root.name}]})
            else:
                send({"id": msg["id"], "error": {"code": -32601, "message": "Unsupported"}})
        elif msg.get("id") == counter:
            if "error" in msg:
                raise ValueError(msg["error"]["message"])
            return msg.get("result")


def query(root, args):
    methods = {"symbol": "definition", "references": "references", "implementations": "implementation",
               "callers": "prepareCallHierarchy"}
    if args.command not in methods or args.query.count(":") != 2:
        raise ValueError("LSP navigation requires file:line:column")
    name, line, col = args.query.split(":")
    path = (root / project_path(name)).resolve()
    if not path.is_relative_to(root) or min(int(line), int(col)) < 1:
        raise ValueError("Expected a project file and positive UTF-16 line and column")
    language = {".cs": "csharp", ".ts": "typescript", ".tsx": "typescriptreact", ".js": "javascript",
                ".py": "python", ".rs": "rust", ".cpp": "cpp"}.get(path.suffix, path.suffix[1:])
    document = {"uri": path.as_uri()}
    params = {"textDocument": document, "position": {"line": int(line)-1, "character": int(col)-1}}
    if args.command == "references":
        params["context"] = {"includeDeclaration": False}
    with subprocess.Popen(args.lsp, cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as proc:
        timer = threading.Timer(args.timeout, proc.kill)
        timer.start()
        try:
            exchange(proc, root, "initialize", {"processId": None, "rootUri": root.as_uri(),
                     "capabilities": {"textDocument": {"callHierarchy": {}}}}, 1)
            exchange(proc, root, "initialized", {}, None)
            exchange(proc, root, "textDocument/didOpen", {"textDocument": {
                **document, "languageId": language, "version": 1, "text": path.read_text(encoding="utf-8-sig")}}, None)
            hits = exchange(proc, root, "textDocument/" + methods[args.command], params, 2) or []
            if isinstance(hits, dict):
                hits = [hits]
            if args.command == "callers" and hits:
                if len(hits) != 1:
                    raise ValueError("Ambiguous call hierarchy root")
                hits = [h["from"] for h in exchange(proc, root, "callHierarchy/incomingCalls", {"item": hits[0]}, 3) or []]
            exchange(proc, root, "shutdown", None, 4)
            exchange(proc, root, "exit", None, None)
            proc.wait(timeout=2)
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()
    rows = set()
    for hit in hits:
        url = urlsplit(hit.get("uri") or hit["targetUri"])
        if url.scheme != "file" or url.netloc:
            continue
        target = Path(url2pathname(url.path)).resolve()
        if target.is_relative_to(root):
            pos = (hit.get("selectionRange") or hit.get("range") or hit["targetSelectionRange"])["start"]
            rows.add(f"{target.relative_to(root).as_posix()}:{pos['line']+1}:{pos['character']+1}")
    return {"rows": sorted(rows), "warnings": []}
