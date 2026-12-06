"""Face clustering with guards against the usual failure: one person split into several groups.

1. Quality gate: only frontal, sharp, uncut, confident faces may FORM a person. Others can only attach to one.
2. Linkage: two people are compared by their best-matching faces (top-k mean), not just the average, because pose changes
   drag centroids apart. Centroids use good faces only, so attaching leftovers can't shift them.
3. Cannot-link: two faces in the same frame are different people. If two groups share >= VETO frames they are never merged.
4. Whatever is near the threshold becomes a suggestion for human review instead of a guess."""
import numpy as np

MIN_DET, MIN_PX, MAX_YAW, MIN_SHARP = 0.6, 40, 0.45, 15.0
MIN_NORM, MIN_PITCH, MAX_PITCH = 18.0, 0.30, 0.75   # calibrated on an event set: frontal faces sit at norm 19-27, pitch 0.37-0.73
MIN_CLUSTER = 3
TOPK = 5                 # linkage = mean of the k best cross-pair similarities
MERGE_LINK = 0.55        # auto-merge when linkage >= this ...
MERGE_CENT = 0.40        # ... and centroids are at least this similar
VETO = 2                 # groups sharing this many frames are different people
SUGGEST_LINK = 0.42      # unmerged pairs above this go to the review panel
ATTACH_GOOD, ATTACH_BAD = 0.40, 0.42   # leftover faces attach to the nearest person above this
MAX_SUGGESTIONS = 30

def quality_mask(meta):
    return np.array([m["det"] >= MIN_DET and m["px"] >= MIN_PX and m["yaw"] <= MAX_YAW and m["sharp"] >= MIN_SHARP and not m["edge"]
                     and m.get("norm", 99) >= MIN_NORM and MIN_PITCH <= m.get("pitch", 0.5) <= MAX_PITCH for m in meta], bool)

def cluster_faces(E, meta, tel):
    n = len(E); labels = np.full(n, -1); good = quality_mask(meta)
    gi = np.where(good)[0]
    if len(gi) >= MIN_CLUSTER:
        from sklearn.cluster import HDBSCAN
        labels[gi] = HDBSCAN(min_cluster_size=MIN_CLUSTER, min_samples=2).fit_predict(E[gi])
    ids = sorted(set(labels.tolist()) - {-1}); raw = len(ids)
    pos = np.full(n, -1); pos[gi] = np.arange(len(gi)); G = E[gi] @ E[gi].T if len(gi) else np.zeros((0, 0), np.float32)
    core = {c: np.where(labels == c)[0] for c in ids}                            # good faces only, never changes after attach
    frames = {c: {meta[j]["frame"] for j in core[c]} for c in ids}

    def cent(c): v = E[core[c]].mean(0); return v / (np.linalg.norm(v) + 1e-9)
    cents = {c: cent(c) for c in ids}
    def link(a, b):
        S = G[np.ix_(pos[core[a]], pos[core[b]])]; k = min(TOPK, S.size)
        return float(np.partition(S.ravel(), -k)[-k:].mean()), float(cents[a] @ cents[b]), len(frames[a] & frames[b])
    pair = {}
    def refresh(a):
        for b in list(core):
            if b == a: continue
            key = (min(a, b), max(a, b))
            pair[key] = link(a, b) if cents[a] @ cents[b] > 0.25 else (0.0, 0.0, 0)    # cheap prefilter
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            pair[(a, b)] = link(a, b) if cents[a] @ cents[b] > 0.25 else (0.0, 0.0, 0)
    merges = vetoed = 0
    while True:
        best = max(((k, v) for k, v in pair.items() if v[0] >= MERGE_LINK and v[1] >= MERGE_CENT and v[2] < VETO), key=lambda kv: kv[1][0], default=None)
        if best is None: break
        (a, b), _ = best
        core[a] = np.concatenate([core[a], core[b]]); frames[a] |= frames[b]; cents[a] = cent(a)
        labels[labels == b] = a; del core[b], frames[b], cents[b]; merges += 1
        for k in [k for k in pair if b in k or a in k]: del pair[k]
        refresh(a)
    vetoed = sum(1 for v in pair.values() if v[0] >= MERGE_LINK and v[1] >= MERGE_CENT and v[2] >= VETO)

    # attach leftovers (bad-quality faces and HDBSCAN noise), best matches first, never into a person already present in that frame
    attached = 0; alive = sorted(core)
    if alive:
        C = np.stack([cents[c] for c in alive]); cand = np.where(labels == -1)[0]; S = E[cand] @ C.T
        for r in np.argsort(-S.max(1)):
            j = cand[r]; thr = ATTACH_GOOD if good[j] else ATTACH_BAD
            for ci in np.argsort(-S[r]):
                if S[r, ci] < thr: break
                c = alive[ci]
                if meta[j]["frame"] in frames[c]: continue
                labels[j] = c; frames[c].add(meta[j]["frame"]); attached += 1; break

    sug = sorted(({"a": int(a), "b": int(b), "score": round(v[0], 3), "centroid": round(v[1], 3), "shared": v[2]} for (a, b), v in pair.items()
                  if SUGGEST_LINK <= v[0] and v[2] < VETO), key=lambda s: -s["score"])[:MAX_SUGGESTIONS]
    unsorted = int((labels == -1).sum())
    tight = []
    for c in core:
        m = np.where(labels == c)[0]; s = E[m] @ cents[c]
        tight.append({"person": int(c), "faces": int(len(m)), "sim_p10": round(float(np.percentile(s, 10)), 3), "sim_p50": round(float(np.median(s)), 3)})
    tel.emit("cluster_stats", f"{raw} raw groups -> {len(core)} after {merges} merges ({vetoed} blocked by same-frame veto); "
             f"{attached} leftover faces attached, {unsorted} unsorted; {int((~good).sum())} low-quality faces; {len(sug)} review suggestions",
             raw=raw, merged=merges, final=len(core), vetoed=vetoed, attached=attached, unsorted=unsorted, low_quality=int((~good).sum()), suggestions=len(sug))
    tel.emit("cluster_quality", "per-person tightness (cosine to centroid)", people=sorted(tight, key=lambda t: -t["faces"])[:15])
    return labels, good, {"raw": raw, "merged": merges, "vetoed": vetoed, "attached": attached, "unsorted": unsorted, "low_quality": int((~good).sum()), "suggestions": sug}
