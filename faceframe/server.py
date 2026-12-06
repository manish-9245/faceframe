"""faceframe server. Run: .venv/bin/uvicorn faceframe.server:app --port 8000
Jobs (onboarding), live telemetry (SSE), logs, system stats, and the gallery APIs (media, zips, selfie match, export)."""
import asyncio, io, json, os, re, shutil, subprocess, sys, threading, time, uuid, zipfile
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import quote, urlparse
import numpy as np, psutil
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from . import sources
from .config import HOME   # jobs, logs, settings live here

WEB = Path(__file__).parent / "web"
JOBS, DATA = HOME / "jobs", HOME / "data"
JOBS.mkdir(parents=True, exist_ok=True); DATA.mkdir(exist_ok=True)
SETTINGS = DATA / "settings.json"
MATCH_SIM = 0.40
app = FastAPI(title="faceframe")

# ---------- cross-site protection ----------
ALLOWED_HOSTS = None   # set to a set of host names when listening on this machine only (see __main__); None = no restriction (Docker)

@app.middleware("http")
async def guard(request: Request, call_next):
    """The server only listens on this machine, but a web page you visit can still reach it: cross-site form posts, and DNS rebinding.
    Reject requests for another host name, and state-changing requests that come from another origin."""
    host = request.headers.get("host", "")
    if ALLOWED_HOSTS is not None and host.rsplit(":", 1)[0].strip("[]") not in ALLOWED_HOSTS:
        return JSONResponse({"detail": "unexpected host"}, status_code=403)
    origin = request.headers.get("origin")
    if request.method not in ("GET", "HEAD", "OPTIONS") and origin and urlparse(origin).netloc != host:
        return JSONResponse({"detail": "cross-origin request blocked"}, status_code=403)
    return await call_next(request)

# ---------- request telemetry ----------
REQ = defaultdict(lambda: deque(maxlen=500)); REQ_COUNT = defaultdict(int); STARTED = time.time()
(HOME / "logs").mkdir(exist_ok=True); _reqlog = open(HOME / "logs" / "server.jsonl", "a", buffering=1)

@app.middleware("http")
async def timing(request: Request, call_next):
    t0 = time.time(); resp = await call_next(request); ms = (time.time() - t0) * 1000
    route = request.scope.get("route"); key = f"{request.method} {route.path if route else 'static'}"
    REQ[key].append(ms); REQ_COUNT[key] += 1
    if not request.url.path.startswith(("/media", "/static")):
        _reqlog.write(json.dumps({"t": round(t0, 3), "m": request.method, "p": request.url.path, "s": resp.status_code, "ms": round(ms, 1)}) + "\n")
    return resp

@app.get("/api/metrics")
def metrics():
    def pct(v, q): s = sorted(v); return round(s[min(int(len(s) * q), len(s) - 1)], 1) if s else 0
    return {"uptime": round(time.time() - STARTED), "routes": [
        {"route": k, "count": REQ_COUNT[k], "p50": pct(v, .5), "p95": pct(v, .95)} for k, v in sorted(REQ.items(), key=lambda kv: -REQ_COUNT[kv[0]])]}

@app.get("/api/system")
def system():
    vm = psutil.virtual_memory()
    return {"t": time.time(), "cpu": psutil.cpu_percent(interval=None), "cores": psutil.cpu_count(), "mem": vm.percent,
            "mem_used_gb": round(vm.used / 1e9, 1), "mem_total_gb": round(vm.total / 1e9, 1),
            "disk_free_gb": round(psutil.disk_usage(str(HOME)).free / 1e9, 1), "load": os.getloadavg()[0]}

# ---------- settings ----------
def read_settings(): return json.loads(SETTINGS.read_text()) if SETTINGS.exists() else {}

@app.get("/api/settings")
def get_settings(): return {"has_google_api_key": bool(read_settings().get("google_api_key") or os.environ.get("GOOGLE_API_KEY"))}

@app.put("/api/settings")
async def put_settings(req: Request):
    body = await req.json(); s = read_settings()
    if "google_api_key" in body: s["google_api_key"] = str(body["google_api_key"] or "").strip() or None
    SETTINGS.write_text(json.dumps(s)); SETTINGS.chmod(0o600); return get_settings()

# ---------- jobs ----------
def job_dir(jid: str) -> Path:
    if not re.fullmatch(r"[\w-]{1,64}", jid) or not (JOBS / jid / "job.json").exists(): raise HTTPException(404, "job not found")
    return JOBS / jid

