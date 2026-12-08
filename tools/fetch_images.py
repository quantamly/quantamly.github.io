#!/usr/bin/env python3
"""Download images queued in img/blog/_incoming.json (run by the "Build blog" GitHub Action).

Claude's scheduled import can find photos but can't download them from its own workspace,
so it queues them here and GitHub's runner fetches them:

    [
      {"path": "img/blog/covers/<slug>.jpg", "url": "https://images.pexels.com/...",
       "credit": {"title": "...", "creator": "...", "license": "pexels",
                  "source": "pexels", "foreign_landing_url": "https://www.pexels.com/photo/..."}},
      {"path": "img/blog/fb/<slug>-1.jpg", "url": "https://scontent...fbcdn.net/..."}
    ]

Each image is saved as a JPEG (max 1600 px wide, quality 82). A cover's credit is written to
img/blog/covers/SOURCES.json under its slug. Entries that fail stay in the queue with an
"error" note so the next run can see them; successful ones are removed.

    python3 tools/fetch_images.py
"""
import io, json, sys, urllib.request
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "img" / "blog" / "_incoming.json"
SOURCES = ROOT / "img" / "blog" / "covers" / "SOURCES.json"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
MAX_W = 1600


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "image/*,*/*;q=0.8"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def save_jpeg(data, dst):
    im = Image.open(io.BytesIO(data))
    im.load()
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    if im.width > MAX_W:
        im = im.resize((MAX_W, round(im.height * MAX_W / im.width)), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "JPEG", quality=82, optimize=True, progressive=True)
    return im.size


def main():
    if not QUEUE.exists():
        return
    queue = json.loads(QUEUE.read_text() or "[]")
    if not queue:
        return
    sources = json.loads(SOURCES.read_text()) if SOURCES.exists() else {}
    left = []
    for item in queue:
        rel = item.get("path", "")
        dst = (ROOT / rel).resolve()
        ok_dir = (ROOT / "img" / "blog").resolve()
        if not rel.lower().endswith((".jpg", ".jpeg")) or ok_dir not in dst.parents:
            left.append({**item, "error": "path must be a .jpg under img/blog/"})
            continue
        try:
            w, h = save_jpeg(fetch(item["url"]), dst)
            print(f"✓ {rel} ({w}×{h})")
            if item.get("credit") and dst.parent == SOURCES.parent.resolve():
                sources[dst.stem] = item["credit"]
        except Exception as e:  # keep it queued with the reason
            print(f"✗ {rel}: {e}", file=sys.stderr)
            left.append({**item, "error": str(e)[:200]})
    SOURCES.write_text(json.dumps(dict(sorted(sources.items())), ensure_ascii=False, indent=1))
    QUEUE.write_text(json.dumps(left, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
