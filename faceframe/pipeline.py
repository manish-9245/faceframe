"""Job pipeline. Run as: python -m fg.pipeline <job_dir>            (full run; spawned by the server, killable as a process group)
                       python -m fg.pipeline <job_dir> --recluster  (re-run only clustering from saved embeddings; resets manual edits)
Stages: resolve -> fetch (drive only) -> scan -> extract -> cluster -> finalize."""
import json, os, re, shutil, subprocess, sys, tempfile, time, traceback
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from . import sources
from .config import HOME
from .cluster import cluster_faces
from .telemetry import Telemetry

IMG, VID = {".jpg", ".jpeg", ".png", ".heic", ".webp"}, {".mov", ".mp4", ".m4v", ".webm"}
LONG_SIDE, DET_SIZE = 1600, (960, 960)
VIDEO_FPS, VIDEO_MAX_FRAMES = "0.5", 40
SETTINGS = HOME / "data" / "settings.json"

# ---------------- worker side ----------------
_app = None
def init_worker(job_dir):
    global _app
    try:
        from insightface.app import FaceAnalysis
        from .engine import MODEL_ROOT, providers
        _app = FaceAnalysis(name="buffalo_l", root=str(MODEL_ROOT), providers=providers(),
                            allowed_modules=["detection", "recognition"])
        _app.prepare(ctx_id=0, det_size=DET_SIZE)
    except Exception:
        (Path(job_dir) / "worker_crash.log").write_text(traceback.format_exc())
        os._exit(1)  # a failing initializer makes Pool respawn forever; die loudly instead

def load(src):
    from PIL import Image, ImageOps
    import pillow_heif; pillow_heif.register_heif_opener()
    im = Image.open(src); im.draft("RGB", (LONG_SIDE * 2, LONG_SIDE * 2))
    im = ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((LONG_SIDE, LONG_SIDE)); return im

def square_crop(im, cx, cy, side):
    """Square window around (cx,cy), shifted (never padded) to stay inside the image, so crops have no black bars."""
    W, H = im.size; s = int(min(side, W, H)); x = int(min(max(cx - s / 2, 0), W - s)); y = int(min(max(cy - s / 2, 0), H - s))
    return im.crop((x, y, x + s, y + s))

def find(im, frame, mid, data, out):
    import cv2
    W, H = im.size
    for k, f in enumerate(_app.get(np.array(im)[:, :, ::-1])):
        x1, y1, x2, y2 = [float(v) for v in f.bbox]; w, h = x2 - x1, y2 - y1
        crop = square_crop(im, (x1 + x2) / 2, (y1 + y2) / 2, max(w, h) * 1.7).resize((128, 128))
        name = f"{mid}_{frame}_{k}"; crop.save(data / "crops" / f"{name}.jpg", quality=84)
        kp = f.kps; eye_mid = (kp[0] + kp[1]) / 2; iod = max(float(np.linalg.norm(kp[1] - kp[0])), 1.0)
        yaw = abs(float(kp[2][0] - eye_mid[0])) / iod      # ~0 frontal, >0.45 strongly turned
        mouth_y = float((kp[3][1] + kp[4][1]) / 2); eye_y = float(eye_mid[1])
        pitch = float((kp[2][1] - eye_y) / max(mouth_y - eye_y, 1.0))   # nose position between eyes and mouth; shifts when head tilts up/down
        norm = float(np.linalg.norm(f.embedding))                       # ArcFace feature norm: low for blurry/occluded/odd-angle faces
        sharp = float(cv2.Laplacian(cv2.cvtColor(np.array(crop), cv2.COLOR_RGB2GRAY), cv2.CV_64F).var())
        edge = x1 <= 2 or y1 <= 2 or x2 >= W - 2 or y2 >= H - 2   # face box touches the frame border: likely cut off
        out.append({"crop": name, "frame": f"{mid}:{frame}", "e": f.normed_embedding.astype(np.float32), "det": float(f.det_score),
                    "px": int(min(w, h)), "yaw": round(yaw, 3), "pitch": round(pitch, 3), "norm": round(norm, 2), "sharp": round(sharp, 1), "edge": bool(edge)})

