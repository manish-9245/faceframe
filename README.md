<div align="center">

# faceframe

### Open-source, offline photo organizer that sorts photos and videos by face

**Paste the Google Drive link your photographer shared. Everyone finds their own photos.**

<a href="https://github.com/manish-9245/faceframe/releases/latest/download/faceframe-macos-arm64.dmg"><img src="packaging/assets/icon-1024.png" alt="faceframe app icon" width="96"></a>

### [Download for Mac](https://github.com/manish-9245/faceframe/releases/latest/download/faceframe-macos-arm64.dmg)

Free, open source, Apple Silicon, macOS 12+. A normal app: no Python, no terminal, no ffmpeg.

Runs entirely on your machine. No account, no upload, no API key.

[Website](https://faceframe.buildwithmanish.com) · [Quick start](#quick-start) · [How it works](docs/how-it-works.md) · [Deploy a gallery](docs/deploy.md) · [Contributing](CONTRIBUTING.md)

[![CI](https://github.com/manish-9245/faceframe/actions/workflows/ci.yml/badge.svg)](https://github.com/manish-9245/faceframe/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%E2%80%933.13-blue)

</div>

[![faceframe demo: paste a Drive link, get a gallery sorted by face](docs/media/demo.gif)](https://faceframe.buildwithmanish.com/#demo)

<p align="center"><a href="https://faceframe.buildwithmanish.com/demo.mp4"><b>Watch the 42-second demo with voiceover and sound</b></a></p>

**faceframe** is a free, MIT-licensed tool that groups the photos and videos in a folder or a public Google Drive link by the people in them. It uses InsightFace (SCRFD + ArcFace) face recognition on your own machine, so nothing is uploaded, and it produces a gallery you can browse, download by person, and export as a static website. It is built for event photos: weddings, festivals, reunions, trips.

Photographers and videographers deliver events as one Google Drive folder with thousands of files, and every guest wants only the ones they are in (weddings, festivals, reunions, trips). faceframe finds every face, groups them by person, and gives you a gallery you can browse, download by person, and share as a static website.

## Features

- **Built for Google Drive.** Paste a public Drive folder link, no sign-in or API key. A local folder on disk also works (optional, with a native picker).
- **Sorted by face, with guardrails.** InsightFace (SCRFD + ArcFace) embeddings, HDBSCAN clustering, and a quality gate, same-frame veto and review queue to stop one person being split into two groups. [Details](docs/how-it-works.md).
- **Photos and videos.** Videos are sampled frame by frame, and a video appears under every person found in it.
- **Find me.** Upload a selfie or use the live camera to see every photo you are in.
- **Download anything.** One file, a selection, one person, or everything, as a streaming zip.
- **Fix mistakes in the UI.** Rename people and galleries, merge duplicates, mark a group "not a person", undo.
- **Export a static site.** The whole gallery, or one site per person, as a zip you can host anywhere.
- **Fast on a laptop.** Runs on the Apple Neural Engine via CoreML (CUDA or CPU elsewhere). About 6 files per second on an M-series Mac.
- **Telemetry you can read.** Live stages, throughput, ETA, CPU and memory, and structured JSON logs with filtering and export.

## Quick start

**Mac app (easiest)**

1. [Download faceframe-macos-arm64.dmg](https://github.com/manish-9245/faceframe/releases/latest/download/faceframe-macos-arm64.dmg) and drag **faceframe** into Applications.
2. First launch only: **right-click faceframe, choose Open, then Open again.** macOS asks because the app is not notarized yet (that needs a paid Apple developer account).
3. Paste a Google Drive link and press **Build gallery**. The first run downloads the face model (about 300 MB) once.

Intel Mac, Windows or Linux? Use one of the options below.

**Terminal or from source.** You need Python 3.10 or newer (ffmpeg is bundled). On macOS: `brew install python`.

**One line**

```bash
curl -fsSL https://faceframe.buildwithmanish.com/install.sh | bash
faceframe
```

**From source**

```bash
git clone https://github.com/manish-9245/faceframe.git
cd faceframe
make run
```

**Docker (CPU)**

```bash
PHOTOS=/path/to/your/photos docker compose up --build
```

Open <http://localhost:8000>, click **Browse** (or paste a path or Drive link), and press **Build gallery**. The first run downloads the face model (about 300 MB) once.

> A Drive folder must be shared as **Anyone with the link**. Files Google refuses to serve publicly are skipped and listed in the logs.

## Architecture (high level)

Everything runs on one machine. A small FastAPI server starts one pipeline subprocess per job, and a vanilla-JS single-page app reads the results.

<p align="center"><img src="docs/media/architecture.png" alt="faceframe architecture: Drive link or local folder, fetch, scan, extract, cluster, finalize, job folder, FastAPI server, web app and static export" width="460"></p>

<sub>Source: <a href="docs/media/architecture.dot"><code>docs/media/architecture.dot</code></a> (regenerate with <code>dot -Tpng -Gdpi=130 docs/media/architecture.dot -o docs/media/architecture.png</code>).</sub>

| Layer | Choice | Why |
| --- | --- | --- |
| Face model | InsightFace `buffalo_l` (SCRFD + ArcFace) | Strong accuracy, runs offline on ONNX Runtime |
| Acceleration | CUDA, then CoreML (Apple Neural Engine), then CPU | Picked at runtime, no config |
| Grouping | HDBSCAN plus guards against splitting one person | Look-alikes and pose changes are the real failure mode |
| Server | FastAPI, subprocess per job, streaming ZIP | A crashed job can't take the app down, and big zips don't sit in memory |
| Progress | JSONL events per job, streamed over SSE | Live stages, ETA and logs, and the log survives restarts |
| Storage | Plain files under `~/.faceframe` | No database to run, jobs are easy to inspect and delete |
| Frontend | Vanilla JS, no build step | Contributors can edit and reload |

The data flow in detail is in [How it works](docs/how-it-works.md).

## Where your data goes

Nowhere. Photos, thumbnails, face embeddings and galleries live in `~/.faceframe` (set `FACEFRAME_HOME` to change it). The server binds to `127.0.0.1` only. The only network calls are the one-time model download and, for Drive sources, the download from Google. Face embeddings are biometric data: if you publish a gallery of other people, tell them first. See [SECURITY.md](SECURITY.md).

## Command line

```text
faceframe [--host 127.0.0.1] [--port 8000] [--no-open]
```

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `FACEFRAME_HOME` | `~/.faceframe` | Where jobs, logs and settings are stored |
| `GOOGLE_API_KEY` | none | Optional. Use the Drive API instead of the no-key path |

## Documentation

- [How it works](docs/how-it-works.md): pipeline, clustering and why people don't get split
- [Deploying a gallery](docs/deploy.md): Cloudflare Pages, Netlify, Vercel, or any static host
- [HTTP API](docs/api.md): everything the UI calls
- [FAQ](docs/faq.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Changelog](CHANGELOG.md)

## Limitations

- The static export has no selfie search, and videos show a poster frame (the originals are not bundled).
- A static export contains resized copies of every photo, so it can be large. Use per-person export to keep sites small, or, for Google Drive galleries, **Link to Drive** mode, which links to and renders the files from Drive instead of copying them (the folder must stay shared).
- Faces that are tiny, blurred, or turned away may land in **Unsorted**. They can still be found by browsing.
- Face recognition is not perfect. Review the duplicates panel after a big run.

## Compared with other tools

| | faceframe | Google Photos | digiKam |
| --- | --- | --- | --- |
| Photos stay on your machine | Yes | No (uploaded) | Yes |
| Input | Folder or public Drive link | Your Google library | Local library |
| Hand one person a private gallery | Static site per person | Share album | No built-in web export |
| Scope | One job, small and scriptable | Cloud photo service | Full photo manager |

faceframe is not a replacement for a photo manager. It turns a pile of event photos into a face-sorted gallery you can share.

## Creator

Built by [Manish](https://github.com/manish-9245). If it saved you an afternoon, a star on the repo is the best thank-you.

## License

[MIT](LICENSE)
