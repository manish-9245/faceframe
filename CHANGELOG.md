# Changelog

All notable changes. Format based on [Keep a Changelog](https://keepachangelog.com/).

## Unreleased

## 0.2.1

- **Skip videos** option (Options on the first screen, or `skip_videos` in `POST /api/jobs`): photos only, much faster for Drive folders with large videos.
- Drive downloads now resume. A dropped 800 MB video continues instead of restarting.

## 0.2.0

- **Mac app.** A `.dmg` for Apple Silicon with its own icon and a native window. No Python or ffmpeg needed.
- ffmpeg is now bundled (`imageio-ffmpeg`), so videos work without installing it.
- The app picks the next free port if 8000 is taken.
- Cancelling a job stops its whole process tree.

- **Link to Drive export** for Google Drive galleries: the exported site links to and renders files from Drive instead of copying photos (`?links=1`).

## 0.1.0

First public release.

- Folder or public Google Drive source, with native folder picker on macOS
- InsightFace detection and recognition on CoreML, CUDA or CPU
- Clustering with quality gate, top-k linkage, same-frame veto and a duplicates review queue
- Gallery with people rail, justified grid, lightbox, selection, zips, rename, merge, hide, undo
- Find me by selfie or live camera
- Static export of the whole gallery or one site per person
- Live telemetry dashboard and structured logs
- Pip the mascot and motion layer
