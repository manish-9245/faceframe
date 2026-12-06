# FAQ

## What is faceframe?

faceframe is a free, open-source tool that sorts a folder of photos and videos by the people in them. You point it at a local folder or a public Google Drive link, and it builds a gallery grouped by face that you can browse, download by person, and export as a static website. It runs on your own computer.

## Does faceframe upload my photos anywhere?

No. Detection, face matching and gallery building all run locally, and the app listens on 127.0.0.1 only. The only network use is the one-time download of the face model (about 300 MB) and, if you use a Google Drive link, downloading those files from Google.

## Can it sort photos from Google Drive?

Yes. Paste a public Google Drive folder link (shared as Anyone with the link). No Google account sign-in or API key is needed. Files that Google refuses to serve publicly are skipped and listed in the job logs.

## What do I need to run it?

On a Mac, nothing: download the app. To run from the terminal, Python 3.10 or newer (ffmpeg is bundled). It is fastest on Apple Silicon Macs, where it uses the Neural Engine through CoreML. It also falls back to CUDA or plain CPU. Install with one command or run it with Docker.

## How fast is it?

On a 10-core Apple Silicon Mac it processed about 6 to 8 photos and video clips per second, so around a thousand files in two to three minutes, plus download time for Drive folders.

## How accurate is the face grouping?

faceframe uses InsightFace (SCRFD detection and ArcFace embeddings) and adds guards against splitting one person into two groups: a quality gate, best-match linkage, a same-photo veto, and a review list for near-matches. No face grouping is perfect, so you can merge, rename, hide and undo in the interface.

## Can I share only one person's photos?

Yes. Export a static website for one person, or one site per person in a single zip. Each is plain HTML and images that any static host can serve, such as Cloudflare Pages, Netlify or Vercel.

## Can I find myself with a selfie?

Yes. Upload a selfie or use the live camera to see every photo in the gallery that you appear in.

## Is faceframe free?

Yes. It is released under the MIT license, so you can use, change and share it freely.

## How is it different from Google Photos or digiKam?

Google Photos groups faces but needs your photos uploaded to Google. digiKam is a full desktop photo manager. faceframe is a small, local tool for one job: turn a folder or Drive link into a face-sorted gallery you can hand to other people as a static site.


## Can an export link to Google Drive instead of copying my photos?

Yes, for galleries built from a Google Drive folder. Choose "Link to Drive" next to the export buttons. The exported site is tiny and loads thumbnails, full-size images and downloads from Drive, so the folder has to stay shared with "anyone with the link". Galleries built from a local folder always copy the photos.

## Is there a Mac app?

Yes. [Download faceframe-macos-arm64.dmg](https://github.com/manish-9245/faceframe/releases/latest/download/faceframe-macos-arm64.dmg) for Apple Silicon Macs (macOS 12 or later), drag it to Applications, and open it. It runs in its own window and includes everything it needs.

## macOS says faceframe is from an unidentified developer. Is that safe?

The app is open source and not notarized by Apple yet, because notarization needs a paid developer account. The first time, right-click faceframe in Applications, choose **Open**, then click **Open**. You can read or build the code yourself from this repository. After the first launch it opens normally.