def read_job(d: Path):
    j = json.loads((d / "job.json").read_text())
    if j.get("status") == "running" and not psutil.pid_exists(j.get("pid", -1)):  # runner died without finishing
        j["status"] = "failed"; j["error"] = j.get("error") or "pipeline process exited unexpectedly"
        (d / "job.json").write_text(json.dumps(j))
    return j

@app.post("/api/jobs")
async def create_job(req: Request):
    body = await req.json(); src = (body.get("source") or "").strip()
    try: kind, ref = sources.classify(src)
    except ValueError as e: raise HTTPException(400, str(e))
    try: limit = int(body["limit"]) if body.get("limit") else None
    except (TypeError, ValueError): raise HTTPException(400, "'Process only the first N files' must be a whole number")
    if limit is not None and limit < 1: raise HTTPException(400, "'Process only the first N files' must be at least 1")
    jid = time.strftime("%m%d-%H%M%S-") + uuid.uuid4().hex[:4]; d = JOBS / jid; d.mkdir()
    name = (body.get("name") or "").strip() or (Path(ref).name if kind == "local" else "Drive gallery")
    job = {"id": jid, "name": name, "source": src, "kind": kind, "status": "queued", "created": time.time(),
           **({"limit": limit} if limit else {}), **({"skip_videos": True} if body.get("skip_videos") else {})}
    (d / "job.json").write_text(json.dumps(job))
    out = open(d / "runner.log", "w")
    cmd = [sys.executable, "--run-pipeline", str(d)] if getattr(sys, "frozen", False) else [sys.executable, "-m", "faceframe.pipeline", str(d)]
    p = subprocess.Popen(cmd, cwd=HOME, env={**os.environ, "PYTHONPATH": str(Path(__file__).parent.parent)}, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
    job = json.loads((d / "job.json").read_text()); job["pid"] = p.pid; (d / "job.json").write_text(json.dumps(job))   # re-read: the job may already have updated its own status
    return job

@app.get("/api/jobs")
def list_jobs():
    return sorted((read_job(d) for d in JOBS.iterdir() if (d / "job.json").exists()), key=lambda j: -j.get("created", j.get("started", 0)))

def events_of(d: Path, after=0):
    f = d / "events.jsonl"
    if not f.exists(): return []
    out = []
    for line in f.open():
        try: e = json.loads(line)
        except json.JSONDecodeError: continue
        if e["seq"] > after: out.append(e)
    return out

@app.get("/api/jobs/{jid}")
def get_job(jid: str):
    d = job_dir(jid); j = read_job(d); ev = events_of(d)
    stages, order = {}, []
    for e in ev:
        s = e["stage"]
        if e["type"] == "stage_start": stages[s] = {"name": s, "status": "running", "t0": e["t"]}; order.append(s)
        elif e["type"] == "stage_end" and s in stages: stages[s].update(status="done", secs=e["secs"], **{k: v for k, v in e.items() if k not in ("t", "seq", "level", "stage", "type", "msg", "secs")})
    if j["status"] == "failed":
        for s in stages.values():
            if s["status"] == "running": s["status"] = "failed"
    prog = next((e for e in reversed(ev) if e["type"] == "progress"), None)
    return {**j, "stages": [stages[s] for s in order], "progress": prog, "last_seq": ev[-1]["seq"] if ev else 0,
            "counts": {lv: sum(e["level"] == lv for e in ev) for lv in ("info", "warn", "error")}}

@app.get("/api/jobs/{jid}/logs")
def logs(jid: str, after: int = 0, level: str = "", q: str = "", limit: int = 500):
    ev = events_of(job_dir(jid), after)
    if level: ev = [e for e in ev if e["level"] == level]
    if q: ev = [e for e in ev if q.lower() in json.dumps(e).lower()]
    return ev[-limit:]

@app.get("/api/jobs/{jid}/stream")
async def stream(jid: str, after: int = 0):
    d = job_dir(jid)
    async def gen():
        last = after
        while True:
            for e in events_of(d, last): last = e["seq"]; yield f"data: {json.dumps(e)}\n\n"
            if read_job(d)["status"] in ("done", "failed", "cancelled") and not events_of(d, last):
                yield "event: end\ndata: {}\n\n"; return
            await asyncio.sleep(0.5)
    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})

