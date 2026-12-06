# Troubleshooting

**`pip install` fails building insightface.** It compiles a small C extension. On macOS install the command line tools (`xcode-select --install`). On Debian/Ubuntu: `sudo apt install build-essential python3-dev`.

**The first run is slow to start.** The face model (about 300 MB) downloads once to `~/.insightface`.

**Videos produce no faces.** Install `ffmpeg` (`brew install ffmpeg`). Check the job's logs for `ffmpeg` warnings.

**Drive folder: "Cannot retrieve the public link".** The file is not shared publicly, or Google is rate limiting. Set the folder to *Anyone with the link*, retry later, or add a Google API key in `~/.faceframe/data/settings.json` (`{"google_api_key": "..."}`).

**One person appears as two groups.** Open **Possible duplicates**. If it is not listed, use **Merge into...** on one of them.

**Port 8000 is busy.** `faceframe --port 8001`.

**Browse does nothing.** The native picker is macOS only. Paste the path instead.

**Where are the logs?** In the app: open a job and use the log viewer (filter, export). On disk: `~/.faceframe/jobs/<id>/events.jsonl` and `~/.faceframe/logs/server.jsonl`.
