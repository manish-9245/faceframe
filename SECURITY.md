# Security and privacy

## Reporting a vulnerability

Please do **not** open a public issue. Use [private vulnerability reporting](https://github.com/manish-9245/faceframe/security/advisories/new). Expect a first reply within a few days.

## Threat model

faceframe is a local app for one user. By default it listens on `127.0.0.1` only and has no authentication. **Do not expose it to a network** (`--host 0.0.0.0`, port forwarding, a tunnel) without putting authentication in front of it: it can read any folder the user account can read and can download or delete jobs.

## Privacy

- Photos, thumbnails and face embeddings stay in `FACEFRAME_HOME` (default `~/.faceframe`).
- Network access: the one-time model download, and Google Drive when you use a Drive link.
- Face embeddings are biometric data. A static export includes resized photos but not embeddings.
- Gallery exports are public to anyone with the link once hosted. Get consent from the people in them.
- The optional Google API key is stored in `data/settings.json` with mode 600.