@app.post("/api/jobs/{jid}/cancel")
def cancel(jid: str):
    d = job_dir(jid); j = read_job(d)
    if j["status"] == "running":
        try:   # the job and its worker pool: kill the whole process tree (works on macOS, Linux and Windows)
            root = psutil.Process(j["pid"])
            for c in root.children(recursive=True) + [root]: c.terminate()
        except psutil.NoSuchProcess: pass
        j.update(status="cancelled", finished=time.time()); (d / "job.json").write_text(json.dumps(j))
    return j

@app.patch("/api/jobs/{jid}")
async def rename_job(jid: str, req: Request):
    d = job_dir(jid); name = str((await req.json()).get("name", "")).strip()[:80]
    if not name: raise HTTPException(400, "Name can't be empty")
    j = json.loads((d / "job.json").read_text()); j["name"] = name; (d / "job.json").write_text(json.dumps(j))
    f = d / "site" / "index.json"
    if f.exists(): idx = json.loads(f.read_text()); idx["title"] = name; f.write_text(json.dumps(idx))
    return {"name": name}

@app.delete("/api/jobs/{jid}")
def delete_job(jid: str):
    import shutil; cancel(jid); shutil.rmtree(job_dir(jid)); return {"ok": True}

# ---------- gallery ----------
def gallery(jid: str):
    d = job_dir(jid)
    if read_job(d)["status"] != "done": raise HTTPException(409, "job not finished")
    return d

def index_of(d: Path): return json.loads((d / "site" / "index.json").read_text())

@app.get("/api/g/{jid}")
def g_index(jid: str):
    d = gallery(jid); return {**index_of(d), "kind": read_job(d).get("kind")}

@app.get("/media/{jid}/{path:path}")
def g_file(jid: str, path: str):
    base = (gallery(jid) / "site").resolve(); f = (base / path).resolve()
    if base not in f.parents or not f.is_file(): raise HTTPException(404)
    return FileResponse(f, headers={"Cache-Control": "public, max-age=31536000, immutable"})

def original(d: Path, mid: int) -> Path:
    idx = index_of(d)["media"]
    if not 0 <= mid < len(idx): raise HTTPException(404)
    root = Path(json.loads((d / "data" / "meta.json").read_text())["root"]).resolve()
    f = (root / idx[mid]["rel"]).resolve()
    if root not in f.parents or not f.is_file(): raise HTTPException(404, "original file missing (drive unmounted?)")
    return f

@app.get("/o/{jid}/{mid}")
def g_original(jid: str, mid: int): return FileResponse(original(gallery(jid), mid))

@app.get("/dl/{jid}/{mid}")
def g_download(jid: str, mid: int):
    f = original(gallery(jid), mid); return FileResponse(f, filename=f.name, content_disposition_type="attachment")

def _attachment(name: str, ext: str = "zip") -> str:
    """Content-Disposition that survives non-ASCII names (people can be renamed to anything)."""
    plain = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-") or "gallery"
    return f"attachment; filename=\"{plain}.{ext}\"; filename*=UTF-8''{quote(name)}.{ext}"

class _Sink:
    def __init__(self): self.buf, self.pos = bytearray(), 0
    def write(self, b): self.buf += b; self.pos += len(b); return len(b)
    def tell(self): return self.pos
    def flush(self): pass
    def take(self): b = bytes(self.buf); self.buf.clear(); return b

