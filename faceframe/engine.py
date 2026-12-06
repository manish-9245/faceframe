"""Hardware selection (Apple Neural Engine / GPU via CoreML, CUDA, else CPU) and one-time face model download."""
import os, shutil, zipfile
from pathlib import Path
import httpx
import onnxruntime as ort

MODEL_ROOT = Path(os.environ.get("FACEFRAME_MODELS", Path.home() / ".insightface")).expanduser()
MODEL_DIR = MODEL_ROOT / "models" / "buffalo_l"
MODEL_FILES = ("det_10g.onnx", "w600k_r50.onnx")          # detection + recognition: all faceframe uses
MODEL_URLS = ["https://github.com/deepinsight/insightface/releases/download/model-zoo/buffalo_l.zip",
              "https://faceframe.buildwithmanish.com/download/model"]   # same file through Cloudflare, for networks that can't reach GitHub's download host

def providers() -> list[str]:
    have = ort.get_available_providers()
    return [p for p in ("CUDAExecutionProvider", "CoreMLExecutionProvider") if p in have] + ["CPUExecutionProvider"]

def have_model() -> bool: return all((MODEL_DIR / f).is_file() for f in MODEL_FILES)

def _fetch(url: str, part: Path, progress):
    """Download url to part, resuming a previous partial download. Raises on a short or failed transfer."""
    have = part.stat().st_size if part.exists() else 0
    headers = {"Range": f"bytes={have}-"} if have else {}
    with httpx.stream("GET", url, headers=headers, follow_redirects=True, timeout=httpx.Timeout(20, read=60)) as r:
        if r.status_code == 416: return   # nothing left to fetch: the partial file is already complete
        r.raise_for_status()
        resumed = r.status_code == 206
        if not resumed: have = 0           # server ignored Range: start over
        total = have + int(r.headers.get("content-length", 0))
        done = have
        with open(part, "ab" if resumed else "wb") as w:
            for chunk in r.iter_bytes(1 << 20):
                w.write(chunk); done += len(chunk)
                if progress: progress(done, total)
        if total and done < total: raise RuntimeError(f"download ended early ({done} of {total} bytes)")

def ensure_model(progress=None):
    """Make sure the face model is on disk. Safe to call from several processes at once: one downloads, the rest wait for it.
    insightface's own downloader treats an existing folder as 'installed', so parallel workers could load half-extracted files."""
    if have_model(): return
    models = MODEL_ROOT / "models"; models.mkdir(parents=True, exist_ok=True)
    lock = open(MODEL_ROOT / ".faceframe-model.lock", "w")
    try:
        try:
            import fcntl; fcntl.flock(lock, fcntl.LOCK_EX)
        except ImportError: pass   # no flock (Windows): single-process use only
        if have_model(): return
        zp = models / "buffalo_l.zip.part"; err = None
        for url in MODEL_URLS:
            try: _fetch(url, zp, progress); err = None; break
            except Exception as e: err = e
        if err: raise RuntimeError(f"Could not download the face model (about 300 MB): {err}. Check your internet connection and try again.")
        tmp = models / "buffalo_l.extracting"
        try:
            shutil.rmtree(tmp, ignore_errors=True)
            with zipfile.ZipFile(zp) as z: z.extractall(tmp)
        except zipfile.BadZipFile:
            zp.unlink(missing_ok=True); raise RuntimeError("The downloaded face model was corrupt. Please try again.")
        for f in MODEL_FILES:
            if not (tmp / f).is_file(): raise RuntimeError(f"Downloaded face model is missing {f}")
        if MODEL_DIR.exists(): shutil.rmtree(MODEL_DIR)
        tmp.rename(MODEL_DIR); zp.unlink()
    finally:
        lock.close()
