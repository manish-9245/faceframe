"""Resolve a user-supplied source (local path or public Google Drive link) to a local media directory."""
import re, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import httpx

DRIVE_FOLDER = re.compile(r"drive\.google\.com/(?:drive/(?:u/\d+/)?folders/|folderview\?id=|open\?id=)([\w-]{10,})")
MEDIA_MIME = ("image/", "video/")
VIDEO_EXT = {".mov", ".mp4", ".m4v", ".webm"}
MEDIA_EXT = {".jpg", ".jpeg", ".png", ".heic", ".webp"} | VIDEO_EXT

def classify(source: str) -> tuple[str, str]:
    """-> ('local', abs_path) | ('drive', folder_id). Raises ValueError with a user-readable message."""
    s = source.strip().strip("'\"").replace("\\ ", " ")   # a path pasted with Terminal-style escaped spaces
    m = DRIVE_FOLDER.search(s)
    if m: return "drive", m.group(1)
    if "drive.google.com" in s or "docs.google.com" in s:
        raise ValueError("Only public Google Drive *folder* links are supported (…/drive/folders/<id>).")
    p = Path(s).expanduser()
    if not p.exists(): raise ValueError(f"Path does not exist: {p}")
    if not p.is_dir(): raise ValueError(f"Not a folder: {p}")
    return "local", str(p.resolve())

def drive_list(folder_id: str, api_key: str, tel) -> list[dict]:
    """Recursive listing via Drive API v3 (public folders work with just an API key; no 50-file cap)."""
    out, stack = [], [("", folder_id)]
    with httpx.Client(timeout=30) as c:
        while stack:
            prefix, fid = stack.pop(); token = None
            while True:
                r = c.get("https://www.googleapis.com/drive/v3/files", params={
                    "q": f"'{fid}' in parents and trashed=false", "pageSize": 1000, "key": api_key, "pageToken": token,
                    "fields": "nextPageToken,files(id,name,mimeType,size)"})
                if r.status_code != 200:
                    raise RuntimeError(f"Drive API {r.status_code}: {r.json().get('error', {}).get('message', r.text[:200])}")
                j = r.json()
                for f in j["files"]:
                    if f["mimeType"] == "application/vnd.google-apps.folder": stack.append((f"{prefix}{f['name']}/", f["id"]))
                    elif f["mimeType"].startswith(MEDIA_MIME) and Path(f["name"]).suffix.lower() in MEDIA_EXT: out.append({**f, "rel": f"{prefix}{f['name']}"})
                token = j.get("nextPageToken")
                if not token: break
            tel.emit("fetch_list", f"listed {len(out)} media files", found=len(out))
    return out

def drive_download(files: list[dict], dest: Path, api_key: str, tel, workers: int = 8):
    done, total_bytes, t0 = [0, 0], sum(int(f.get("size", 0)) for f in files), time.time()

    def one(f):
        p = dest / f["rel"]; p.parent.mkdir(parents=True, exist_ok=True)
        size = int(f.get("size", 0))
        if p.exists() and p.stat().st_size == size: return size, True
        for attempt in range(4):
            try:
                with httpx.stream("GET", f"https://www.googleapis.com/drive/v3/files/{f['id']}",
                                  params={"alt": "media", "key": api_key}, timeout=60) as r:
                    r.raise_for_status()
                    with open(p.with_suffix(p.suffix + ".part"), "wb") as w:
                        for chunk in r.iter_bytes(1 << 20): w.write(chunk)
                p.with_suffix(p.suffix + ".part").rename(p); return size, False
            except Exception as e:
                tel.warn(f"download retry {attempt + 1} for {f['rel']}: {e}", file=f["rel"])
                time.sleep(2 ** attempt)
        tel.error(f"download failed: {f['rel']}", file=f["rel"]); return 0, False

    with ThreadPoolExecutor(workers) as ex:
        for i, (size, cached) in enumerate((fu.result() for fu in as_completed([ex.submit(one, f) for f in files])), 1):
            done[0] = i; done[1] += size
            if i % 10 == 0 or i == len(files):
                el = time.time() - t0
                tel.emit("progress", f"downloaded {i}/{len(files)}", done=i, total=len(files),
                         bytes=done[1], bytes_total=total_bytes, mbps=round(done[1] / max(el, .01) / 1e6, 1))

def drive_ids(folder_id: str) -> dict:
    """{relative path: Drive file id} for a public folder. Lets a gallery link back to the originals."""
    import gdown
    return {f.path: f.id for f in gdown.download_folder(id=folder_id, skip_download=True, quiet=True) or []}

def drive_fetch_gdown(folder_id: str, dest: Path, tel, limit: int | None = None, workers: int = 6, skip_videos: bool = False):
    """No API key needed (gdown >= 6 lists the whole folder). List first, then download in parallel with telemetry."""
    import gdown
    listing = gdown.download_folder(id=folder_id, skip_download=True, quiet=True) or []
    media = [f for f in listing if Path(f.path).suffix.lower() in (MEDIA_EXT - VIDEO_EXT if skip_videos else MEDIA_EXT)]
    if limit: media = media[:limit]
    tel.emit("fetch_plan", f"{len(media)} media files of {len(listing)} listed", files=len(media), listed=len(listing))
    if not media: raise RuntimeError("That Drive folder is empty or not shared publicly ('Anyone with the link').")
    t0, nbytes = time.time(), [0]

    def one(f):
        p = dest / f.path; p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists() and p.stat().st_size > 0: return p.stat().st_size
        # gdown resumes only when exactly one partial file exists; older versions left one per retry. Keep the largest.
        parts = sorted((x for x in p.parent.glob(p.name + "*.part") if len(x.name) == len(p.name) + 13), key=lambda x: x.stat().st_size)
        for x in parts[:-1]: x.unlink(missing_ok=True)
        for attempt in range(4):
            try:
                out = gdown.download(id=f.id, output=str(p), quiet=True, resume=True)   # resume: a dropped 800 MB video continues, not restarts
                if out and p.exists(): return p.stat().st_size
                raise RuntimeError("gdown returned nothing (quota or permission)")
            except Exception as e:
                tel.warn(f"download retry {attempt + 1} for {f.path}: {e}", file=f.path); time.sleep(3 * (attempt + 1))
        tel.error(f"download failed: {f.path}", file=f.path); return 0

    with ThreadPoolExecutor(workers) as ex:   # as_completed: one huge video must not hold the counter back
        for i, size in enumerate((fu.result() for fu in as_completed([ex.submit(one, f) for f in media])), 1):
            nbytes[0] += size
            if i % 5 == 0 or i == len(media):
                el = max(time.time() - t0, .01)
                tel.emit("progress", f"downloaded {i}/{len(media)}", done=i, total=len(media), bytes=nbytes[0],
                         mbps=round(nbytes[0] / el / 1e6, 1), rate=round(i / el, 2), eta=round((len(media) - i) / (i / el), 1))
    return media
