// faceframe.buildwithmanish.com/download/model: the face model (buffalo_l.zip, about 280 MB) streamed through Cloudflare.
// Used by the app when GitHub's download host is unreachable from the user's network.
const SRC = "https://github.com/deepinsight/insightface/releases/download/model-zoo/buffalo_l.zip";

export async function onRequest({ request }) {
  const headers = new Headers();
  const range = request.headers.get("range");
  if (range) headers.set("range", range);
  const r = await fetch(SRC, { method: request.method, headers, redirect: "follow" });
  if (!r.ok && r.status !== 206 && r.status !== 416) return new Response("Model download unavailable", { status: 502 });
  const out = new Headers();
  for (const h of ["content-length", "content-range", "etag", "last-modified"]) if (r.headers.has(h)) out.set(h, r.headers.get(h));
  out.set("content-type", "application/zip");
  out.set("accept-ranges", "bytes");
  out.set("cache-control", "public, max-age=86400");
  return new Response(r.body, { status: r.status, headers: out });
}
