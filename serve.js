// Zero-dependency local server for the VVON static site.
// Mirrors production behaviour: clean URLs (/services -> services/index.html),
// the /blank -> /blog 301 redirect, and the custom 404 page.
const http = require("http");
const fs = require("fs");
const path = require("path");

// Optional first argument serves another folder, e.g. `node serve.js dist` to
// preview the exact files Vercel deploys.
const ROOT = path.resolve(__dirname, process.argv[2] || ".");
const PORT = Number(process.env.PORT) || 3000;
const TYPES = {
  ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
  ".json": "application/json", ".svg": "image/svg+xml", ".webp": "image/webp", ".png": "image/png",
  ".jpg": "image/jpeg", ".xml": "application/xml", ".txt": "text/plain; charset=utf-8", ".ico": "image/x-icon"
};
const REDIRECTS = { "/blank": "/blog" };
const BLOCKED = /^\/(_source-images|content|node_modules)(\/|$)|\.py$/;

function send(res, status, file) {
  res.writeHead(status, { "Content-Type": TYPES[path.extname(file)] || "application/octet-stream" });
  fs.createReadStream(file).pipe(res);
}

http.createServer((req, res) => {
  let url;
  try { url = decodeURIComponent(new URL(req.url, "http://localhost").pathname); }
  catch { res.writeHead(400); return res.end("Bad request"); }

  const clean = url.replace(/\/+$/, "") || "/";
  if (REDIRECTS[clean]) { res.writeHead(301, { Location: REDIRECTS[clean] }); return res.end(); }

  const target = path.normalize(path.join(ROOT, url));
  if (!target.startsWith(ROOT) || BLOCKED.test(url)) return send(res, 404, path.join(ROOT, "404.html"));

  for (const candidate of [target, path.join(target, "index.html"), target + ".html"]) {
    try {
      if (fs.statSync(candidate).isFile()) return send(res, 200, candidate);
    } catch { /* try next */ }
  }
  send(res, 404, path.join(ROOT, "404.html"));
}).listen(PORT, () => {
  console.log(`\n  VVON site running at http://localhost:${PORT}\n  Press Ctrl+C to stop.\n`);
});