def video_fps(p) -> str:
    """Sample rate that spreads VIDEO_MAX_FRAMES over the whole clip: a long video is covered end to end, not just its first 80 seconds."""
    try:
        err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p)], capture_output=True, text=True, timeout=60).stderr
        h, m, s = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", err).groups()
        return f"{min(float(VIDEO_FPS), VIDEO_MAX_FRAMES / max(int(h) * 3600 + int(m) * 60 + float(s), 1)):.5f}"
    except Exception: return VIDEO_FPS

def process(job):
    mid, path, site, data = job; p, t0, site, data = Path(path), time.time(), Path(site), Path(data)
    try:
        faces, hw, frames_n = [], None, 1
        if p.suffix.lower() in IMG:
            im = load(p); find(im, "i", mid, data, faces); kind = "image"
            im.save(site / "view" / f"{mid}.jpg", quality=80)
            t = im.copy(); t.thumbnail((480, 480)); t.save(site / "thumbs" / f"{mid}.jpg", quality=82); w, h = im.size
        else:
            kind = "video"
            with tempfile.TemporaryDirectory() as td:
                cmd = ["ffmpeg", "-v", "error", "-hwaccel", "videotoolbox", "-i", str(p),
                       "-vf", f"fps={video_fps(p)},scale='min(1280,iw)':-2", "-frames:v", str(VIDEO_MAX_FRAMES), "-strict", "unofficial", f"{td}/%03d.jpg"]
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=900); hw = "videotoolbox"
                frames = sorted(Path(td).glob("*.jpg"))
                if not frames:
                    hw = "software"; r = subprocess.run([c for c in cmd if c not in ("-hwaccel", "videotoolbox")], capture_output=True, text=True, timeout=900)
                    frames = sorted(Path(td).glob("*.jpg"))
                if not frames:  # clips shorter than the sample interval yield nothing: grab the first frame
                    hw = "single-frame"
                    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-frames:v", "1", "-vf", "scale='min(1280,iw)':-2", "-strict", "unofficial", f"{td}/001.jpg"], capture_output=True, text=True, timeout=300)
                    frames = sorted(Path(td).glob("*.jpg"))
                if not frames: raise RuntimeError(f"ffmpeg produced no frames: {r.stderr.strip()[:300]}")
                frames_n = len(frames); first = load(frames[0]); w, h = first.size
                t = first.copy(); t.thumbnail((480, 480)); t.save(site / "thumbs" / f"{mid}.jpg", quality=82)
                for n, f in enumerate(frames): find(load(f), f"v{n}", mid, data, faces)
        return {"ok": True, "mid": mid, "kind": kind, "faces": faces, "secs": round(time.time() - t0, 3), "hw": hw,
                "frames": frames_n, "w": w, "h": h, "bytes": p.stat().st_size}
    except Exception as e:
        return {"ok": False, "mid": mid, "err": f"{type(e).__name__}: {e}", "tb": traceback.format_exc()}

# ---------------- clustering stage (re-runnable) ----------------
def recluster(job_dir: Path, tel: Telemetry):
    """Reads data/faces.npy + faces_meta.json + site/index.json; writes people, media[].people, samples, suggestions, labels."""
    data, site = job_dir / "data", job_dir / "site"
    E = np.load(data / "faces.npy").astype(np.float32); meta = json.loads((data / "faces_meta.json").read_text())
    idx = json.loads((site / "index.json").read_text()); media = idx["media"]
    labels, good, info = cluster_faces(E, meta, tel)
    for m in media: m["people"] = []
    per = {}
    for j, lab in enumerate(labels.tolist()):
        per.setdefault(lab, []).append(j); m = media[meta[j]["m"]]
        if lab not in m["people"]: m["people"].append(lab)
    people = []
    shutil.rmtree(site / "thumbs/faces", ignore_errors=True); (site / "thumbs/faces").mkdir(parents=True)
    for lab, js in per.items():
        gj = [j for j in js if good[j]] or js; c = E[gj].mean(0); c /= np.linalg.norm(c) + 1e-9
        det = np.array([meta[j]["det"] for j in gj]); px = np.array([meta[j]["px"] for j in gj])
        rep = gj[int(np.argmax(E[gj] @ c + 1.0 * det + 0.002 * np.minimum(px, 200)))]       # central, confident, large frontal face
        order = [gj[i] for i in np.argsort(-(E[gj] @ c))]; samples = [order[i] for i in np.linspace(0, len(order) - 1, min(8, len(order))).astype(int)]
        for j in {rep, *samples}: shutil.copy(data / "crops" / f"{meta[j]['crop']}.jpg", site / "thumbs/faces" / f"{meta[j]['crop']}.jpg")
        people.append({"id": int(lab), "name": "Unsorted" if lab == -1 else "", "avatar": f"thumbs/faces/{meta[rep]['crop']}.jpg",
                       "samples": [f"thumbs/faces/{meta[j]['crop']}.jpg" for j in samples], "count": len({meta[j]["m"] for j in js}), "faces": len(js)})
    people.sort(key=lambda p: (p["id"] == -1, -p["count"])); n = 0
    for p in people:
        if p["id"] != -1: n += 1; p["name"] = f"Person {n}"
    pid_name = {p["id"]: p["name"] for p in people}
    sug = [{**s, "a_name": pid_name.get(s["a"]), "b_name": pid_name.get(s["b"])} for s in info["suggestions"] if s["a"] in pid_name and s["b"] in pid_name]
    idx.update(people=people, suggestions=sug, dismissed=[]); (site / "index.json").write_text(json.dumps(idx))
    np.save(data / "labels.npy", labels)
    (data / "meta.json").write_text(json.dumps({**json.loads((data / "meta.json").read_text()), "face_media": [m["m"] for m in meta]}))
    return {"people": n, "good": int(good.sum()), "faces": len(E), **{k: v for k, v in info.items() if k != "suggestions"}, "suggestions": len(sug)}