@app.get("/zip/{jid}")
def g_zip(jid: str, person: int | None = None, ids: str = "", kind: str = "original"):
    """Streamed zip (no temp file, constant memory). kind=original|view."""
    d = gallery(jid); idx = index_of(d)
    n = len(idx["media"])
    if ids: sel = [i for i in (int(x) for x in ids.split(",") if x.isdigit()) if i < n]
    elif person is not None: sel = [m["id"] for m in idx["media"] if person in m["people"]]
    else: sel = [m["id"] for m in idx["media"]]
    if not sel: raise HTTPException(404, "nothing to zip")
    def gen():
        sink = _Sink(); seen = set()
        with zipfile.ZipFile(sink, "w", zipfile.ZIP_STORED) as z:   # photos/videos are already compressed
            for mid in sel:
                m = idx["media"][mid]
                try: src = d / "site" / m["view"] if (kind == "view" and m["view"]) else original(d, mid)
                except HTTPException: continue   # original is gone (e.g. a drive was unplugged): skip it, keep the rest of the zip
                name = Path(m["name"]).name
                if name in seen: name = f"{mid}_{name}"
                seen.add(name)
                with open(src, "rb") as f, z.open(name, "w", force_zip64=True) as w:
                    while chunk := f.read(1 << 20): w.write(chunk); yield sink.take()
        yield sink.take()
    label = f"person-{person}" if person is not None else "gallery"
    return StreamingResponse(gen(), media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{label}.zip"'})

# ---- review actions: every edit snapshots index.json (one-level undo) and writes a telemetry event ----
def log_event(d: Path, type: str, msg: str, **kw):
    f = d / "events.jsonl"; last = 0
    try: last = json.loads(f.read_text().rstrip("\n").rsplit("\n", 1)[-1])["seq"]
    except Exception: pass
    with open(f, "a") as w: w.write(json.dumps({"t": round(time.time(), 3), "seq": last + 1, "level": "info", "stage": "review", "type": type, "msg": msg, **kw}) + "\n")

def edit_index(d: Path, fn):
    f = d / "site" / "index.json"; shutil.copy(f, d / "site" / "index.prev.json")
    idx = json.loads(f.read_text()); fn(idx)
    counts = defaultdict(int)
    for m in idx["media"]:
        for p in m["people"]: counts[p] += 1
    for p in idx["people"]: p["count"] = counts[p["id"]]
    idx["people"] = sorted((p for p in idx["people"] if p["count"] or p["id"] == -1), key=lambda p: (p["id"] == -1, -p["count"]))
    f.write_text(json.dumps(idx)); return idx

def person(idx, pid): return next((p for p in idx["people"] if p["id"] == pid), None)

@app.post("/api/g/{jid}/merge")
async def merge(jid: str, req: Request):
    d = gallery(jid); b = await req.json(); into, frm = int(b["into"]), int(b["from"])
    if into == frm or -1 in (into, frm): raise HTTPException(400, "pick two different people")
    def fn(idx):
        a, c = person(idx, into), person(idx, frm)
        if not a or not c: raise HTTPException(404, "person not found")
        for m in idx["media"]:
            if frm in m["people"]: m["people"] = sorted({into if p == frm else p for p in m["people"]})
        a["faces"] = a.get("faces", 0) + c.get("faces", 0); a["samples"] = (a.get("samples", []) + c.get("samples", []))[:10]
        idx["people"] = [p for p in idx["people"] if p["id"] != frm]
        idx["suggestions"] = [s for s in idx.get("suggestions", []) if frm not in (s["a"], s["b"])]
        idx["merged_names"] = {**idx.get("merged_names", {}), str(frm): c["name"]}
        log_event(d, "edit_merge", f"merged {c['name']} into {a['name']}", into=into, frm=frm)
    edit_index(d, fn); return {"ok": True}

@app.post("/api/g/{jid}/dismiss")
async def dismiss(jid: str, req: Request):
    d = gallery(jid); b = await req.json(); a, c = int(b["a"]), int(b["b"])
    def fn(idx):
        idx.setdefault("dismissed", []).append([a, c]); idx["suggestions"] = [s for s in idx.get("suggestions", []) if {s["a"], s["b"]} != {a, c}]
        log_event(d, "edit_dismiss", f"marked {a} and {c} as different people")
    edit_index(d, fn); return {"ok": True}

@app.post("/api/g/{jid}/hide")
async def hide(jid: str, req: Request):
    """Remove a group that isn't a real person (e.g. a face detected on an object). Its photos fall back to Unsorted."""
    d = gallery(jid); pid = int((await req.json())["id"])
    if pid == -1: raise HTTPException(400, "cannot hide Unsorted")
    def fn(idx):
        p = person(idx, pid)
        if not p: raise HTTPException(404, "person not found")
        orphans = []
        for m in idx["media"]:
            if pid in m["people"]:
                m["people"] = [x for x in m["people"] if x != pid] or [-1]
                if m["people"] == [-1]: orphans.append(m)
        if orphans and not person(idx, -1): idx["people"].append({"id": -1, "name": "Unsorted", "avatar": orphans[0]["thumb"], "samples": [], "count": 0, "faces": 0})
        idx["suggestions"] = [s for s in idx.get("suggestions", []) if pid not in (s["a"], s["b"])]
        log_event(d, "edit_hide", f"hid group {p['name']}", id=pid)
    edit_index(d, fn); return {"ok": True}

@app.post("/api/g/{jid}/undo")
def undo(jid: str):
    d = gallery(jid); prev = d / "site" / "index.prev.json"
    if not prev.exists(): raise HTTPException(409, "nothing to undo")
    shutil.copy(prev, d / "site" / "index.json"); prev.unlink(); log_event(d, "edit_undo", "undid last edit"); return {"ok": True}

@app.patch("/api/g/{jid}/people/{pid}")
async def rename_person(jid: str, pid: int, req: Request):
    d = gallery(jid); name = (await req.json()).get("name", "").strip()[:60]
    idx = index_of(d)
    for p in idx["people"]:
        if p["id"] == pid and name: p["name"] = name
    (d / "site" / "index.json").write_text(json.dumps(idx)); return {"ok": True}

# ---- selfie match (InsightFace in-process, loaded lazily) ----
_fa, _fa_lock = None, threading.Lock()
def face_app():
    global _fa
    with _fa_lock:
        if _fa is None:
            from insightface.app import FaceAnalysis
            from .engine import MODEL_ROOT, ensure_model, providers
            ensure_model()
            _fa = FaceAnalysis(name="buffalo_l", root=str(MODEL_ROOT), providers=providers(), allowed_modules=["detection", "recognition"])
            _fa.prepare(ctx_id=0, det_size=(640, 640))
    return _fa

@app.post("/api/g/{jid}/match")
async def match(jid: str, file: UploadFile = File(...)):
    d = gallery(jid); t0 = time.time()
    from PIL import Image, ImageOps
    import pillow_heif; pillow_heif.register_heif_opener()
    try: im = ImageOps.exif_transpose(Image.open(io.BytesIO(await file.read()))).convert("RGB")
    except Exception: raise HTTPException(400, "could not read that image")
    im.thumbnail((1280, 1280))
    faces = await asyncio.to_thread(lambda: face_app().get(np.array(im)[:, :, ::-1]))
    if not faces: return {"found": False, "msg": "No face detected. Try a clearer, front-facing photo."}
    f = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
    E = np.load(d / "data" / "faces.npy").astype(np.float32); fm = np.array(json.loads((d / "data" / "meta.json").read_text())["face_media"])
    if not len(E): return {"found": True, "person": None, "media": [], "top_sim": 0, "ms": round((time.time() - t0) * 1000)}
    sims = E @ f.normed_embedding
    best = {}
    for s, m in zip(sims, fm):
        if s >= MATCH_SIM and s > best.get(int(m), 0): best[int(m)] = float(s)
    idx = index_of(d); ppl = defaultdict(float)
    for m, s in best.items():
        for p in idx["media"][m]["people"]: ppl[p] += s
    person = max(ppl, key=ppl.get) if ppl else None
    return {"found": True, "person": person, "media": [m for m, _ in sorted(best.items(), key=lambda kv: -kv[1])],
            "top_sim": round(float(sims.max()), 3), "ms": round((time.time() - t0) * 1000)}

# ---- native folder picker (app runs locally, so the server can show Finder's dialog) ----
@app.post("/api/pick")
def pick():
    if sys.platform == "win32":
        ps = "Add-Type -AssemblyName System.Windows.Forms; $d = New-Object System.Windows.Forms.FolderBrowserDialog; if ($d.ShowDialog() -eq 'OK') { $d.SelectedPath }"
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=300)
        return {"path": r.stdout.strip() or None}
    r = subprocess.run(["osascript", "-e", 'POSIX path of (choose folder with prompt "Choose a folder of photos and videos")'], capture_output=True, text=True, timeout=300)
    if r.returncode: return {"path": None}   # cancelled
    return {"path": r.stdout.strip().rstrip("/") or "/"}

