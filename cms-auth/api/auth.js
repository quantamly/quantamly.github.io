// Step 1 of "Sign in with GitHub" for /admin (Sveltia CMS): send the browser to GitHub's consent page.
const crypto = require("crypto");

module.exports = (req, res) => {
  const clientId = process.env.OAUTH_CLIENT_ID;
  if (!clientId) return res.status(500).send("OAUTH_CLIENT_ID is not set");
  const state = crypto.randomBytes(16).toString("hex");           // ties the callback to this browser
  res.setHeader("Set-Cookie", `oauth_state=${state}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=600`);
  const url = new URL("https://github.com/login/oauth/authorize");
  url.searchParams.set("client_id", clientId);
  url.searchParams.set("redirect_uri", `https://${req.headers.host}/callback`);
  url.searchParams.set("scope", process.env.OAUTH_SCOPE || "public_repo"); // the site repo is public
  url.searchParams.set("state", state);
  res.writeHead(302, { Location: url.toString() });
  res.end();
};
