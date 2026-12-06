// faceframe.buildwithmanish.com/download/mac: streams the latest release's dmg through Cloudflare.
// Some networks can't reach GitHub's download host (release-assets.githubusercontent.com); they can reach this domain.
const SRC = "https://github.com/manish-9245/faceframe/releases/latest/download/faceframe-macos-arm64.dmg";

export async function onRequest({ request }) {
  const headers = new Headers();
  const range = request.headers.get("range");
  if (range) headers.set("range", range);
  const r = await fetch(SRC, { method: request.method, headers, redirect: "follow" });
  if (!r.ok) return Response.redirect("https://github.com/manish-9245/faceframe/releases/latest", 302);
  const out = new Headers();
  for (const h of ["content-length", "content-range", "etag", "last-modified"]) if (r.headers.has(h)) out.set(h, r.headers.get(h));
  out.set("content-type", "application/x-apple-diskimage");
  out.set("content-disposition", 'attachment; filename="faceframe-macos-arm64.dmg"');
  out.set("accept-ranges", "bytes");
  out.set("cache-control", "public, max-age=300");
  return new Response(r.body, { status: r.status, headers: out });
}
