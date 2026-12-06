# Deploying a gallery

The app itself is local. What you share is a **static export**: plain HTML, JS and images with no server.

## Export

In a gallery:

- **Export site** downloads everyone in one site.
- **Export per person** downloads one zip with a standalone site per person (a good way to give each guest only their own photos).
- Open a person, then **Export <name>'s site** for just that person.

An export opens straight from disk (double-click `index.html`), or upload the folder to any static host. Or by URL: `/api/g/<job>/export`, `?person=<id>`, `?split=1`.

### Link to Drive instead of copying photos (Drive galleries only)

For a gallery built from a Google Drive folder, switch the header toggle from **Copy photos** to **Link to Drive** (or add `&links=1`). The exported site then holds only the index and face avatars (a few MB for thousands of photos). Thumbnails, full-size views and downloads load straight from Google Drive.

Trade-offs: the folder must stay shared as "anyone with the link"; Drive may throttle heavy traffic; videos play in Drive's embedded player; very large files can hit Drive's virus-scan page on download. Local-folder galleries always copy.

Unzip, and any static host will serve it. Test locally with `python3 -m http.server` inside the folder.

## Cloudflare Pages

```bash
npx wrangler pages deploy ./unzipped-site --project-name my-gallery
```

## Netlify / Vercel

```bash
npx netlify deploy --prod --dir ./unzipped-site
npx vercel deploy --prod ./unzipped-site
```

## Privacy of shared galleries

A static site is public to anyone with the URL. Pick an unguessable project name, add the host's access control if you need it (Cloudflare Access, Netlify password), and remember the gallery contains faces of real people.

## Size limits

An export holds a resized copy of every photo (about 0.3 MB each), so 1,000 photos is roughly 300 MB. Cloudflare Pages allows 20,000 files of up to 25 MB each; per-person exports stay well under that.
