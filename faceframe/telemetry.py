"""Structured telemetry: one JSON object per line in <job>/events.jsonl.
Every event: {t, seq, level, stage, type, msg, ...fields}. The server tails this file for SSE and the log viewer."""
import json, threading, time
from pathlib import Path

class Telemetry:
    def __init__(self, job_dir: Path):
        self.path, self.seq, self.lock = Path(job_dir) / "events.jsonl", 0, threading.Lock()
        try: self.seq = json.loads(self.path.read_text().rstrip("\n").rsplit("\n", 1)[-1])["seq"]   # continue numbering after a re-run, so clients don't drop "duplicate" events
        except Exception: pass
        self.f = open(self.path, "a", buffering=1)
        self.stage, self.t0 = None, time.time()
        self.stage_t0: dict[str, float] = {}

    def emit(self, type: str, msg: str = "", level: str = "info", **fields):
        with self.lock:
            self.seq += 1
            self.f.write(json.dumps({"t": round(time.time(), 3), "seq": self.seq, "level": level, "stage": self.stage,
                                     "type": type, "msg": msg, **fields}, default=str) + "\n")

    def stage_start(self, name: str, **kw):
        self.stage = name; self.stage_t0[name] = time.time()
        self.emit("stage_start", f"{name} started", **kw)

    def stage_end(self, **kw):
        secs = round(time.time() - self.stage_t0[self.stage], 2)
        self.emit("stage_end", f"{self.stage} done in {secs}s", secs=secs, **kw)

    def error(self, msg: str, **kw): self.emit("error", msg, level="error", **kw)
    def warn(self, msg: str, **kw): self.emit("warn", msg, level="warn", **kw)
