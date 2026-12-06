"""Clustering behaviour on synthetic embeddings (no models, no GPU, runs in a second)."""
import numpy as np
from faceframe.cluster import cluster_faces

class Tel:
    def emit(self, *a, **k): pass

def unit(v): return v / np.linalg.norm(v, axis=-1, keepdims=True)

def make(n_people=3, per=12, noise=0.03, seed=0):
    rng = np.random.default_rng(seed); centers = unit(rng.normal(size=(n_people, 512)))
    E, meta, truth = [], [], []
    for p in range(n_people):
        for i in range(per):
            E.append(unit(centers[p] + noise * rng.normal(size=512)))
            meta.append(dict(det=0.9, px=120, yaw=0.1, sharp=80.0, edge=False, norm=22.0, pitch=0.5, frame=f"{p}:{i}")); truth.append(p)
    return np.array(E, np.float32), meta, np.array(truth)

def test_separates_distinct_people():
    E, meta, truth = make()
    labels, good, info = cluster_faces(E, meta, Tel())
    assert good.all() and len(set(labels.tolist()) - {-1}) == 3
    for p in range(3): assert len(set(labels[truth == p].tolist())) == 1   # nobody split

def split_identity(shared_frames):
    """One identity, two tight sub-groups (think: with and without glasses). Merged unless they share frames."""
    rng = np.random.default_rng(3); base = unit(rng.normal(size=512)); other = unit(base + 0.9 * unit(rng.normal(size=512)))
    E, meta = [], []
    for g, c in enumerate((base, other)):
        for i in range(10):
            E.append(unit(c + 0.012 * rng.normal(size=512)))
            meta.append(dict(det=0.9, px=120, yaw=0.1, sharp=80.0, edge=False, norm=22.0, pitch=0.5, frame=f"s{i}" if shared_frames else f"{g}:{i}"))
    return np.array(E, np.float32), meta

def test_same_frame_veto_keeps_people_apart():
    n = lambda sh: len(set(cluster_faces(*split_identity(sh), Tel())[0].tolist()) - {-1})
    assert n(False) == 1 and n(True) == 2

def test_low_quality_faces_cannot_form_a_group():
    E, meta, _ = make(n_people=1, per=10)
    for m in meta: m["sharp"] = 1.0     # all blurry
    labels, good, _ = cluster_faces(E, meta, Tel())
    assert not good.any() and (labels == -1).all()
