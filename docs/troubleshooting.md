# Troubleshooting

**`pip install` fails building insightface.** It compiles a small C extension. On macOS install the command line tools (`xcode-select --install`). On Debian/Ubuntu: `sudo apt install build-essential python3-dev`.

**The first run is slow to start.** The face model (about 300 MB) downloads once to `~/.insightface`.

**Videos produce no faces.** ffmpeg is bundled, so check the job's logs for `ffmpeg` warnings (a corrupt or unsupported file is skipped and listed there).

**macOS says the app "can't be opened because Apple cannot check it for malicious software".** Right-click faceframe in Applications, choose Open, then Open. This is needed once because the app is not notarized yet.

**Drive folder: "Cannot retrieve the public link".** The file is not shared publicly, or Google is rate limiting. Set the folder to *Anyone with the link*, retry later, or add a Google API key in `~/.faceframe/data/settings.json` (`{"google_api_key": "..."}`).

**One person appears as two groups.** Open **Possible duplicates**. If it is not listed, use **Merge into...** on one of them.

**Port 8000 is busy.** `faceframe --port 8001`.

**Browse does nothing.** The native picker is macOS only. Paste the path instead.

**Where are the logs?** In the app: open a job and use the log viewer (filter, export). On disk: `~/.faceframe/jobs/<id>/events.jsonl` and `~/.faceframe/logs/server.jsonl`.

**A Drive folder takes a long time at "fetch".** Face matching is quick; the wait is downloading. Folders with large videos (hundreds of MB each) are limited by your connection and Drive's throughput, and the ETA can only count files. Tick **Skip videos** under Options to use photos only, or download the folder yourself and use a local folder.
