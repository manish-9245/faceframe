# Changelog

All notable changes. Format based on [Keep a Changelog](https://keepachangelog.com/).

## Unreleased

## 0.2.3 - 2026-12-06
- **Exported sites open by double-click.** They failed with "Failed to fetch" when opened from disk (`file://`), because browsers block loading `index.json` there. The data now ships inside `config.js`, so no web server is needed to look at an export. Re-export galleries made with older versions.

## 0.2.2 - 2026-12-06
Bug-fix release.

- **First run no longer races.** The face model is downloaded once, before the workers start, with a progress bar and a Cloudflare mirror for networks that can't reach GitHub's download host. Before, four workers could download and unzip it at the same time and fail. The app no longer starts the 300 MB download silently at launch.
- **Drive progress is accurate.** The file counter no longer stalls behind one large video, and partial downloads resume even if an older version left several partial files.
- **Long videos are covered end to end.** Sampling now spreads over the whole clip instead of the first 80 seconds, and a stuck ffmpeg can no longer hang a job.
- **Security.** The server rejects requests for other host names (DNS rebinding) and cross-site POSTs, so a web page you visit can't start or cancel scans.
- Exporting a person renamed with non-English characters no longer fails.
- Zip downloads ignore invalid ids and skip a missing original instead of breaking the file.
- "Process only the first N files" shows a clear error for a non-number.
- Quitting with Cmd+Q stops running scans. Selfie search on a gallery with no faces no longer errors.
- Event numbers continue after a re-run, a path pasted with escaped spaces works, and the Drive listing skips unsupported file types.
- Fixed leftover wording that still described folders first.

## 0.2.1 - 2026-12-06
- **Skip videos** option (Options on the first screen, or `skip_videos` in `POST /api/jobs`): photos only, much faster for Drive folders with large videos.
- Drive downloads now resume. A dropped 800 MB video continues instead of restarting.

## 0.2.0 - 2026-12-06
- **Mac app.** A `.dmg` for Apple Silicon with its own icon and a native window. No Python or ffmpeg needed.
- ffmpeg is now bundled (`imageio-ffmpeg`), so videos work without installing it.
- The app picks the next free port if 8000 is taken.
- Cancelling a job stops its whole process tree.

- **Link to Drive export** for Google Drive galleries: the exported site links to and renders files from Drive instead of copying photos (`?links=1`).

## 0.1.0 - 2026-12-06
First public release.

- Folder or public Google Drive source, with native folder picker on macOS
- InsightFace detection and recognition on CoreML, CUDA or CPU
- Clustering with quality gate, top-k linkage, same-frame veto and a duplicates review queue
- Gallery with people rail, justified grid, lightbox, selection, zips, rename, merge, hide, undo
- Find me by selfie or live camera
- Static export of the whole gallery or one site per person
- Live telemetry dashboard and structured logs
- Pip the mascot and motion layer
