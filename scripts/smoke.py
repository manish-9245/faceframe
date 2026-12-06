"""End-to-end smoke test against a running server: python smoke.py <folder> [base_url]
Creates a 30-file job, waits, then checks stages, logs, gallery index, media, zip, range requests, and selfie match."""
import sys, time, io, zipfile
import httpx

src = sys.argv[1]; base = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000"
c = httpx.Client(base_url=base, timeout=120)
bad = c.post("/api/jobs", json={"source": "/definitely/not/here"}); assert bad.status_code == 400, "bad path must be rejected"
j = c.post("/api/jobs", json={"source": src, "limit": 30, "name": "smoke"}).json(); jid = j["id"]
for _ in range(120):
    s = c.get(f"/api/jobs/{jid}").json()
    if s["status"] not in ("queued", "running"): break
    time.sleep(2)
assert s["status"] == "done", f"job ended {s['status']}: {s.get('error')}"
assert [x["name"] for x in s["stages"]][-3:] == ["extract", "cluster", "finalize"], s["stages"]
assert s["counts"]["error"] == 0, c.get(f"/api/jobs/{jid}/logs", params={"level": "error"}).json()
idx = c.get(f"/api/g/{jid}").json(); assert len(idx["media"]) >= 25 and idx["people"], "gallery index empty"
m = idx["media"][0]; assert c.get(f"/media/{jid}/{m['thumb']}").status_code == 200
r = c.get(f"/o/{jid}/{m['id']}", headers={"Range": "bytes=0-99"}); assert r.status_code == 206, "Range unsupported (video seek would break)"
p = next(p for p in idx["people"] if p["id"] != -1)
z = zipfile.ZipFile(io.BytesIO(c.get(f"/zip/{jid}", params={"person": p["id"], "kind": "view"}).content)); assert z.testzip() is None and z.namelist()
img = next(x for x in idx["media"] if x["type"] == "image" and x["people"])
r = c.post(f"/api/g/{jid}/match", files={"file": c.get(f"/media/{jid}/{img['view']}").content}).json()
assert r["found"] and img["id"] in r["media"], f"selfie match missed its own photo: {r}"
c.delete(f"/api/jobs/{jid}")
print(f"OK  {len(idx['media'])} media, {len(idx['people'])} groups, zip of {len(z.namelist())}, match top_sim {r['top_sim']}")
