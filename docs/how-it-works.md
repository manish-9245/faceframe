# How it works

```
source ─► resolve ─► fetch ─► scan ─► extract ─► cluster ─► finalize ─► gallery
          (folder    (Drive   (list   (faces,    (people)   (index,     (UI, zips,
           or link)   only)    media)  thumbs)               avatars)    export)
```

Every stage emits structured events to `events.jsonl` in the job folder. The UI tails them live over SSE.

## Extract

A pool of worker processes (spawn, one model each) reads files in parallel. For each photo or video frame:

1. Detect faces with **SCRFD** and compute a 512-d **ArcFace** embedding (InsightFace `buffalo_l`) through ONNX Runtime. Providers are chosen at runtime: CUDA, CoreML (Apple Neural Engine and GPU) or CPU.
2. Record quality signals per face: detector score, size in pixels, yaw, pitch, embedding norm, sharpness, and whether it touches the frame edge.
3. Save a 480px thumbnail and a 1600px viewing copy. Videos are sampled at a fixed rate with ffmpeg (VideoToolbox when available, software fallback).

## Cluster

The common failure of face grouping is **one person split into several groups** (profile views, sunglasses, a different year). faceframe fights it in four steps (`faceframe/cluster.py`):

1. **Quality gate.** Only frontal, sharp, uncut, confident faces may *form* a person. Everything else can only *join* one. Low-quality faces make fragments, not people.
2. **Top-k linkage.** HDBSCAN builds the initial groups from good faces. Two groups merge when their best-matching faces agree (mean of the 5 best cross-pair similarities) and their centroids are not far apart. Averages alone fail because pose changes drag centroids apart.
3. **Same-frame veto.** Two faces in one photo are two people. Groups that share two or more frames are never merged.
4. **Attach, then ask.** Leftover faces join the nearest person above a threshold (best match first, never into someone already in that frame). Pairs that are close but not close enough become **suggestions** in the "Possible duplicates" panel for a human to confirm.

All thresholds are constants at the top of `cluster.py`. They were calibrated on a real event set (frontal faces sit at embedding norm 19 to 27 and pitch 0.37 to 0.73).

## Edits

Merge, hide, and dismiss rewrite `site/index.json` and keep one undo snapshot. `python -m faceframe.pipeline <job_dir> --recluster` re-runs clustering from saved embeddings (this discards manual edits).

## Where things are stored

```
~/.faceframe/
  jobs/<id>/job.json        status and options
  jobs/<id>/events.jsonl    structured telemetry
  jobs/<id>/site/           index.json, thumbs/, view/ (what the gallery serves)
  jobs/<id>/data/           embeddings and face metadata
  logs/server.jsonl         request log
  data/settings.json        optional Google API key (mode 600)
```
