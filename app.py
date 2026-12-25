import json, os, glob, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.environ.get("CLAUDE_PROJECTS_DIR", "/data/projects")
_cache = {}  # path -> (mtime, size, record)

def parse(path):
    title = custom = first = last_prompt = cwd = None
    msgs = 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            t = d.get("type")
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

PAGE = """<!doctype html><meta charset=utf-8><title>Claude Sessions</title>
<meta name=viewport content="width=device-width,initial-scale=1">
<style>
:root{color-scheme:light dark;--b:#8884}
body{font:14px system-ui;margin:0;padding:24px;max-width:1200px;margin:auto}
h1{font-size:20px;margin:0 0 12px}
input{width:100%;box-sizing:border-box;padding:10px;font-size:15px;border:1px solid var(--b);border-radius:6px;background:transparent;color:inherit}
table{width:100%;border-collapse:collapse;margin-top:12px}
th,td{text-align:left;padding:8px;border-bottom:1px solid var(--b);vertical-align:top}
th{cursor:pointer;user-select:none;font-size:12px;text-transform:uppercase;opacity:.7}
.t{font-weight:600}.c{opacity:.65;font-size:12px;margin-top:2px}
code{font:12px ui-monospace,monospace}
button{cursor:pointer;border:1px solid var(--b);background:transparent;color:inherit;border-radius:4px;padding:3px 8px;margin-left:6px}
.m{opacity:.7;font-size:12px}
</style>
<h1>Claude sessions <span class=m id=n></span></h1>
<input id=q placeholder="Search title, context, project or session ID…" autofocus>
<table><thead><tr><th>Title / context<th>Session ID<th>Project<th>Msgs<th>Last active</thead><tbody id=b></tbody></table>
<script>
let all=[];const $=id=>document.getElementById(id);
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function ago(t){const s=Date.now()/1000-t;if(s<3600)return Math.floor(s/60)+'m ago';if(s<86400)return Math.floor(s/3600)+'h ago';return new Date(t*1000).toLocaleDateString()+' '+Math.floor(s/86400)+'d ago'}
function render(){const q=$('q').value.toLowerCase();
const r=all.filter(s=>(s.title+s.context+s.cwd+s.project+s.id).toLowerCase().includes(q));
$('n').textContent='('+r.length+' of '+all.length+')';
$('b').innerHTML=r.map(s=>`<tr><td><div class=t>${esc(s.title)}</div><div class=c>${esc(s.context)}</div>
<td><code>${s.id}</code><button data-c="${s.id}">copy ID</button><button data-c="claude --resume ${s.id}">copy resume cmd</button>
<td><code>${esc(s.cwd||s.project)}</code><td>${s.messages}<td title="${new Date(s.modified*1000).toLocaleString()}">${ago(s.modified)}`).join('')}
document.addEventListener('click',e=>{const c=e.target.dataset.c;if(c){navigator.clipboard.writeText(c);const o=e.target.textContent;e.target.textContent='copied ✓';setTimeout(()=>e.target.textContent=o,900)}});
$('q').oninput=render;
async function load(){all=await (await fetch('/api/sessions')).json();render()}
load();setInterval(load,10000);
</script>"""

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/api/sessions"):
            body, ct = json.dumps(sessions()).encode(), "application/json"
        else:
            body, ct = PAGE.encode(), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *a): pass

if __name__ == "__main__":
    print("Serving on :8765, reading", ROOT, flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8765), H).serve_forever()
