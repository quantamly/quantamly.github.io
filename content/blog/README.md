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

- **Sign in:** "Sign In Using Access Token", with a GitHub fine-grained token for `quantamly/quantamly.github.io` that has *Contents: Read and write* (create it at github.com → Settings → Developer settings → Fine-grained tokens). The token stays in that browser.
- **Publish:** untick *Bản nháp* ("Draft") and save. New posts start as drafts.
- **Images** uploaded in the panel go to `img/blog/uploads/`.
- **After editing in the panel,** run `git pull` before working on this folder locally.
- **New category, tag or series:** add it in `build_blog.py`, then run `python3 tools/make_cms_config.py` to refresh `admin/config.yml`.

## Images from the weekly import

The scheduled Facebook import can't download images itself, so it queues them in `img/blog/_incoming.json` (format in `tools/fetch_images.py`). On the next push, the *Build blog* Action downloads each one to its `path` (JPEG, max 1600 px), writes cover credits into `img/blog/covers/SOURCES.json`, and empties the queue. Failed downloads stay queued with an `error` note.

Cover photos are tinted in the post's topic colour (one SVG duotone filter per category in `build_blog.py`); hovering shows the true colours.

## Build

```bash
python3 build_blog.py            # live build (drafts excluded) — commit this
python3 build_blog.py --drafts   # preview drafts locally — don't commit this output
```

The script regenerates `blog/`, `blog/feed.xml` and `sitemap.xml`. It also syncs the nav into every root page and refreshes the "Bài viết mới" strip on the home page. Never hand-edit `blog/`.

**Nav changes:** edit `NAV_ITEMS` in `build_blog.py` and rebuild, instead of editing the 6 pages by hand.

**New category or tag:** add it to `CATEGORIES` or `TAGS` in `build_blog.py`. To turn a tag (for example `nam-gioi`) into a category, add it to `CATEGORIES`, then move its posts into `content/blog/nam-gioi/`.
