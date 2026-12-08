# GitHub sign-in for /admin

A tiny OAuth helper so the blog control panel (quantamly.com/admin, Sveltia CMS) can show
"Sign in with GitHub" instead of asking for a token. Deployed as its own Vercel project with
**Root Directory = `cms-auth`**; Vercel skips rebuilding it unless this folder changes.

- `/auth` → redirects to GitHub's consent page (scope `public_repo`; the site repo is public)
- `/callback` → swaps GitHub's code for a token and passes it to the /admin window (only to quantamly.com)

Vercel environment variables:
- `OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET` — from the GitHub OAuth App (callback URL `https://<this-project>.vercel.app/callback`)
- optional `ALLOWED_ORIGINS` (default `https://quantamly.com,https://www.quantamly.com`), `OAUTH_SCOPE`
