import json, os, glob, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.environ.get("CLAUDE_PROJECTS_DIR", "/data/projects")
_cache = {}  # path -> (mtime, size, record)

def _ts(v):
    try:
        from datetime import datetime
        return datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None

def parse(path):
    title = custom = first = last_prompt = cwd = None
    msgs = 0
    started = None
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            t = d.get("type")
            if started is None and d.get("timestamp"):
                started = d["timestamp"]
            if t == "ai-title": title = d.get("aiTitle") or title
            elif t == "custom-title": custom = d.get("customTitle") or custom
            elif t == "last-prompt": last_prompt = d.get("lastPrompt") or last_prompt
            elif t == "user":
                msgs += 1
                cwd = cwd or d.get("cwd")
                if first is None:
                    c = (d.get("message") or {}).get("content")
                    if isinstance(c, list):
                        c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
                    if isinstance(c, str) and c.strip() and not c.lstrip().startswith("<"):
                        first = c.strip()
    sid = os.path.basename(path)[:-6]
    return {
        "id": sid,
        "title": custom or title or (first or "(untitled)")[:80],
        "context": (last_prompt or first or "")[:300],
        "project": os.path.basename(os.path.dirname(path)),
        "cwd": cwd or "",
        "messages": msgs,
        "modified": os.path.getmtime(path),
        "started": _ts(started) or os.path.getmtime(path),
    }

def sessions():
    out = []
    for p in glob.glob(os.path.join(ROOT, "*", "*.jsonl")):
        try:
            st = os.stat(p)
            key = (st.st_mtime, st.st_size)
            if p not in _cache or _cache[p][0] != key:
                _cache[p] = (key, parse(p))
            out.append(_cache[p][1])
        except OSError:
            pass
    return sorted(out, key=lambda s: -s["modified"])

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html"), "rb") as _f:
    PAGE_BYTES = _f.read()

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/api/sessions"):
            body, ct = json.dumps(sessions()).encode(), "application/json"
        else:
            body, ct = PAGE_BYTES, "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *a): pass

if __name__ == "__main__":
    print("Serving on :8765, reading", ROOT, flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8765), H).serve_forever()
