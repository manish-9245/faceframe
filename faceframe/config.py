"""Where faceframe keeps its data. Override with FACEFRAME_HOME."""
import os
from pathlib import Path

HOME = Path(os.environ.get("FACEFRAME_HOME", Path.home() / ".faceframe")).expanduser()


def ensure_ffmpeg():
    """Videos need ffmpeg. If it isn't installed, expose the static binary shipped with imageio-ffmpeg as `ffmpeg`."""
    import shutil, sys
    if shutil.which("ffmpeg"): return
    try: import imageio_ffmpeg; src = Path(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception: return   # no ffmpeg: videos fail with a readable per-file error, photos still work
    bin_dir = HOME / "bin"; bin_dir.mkdir(parents=True, exist_ok=True)
    dst = bin_dir / ("ffmpeg.exe" if sys.platform == "win32" else "ffmpeg")
    if not dst.exists() or dst.stat().st_size != src.stat().st_size: shutil.copy2(src, dst); dst.chmod(0o755)
    os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")

ensure_ffmpeg()
