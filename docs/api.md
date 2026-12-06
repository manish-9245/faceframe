# HTTP API

The UI is a thin client over this API. Interactive docs are at `/docs` when the app is running.

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/jobs` | Start a job. Body: `{source, name?, limit?, skip_videos?}` |
| `GET` | `/api/jobs` | List jobs |
| `GET` `PATCH` `DELETE` | `/api/jobs/{id}` | Status, rename (`{name}`), remove |
| `GET` | `/api/jobs/{id}/stream` | Live events (SSE) |
| `GET` | `/api/jobs/{id}/logs` | All events as JSON |
| `POST` | `/api/jobs/{id}/cancel` | Stop a running job |
| `POST` | `/api/pick` | Open the native folder picker (macOS) |
| `GET` | `/api/g/{id}` | Gallery index (people, media, suggestions) |
| `PATCH` | `/api/g/{id}/people/{pid}` | Rename a person |
| `POST` | `/api/g/{id}/merge` `dismiss` `hide` `undo` | Review actions |
| `POST` | `/api/g/{id}/match` | Selfie search (multipart `file`) |
| `GET` | `/zip/{id}?person=&ids=&kind=` | Streaming zip |
| `GET` | `/api/g/{id}/export?person=&split=&links=` | Static site bundle. `links=1` (Drive galleries only) links to the files on Drive instead of copying photos |
| `GET` | `/api/system` `/api/metrics` | CPU, memory, request latency |