# ---- static export ----
_SAFE = re.compile(r"[^\w.-]+")

def drive_linked(d: Path, idx: dict) -> dict:
    """Point every media item at Google Drive instead of local copies. Only works for Drive sources (public folders)."""
    job = read_job(d)
    if job.get("kind") != "drive": raise HTTPException(400, "Drive links are only available for galleries built from a Google Drive folder")
    f = d / "drive_ids.json"
    if not f.exists():   # galleries built before ids were recorded: list the folder again and match by path
        try: f.write_text(json.dumps(sources.drive_ids(sources.classify(job["source"])[1])))
        except Exception as e: raise HTTPException(502, f"Could not read the Drive folder to link files: {e}")
    ids = json.loads(f.read_text()); media, missing = [], 0
    for m in idx["media"]:
        i = ids.get(m["rel"])
        if not i: missing += 1; continue   # unlinkable item: leave it out rather than ship a broken tile
        t = "https://drive.google.com/thumbnail?id=" + i
        media.append(dict(m, drive=i, thumb=t + "&sz=w480", view=(t + "&sz=w1600") if m["type"] == "image" else None))
    if not media: raise HTTPException(409, "No files could be matched to Drive ids")
    counts = defaultdict(int)
    for m in media:
        for pid in m["people"]: counts[pid] += 1
    people = [dict(p, count=counts[p["id"]]) for p in idx["people"] if counts[p["id"]] or p["id"] == -1]
    return dict(idx, media=media, people=people, linked=True, unlinked=missing)
