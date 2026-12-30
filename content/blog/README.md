# Blog content

Each post is a Markdown file in `content/blog/<category>/<slug>.md`. The file name becomes the URL slug, for example `/blog/giac-ngu/vi-sao-nam-mai-van-khong-ngu-duoc/`.

The folder decides the category. There are 8: `adhd`, `giac-ngu`, `cang-thang`, `tram-cam`, `gia-dinh`, `quan-he`, `song-khoe`, `tham-van`.

## New post

```markdown
---
title: Tiêu đề bài viết
title_en: English title            # optional; shown with the EN toggle
date: 2026-12-02
summary: Một đến hai câu tóm tắt — dùng cho thẻ bài và mô tả SEO.
summary_en: One or two sentences.   # optional
tags: [nam-gioi, noi-lam-viec]     # nam-gioi, phu-nu, phu-huynh, noi-lam-viec, sinh-vien
source: facebook                   # facebook | original
series: start-stay-switch          # optional
series_order: 1
draft: true                        # remove when ready to publish
---

Đoạn mở bài…

## Tiêu đề mục

Nội dung, **in đậm**, *in nghiêng*, [liên kết](https://…), danh sách `-` hoặc `1.`, trích dẫn `>`.
```

For a piece published elsewhere (VOV World and so on), leave out the body and add `external: <url>` and `publisher: VOV World`. The card links out, and no page is generated.

## Control panel (quantamly.com/admin)

Posts can be written and edited in the browser at **https://quantamly.com/admin/**. Saving a post commits it straight to `main`. The *Build blog* GitHub Action (`.github/workflows/build-blog.yml`) then rebuilds `blog/` and the site redeploys, usually within 1–2 minutes.

- **Sign in:** click **Sign In with GitHub** and approve on GitHub (one time per browser). The GitHub sign-in runs through a small helper on Vercel, project `quantamly-cms-auth` (code in `cms-auth/`), using the GitHub OAuth App "quantamly.com – Quản lý bài viết". If the client secret is ever regenerated, paste the new one into that Vercel project as `OAUTH_CLIENT_SECRET` and redeploy. A fine-grained access token still works as a fallback.
- **Publish:** untick *Bản nháp* ("Draft") and save. New posts start as drafts.
- **Images** uploaded in the panel go to `img/blog/uploads/`.
- **After editing in the panel,** run `git pull` before working on this folder locally.
- **New category, tag or series:** add it in `build_blog.py`, then run `python3 tools/make_cms_config.py` to refresh `admin/config.yml`.

## Images from the weekly import

The scheduled Facebook import can't download images itself, so it queues them in `img/blog/_incoming.json` (format in `tools/fetch_images.py`). On the next push, the *Build blog* Action downloads each one to its `path` (JPEG, max 1600 px), writes cover credits into `img/blog/covers/SOURCES.json`, and empties the queue. Failed downloads stay queued with an `error` note.

Cover photos are tinted in the post's topic colour (one SVG duotone filter per category in `build_blog.py`); hovering shows the true colours.

## Comments (Waline)

Readers can leave a comment (name + text, no login) under every post. The comments are stored by **Waline**, which runs on your own Vercel account, and nothing shows until you approve it. Comments stay switched off until `COMMENTS_SERVER` in `build_blog.py` holds the server address.

**One-time setup (about 15 minutes):**
1. Sign in at vercel.com with your GitHub account. Open the Waline template: https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2Fwalinejs%2Fwaline%2Ftree%2Fmain%2Fexample. Name the project (e.g. `quantamly-comments`) and click **Create**.
2. In the project: **Storage → Create Database → Neon** (free). When it's ready, open Neon's **SQL Editor**, paste the contents of https://github.com/walinejs/waline/blob/main/assets/waline.pgsql and click **Run**.
3. In **Settings → Environment Variables**, add:
   - `COMMENT_AUDIT` = `true` (every comment waits for your approval)
   - `SECURE_DOMAINS` = `quantamly.com,comments.quantamly.com`
   - `SITE_NAME` = `ThS. Vũ Anh Quân`
   - `SITE_URL` = `https://quantamly.com`
   - `DISABLE_USERAGENT` = `true`
   - `DISABLE_REGION` = `true`
   - `SERVER_URL` = `https://comments.quantamly.com`
4. **Settings → Domains:** add `comments.quantamly.com`. At your domain registrar, add a `CNAME` record `comments` → `cname.vercel-dns.com`.
5. **Deployments → Redeploy.** Then open https://comments.quantamly.com/ui/register and create your account right away. **The first account becomes the admin.**
6. Set `COMMENTS_SERVER = "https://comments.quantamly.com"` in `build_blog.py`, rebuild and push.

**Approving comments:** https://comments.quantamly.com/ui (log in with the admin account) lists new comments. Approve, reply or delete them there.

**Setup:** the server is the Vercel project `quantamly-comments` (Neon database `quantamly-comments-db`, Singapore). It is served at `https://comments.quantamly.com` through a GoDaddy CNAME `comments` → `7e57e230650a6383.vercel-dns-017.com`; `quantamly-comments.vercel.app` also still works.

## Weekly email (MailerLite)

A sign-up box sits under every post, before the comments. It stays switched off, along with the privacy page (`/blog/quyen-rieng-tu/`), until `SIGNUP_ACTION` in `build_blog.py` holds the MailerLite form's address.

**One-time setup:**
1. Create a MailerLite account. In its settings, add and verify the domain `quantamly.com` with the DNS records MailerLite shows (added at GoDaddy). The domain has no mailbox, so set the reply-to address to one you read.
2. Create an **embedded form** that asks for the email only, and turn on **double opt-in** for it.
3. From the form's HTML code, copy the `action="https://assets.mailerlite.com/jsonp/…/subscribe"` address into `SIGNUP_ACTION`, rebuild and push.
4. Sign up with your own address, confirm it, and check that you appear in the MailerLite list.

**Every week:** duplicate last week’s MailerLite campaign, update it and send. Letter drafts live in `newsletter/`, which stays out of this public repo. The free plan (as of December 2026) allows 250 subscribers and 2,500 emails a month.

**Sign-up page for sharing by hand (Zalo, Facebook):** `/blog/dang-ky/`. Keep its wording neutral: it must never suggest that a reader is a client.

**Preview the box locally:** `python3 build_blog.py --signup=http://localhost:8000/x` (don't commit this output).

## Build

```bash
python3 build_blog.py            # live build (drafts excluded) — commit this
python3 build_blog.py --drafts   # preview drafts locally — don't commit this output
```

The script regenerates `blog/`, `blog/feed.xml` and `sitemap.xml`. It also syncs the nav into every root page and refreshes the "Bài viết mới" strip on the home page. Never hand-edit `blog/`.

**Nav changes:** edit `NAV_ITEMS` in `build_blog.py` and rebuild, instead of editing the 6 pages by hand.

**New category or tag:** add it to `CATEGORIES` or `TAGS` in `build_blog.py`. To turn a tag (for example `nam-gioi`) into a category, add it to `CATEGORIES`, then move its posts into `content/blog/nam-gioi/`.