# ---------------- orchestration ----------------
def run(job_dir: Path):
    job = json.loads((job_dir / "job.json").read_text()); tel = Telemetry(job_dir); site = job_dir / "site"; data = job_dir / "data"
    def set_status(**kw):
        j = json.loads((job_dir / "job.json").read_text()); j.update(kw); (job_dir / "job.json").write_text(json.dumps(j))
    set_status(status="running", started=time.time(), pid=os.getpid())
    tel.emit("job_start", f"job {job['id']} started", source=job["source"])
    try:
        tel.stage_start("resolve")
        kind, ref = sources.classify(job["source"]); tel.stage_end(kind=kind)
        settings = json.loads(SETTINGS.read_text()) if SETTINGS.exists() else {}
        root = Path(ref)
        if kind == "drive":
            root = job_dir / "raw"; root.mkdir(exist_ok=True); tel.stage_start("fetch")
            key = settings.get("google_api_key") or os.environ.get("GOOGLE_API_KEY")
            if key:
                files = sources.drive_list(ref, key, tel)
                if job.get("skip_videos"): files = [f for f in files if Path(f.get("rel") or f.get("name", "")).suffix.lower() not in sources.VIDEO_EXT]
                tel.emit("fetch_plan", f"{len(files)} files", files=len(files), bytes=sum(int(f.get('size', 0)) for f in files))
                sources.drive_download(files, root, key, tel)
                ids = {f["rel"]: f["id"] for f in files if "rel" in f and "id" in f}
            else:
                ids = {f.path: f.id for f in sources.drive_fetch_gdown(ref, root, tel, limit=job.get("limit"), skip_videos=bool(job.get("skip_videos")))}
            (job_dir / "drive_ids.json").write_text(json.dumps(ids))
            tel.stage_end()
        tel.stage_start("scan")
        files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in (IMG if job.get("skip_videos") else IMG | VID) and not p.name.startswith("."))
        if job.get("limit"):  # test hook: keep a mix of photos and videos
            n = int(job["limit"]); v = [p for p in files if p.suffix.lower() in VID][: n // 5]
            files = sorted([p for p in files if p.suffix.lower() in IMG][: n - len(v)] + v)
        if not files: raise RuntimeError("No supported photos/videos found in that source.")
        n_img = sum(p.suffix.lower() in IMG for p in files)
        tel.stage_end(files=len(files), images=n_img, videos=len(files) - n_img, bytes=sum(p.stat().st_size for p in files))

        shutil.rmtree(site, ignore_errors=True); shutil.rmtree(data, ignore_errors=True)
        for d in ("thumbs", "view"): (site / d).mkdir(parents=True)
        (data / "crops").mkdir(parents=True)
        from .engine import ensure_model, have_model
        if not have_model():   # first run: download once here, not in four workers at the same time
            tel.stage_start("model"); last = [0.0]
            def prog(done, total):
                if time.time() - last[0] > 1.5 or done == total:
                    last[0] = time.time(); tel.emit("progress", f"face model {done // 1_000_000}/{total // 1_000_000} MB", done=done // 1_000_000, total=max(total // 1_000_000, 1))
            ensure_model(prog); tel.stage_end()
        workers = int(job.get("workers", 4)); tel.stage_start("extract", workers=workers)
        results, failed, t0, nfaces = [], 0, time.time(), 0
        with Pool(workers, initializer=init_worker, initargs=(str(job_dir),)) as pool:
            for i, r in enumerate(pool.imap_unordered(process, [(i, str(p), str(site), str(data)) for i, p in enumerate(files)]), 1):
                if r["ok"]:
                    results.append(r); nfaces += len(r["faces"]); nm = files[r["mid"]].name
                    tel.emit("file", f"{nm}  {len(r['faces'])} faces  {r['secs']}s" + (f"  {r['frames']} frames ({r['hw']})" if r["hw"] else ""),
                             file=nm, kind=r["kind"], secs=r["secs"], faces=len(r["faces"]), hw=r["hw"], frames=r["frames"], bytes=r["bytes"])
                else:
                    failed += 1; tel.error(f"{files[r['mid']].name}: {r['err']}", file=files[r["mid"]].name, tb=r["tb"])
                if i % 5 == 0 or i == len(files):
                    el = time.time() - t0; rate = i / max(el, .01)
                    tel.emit("progress", f"{i}/{len(files)}", done=i, total=len(files), faces=nfaces, failed=failed, rate=round(rate, 2), eta=round((len(files) - i) / max(rate, .01), 1))
        if (job_dir / "worker_crash.log").exists(): raise RuntimeError("worker crashed on init:\n" + (job_dir / "worker_crash.log").read_text())
        tel.stage_end(files=len(results), faces=nfaces, failed=failed, files_per_sec=round(len(results) / max(time.time() - t0, .01), 2))

        tel.stage_start("cluster")
        results.sort(key=lambda r: r["mid"]); new_id = {r["mid"]: i for i, r in enumerate(results)}
        media = [{"id": i, "name": files[r["mid"]].name, "rel": str(files[r["mid"]].relative_to(root)), "type": r["kind"], "w": r["w"], "h": r["h"], "bytes": r["bytes"],
                  "thumb": f"thumbs/{i}.jpg", "view": f"view/{i}.jpg" if r["kind"] == "image" else None, "people": []} for i, r in enumerate(results)]
        for i, r in enumerate(results):   # renumber files so media id == filename index (failed files leave gaps)
            if i != r["mid"]:
                for sub in ("thumbs", "view"):
                    s = site / sub / f"{r['mid']}.jpg"
                    if s.exists(): s.rename(site / sub / f"{i}.jpg")
        flat = [(new_id[r["mid"]], f) for r in results for f in r["faces"]]
        meta = [{"m": m, "crop": f["crop"], "frame": f["frame"], "det": f["det"], "px": f["px"], "yaw": f["yaw"], "pitch": f["pitch"], "norm": f["norm"], "sharp": f["sharp"], "edge": f["edge"]} for m, f in flat]
        np.save(data / "faces.npy", (np.stack([f["e"] for _, f in flat]) if flat else np.zeros((0, 512), np.float32)).astype(np.float16))
        (data / "faces_meta.json").write_text(json.dumps(meta)); (data / "meta.json").write_text(json.dumps({"root": str(root)}))
        (site / "index.json").write_text(json.dumps({"job": job["id"], "title": job["name"], "people": [], "media": media}))
        summary = recluster(job_dir, tel)
        tel.stage_end(**summary)
        tel.stage_start("finalize"); tel.stage_end()
        total = time.time() - json.loads((job_dir / "job.json").read_text())["started"]
        set_status(status="done", finished=time.time(), media=len(media), people=summary["people"], faces=len(flat))
        tel.emit("job_done", f"done in {total:.0f}s: {len(media)} media, {len(flat)} faces", secs=round(total, 1))
    except Exception as e:
        tel.error(f"{type(e).__name__}: {e}", tb=traceback.format_exc())
        set_status(status="failed", finished=time.time(), error=str(e)); tel.emit("job_failed", str(e), level="error"); sys.exit(1)

def cli(argv):
    jd = Path(argv[0])
    if "--recluster" in argv:
        tel = Telemetry(jd); tel.stage_start("cluster"); print(json.dumps(recluster(jd, tel))); tel.stage_end()
    else:
        run(jd)

if __name__ == "__main__": cli(sys.argv[1:])
