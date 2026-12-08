// Step 2: GitHub sends the user back here with a code. Swap it for a token and hand the token
// to the /admin window that opened this popup (Decap/Sveltia "authorization:github:…" message).
const ALLOWED = (process.env.ALLOWED_ORIGINS || "https://quantamly.com,https://www.quantamly.com")
  .split(",").map((s) => s.trim()).filter(Boolean);

module.exports = async (req, res) => {
  const { code, state } = req.query || {};
  const saved = ((req.headers.cookie || "").match(/(?:^|;\s*)oauth_state=([a-f0-9]+)/) || [])[1];
  let msg;
  if (!code || !state || !saved || saved !== state) {
    msg = "authorization:github:error:" + JSON.stringify({ message: "Phiên đăng nhập không hợp lệ, vui lòng thử lại." });
  } else {
    try {
      const r = await fetch("https://github.com/login/oauth/access_token", {
        method: "POST",
        headers: { Accept: "application/json", "Content-Type": "application/json" },
        body: JSON.stringify({
          client_id: process.env.OAUTH_CLIENT_ID,
          client_secret: process.env.OAUTH_CLIENT_SECRET,
          code,
          redirect_uri: `https://${req.headers.host}/callback`,
        }),
      });
      const d = await r.json();
      msg = d.access_token
        ? "authorization:github:success:" + JSON.stringify({ token: d.access_token, provider: "github" })
        : "authorization:github:error:" + JSON.stringify({ message: d.error_description || d.error || "GitHub error" });
    } catch (e) {
      msg = "authorization:github:error:" + JSON.stringify({ message: "Không kết nối được GitHub." });
    }
  }
  const js = (v) => JSON.stringify(v).replace(/</g, "\\u003c");
  res.setHeader("Set-Cookie", "oauth_state=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax");
  res.setHeader("Content-Type", "text/html; charset=utf-8");
  res.setHeader("Cache-Control", "no-store");
  res.end(`<!doctype html><meta charset="utf-8"><title>Đăng nhập</title>
<p style="font:16px system-ui;margin:40px;text-align:center">Đang đăng nhập… cửa sổ này sẽ tự đóng.</p>
<script>
(function () {
  var allowed = ${js(ALLOWED)}, msg = ${js(msg)};
  function receive(e) {
    if (allowed.indexOf(e.origin) < 0) return;          // only ever hand the token to quantamly.com
    window.removeEventListener("message", receive);
    window.opener.postMessage(msg, e.origin);
    setTimeout(function () { window.close(); }, 400);
  }
  window.addEventListener("message", receive);
  if (window.opener) allowed.forEach(function (o) { window.opener.postMessage("authorizing:github", o); });
})();
</script>`);
};