@app.get("/api/g/{jid}/export")
def export(jid: str, person: str = "", split: bool = False, links: bool = False):
    """Static bundle (no server needed; selfie search unavailable). ?person=ID gives a site with only that person's media;
    ?split=1 gives one standalone site per person, each in its own folder of one zip.
    ?links=1 (Drive sources only): no photo copies; the site renders thumbnails and plays/downloads straight from Google Drive."""
    d = gallery(jid); site = d / "site"; idx = json.loads((site / "index.json").read_text())
    if links: idx = drive_linked(d, idx)
    byid = {p["id"]: p for p in idx["people"]}
    if person and (not person.lstrip("-").isdigit() or int(person) not in byid): raise HTTPException(404, "No such person")
    targets = [int(person)] if person else ([p["id"] for p in idx["people"] if p["id"] != -1] if split else [None])
    html = (WEB / "index.html").read_text().replace('"/app.', '"app.').replace('"/mascot.js', '"mascot.js').replace('"/config.js', '"config.js')
    def sub(pid):
        if pid is None: return idx, None
        who = byid[pid]; ms = [dict(m, people=[pid]) for m in idx["media"] if pid in m["people"]]
        return dict(idx, title=f'{idx["title"]}: {who["name"]}', people=[who], media=ms, suggestions=[]), ms
    def gen():
        sink = _Sink()
        with zipfile.ZipFile(sink, "w", zipfile.ZIP_DEFLATED) as z:
            for pid in targets:
                pre = _SAFE.sub("_", byid[pid]["name"]) + f"-{pid}/" if split and pid is not None else ""
                data, ms = sub(pid)
                z.writestr(pre + "index.html", html)
                z.writestr(pre + "config.js", f"window.FG_STATIC=true;\nwindow.FG_DATA={json.dumps(data)};\n")   # data in a script: browsers block fetch() on file://, so the site opens by double-click
                for f in [WEB / "app.css", WEB / "app.js", WEB / "mascot.js"]: z.write(f, pre + f.name); yield sink.take()
                if links: files = sorted({x for p in idx["people"] if pid in (None, p["id"]) for x in (p["avatar"], *p.get("samples", []))})
                elif ms is None: files = [f.relative_to(site).as_posix() for f in site.rglob("*") if f.is_file() and f.name != "index.json"]
                else: files = sorted({x for m in ms for x in (m["thumb"], m.get("view")) if x} | {byid[pid]["avatar"], *byid[pid].get("samples", [])})
                z.writestr(pre + "index.json", json.dumps(data))
                for rel in files:
                    if (site / rel).is_file(): z.write(site / rel, pre + rel); yield sink.take()
        yield sink.take()
    name = "gallery-sites-by-person" if split else f"gallery-{byid[int(person)]['name'].replace(' ', '-')}" if person else "gallery-site"
    return StreamingResponse(gen(), media_type="application/zip", headers={"Content-Disposition": _attachment(name)})

@app.on_event("startup")
def warm():  # load the selfie-match model in the background so the first match isn't a 5s stall
    from .engine import have_model
    if have_model(): threading.Thread(target=face_app, daemon=True).start()   # never start the 300 MB first-run download silently: the job shows its progress

# ---------- web ----------
app.mount("/static", StaticFiles(directory=WEB), name="static")
for _f in ("app.css", "app.js", "mascot.js", "config.js"):   # no-cache so edits show on refresh during development
    app.add_api_route(f"/{_f}", (lambda f=_f: FileResponse(WEB / f, headers={"Cache-Control": "no-cache"})), methods=["GET"], include_in_schema=False)

@app.get("/")
@app.get("/g/{jid}")
@app.get("/j/{jid}")
def spa(jid: str = ""): return FileResponse(WEB / "index.html")
