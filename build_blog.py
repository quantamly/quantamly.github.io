#!/usr/bin/env python3
"""Static blog generator for quantamly.com — no dependencies.

    python3 build_blog.py            # build the live site (drafts excluded)
    python3 build_blog.py --drafts   # local preview incl. drafts (DON'T commit this output)

Reads   content/blog/<category>/<slug>.md   (frontmatter + Markdown)
Writes  blog/**  (fully regenerated — never hand-edit), blog/feed.xml, sitemap.xml
Syncs   the <nav class="nav-links"> block into every root *.html page, and the
        <!-- BLOG:LATEST --> strip on index.html.

Frontmatter keys
  title*, date* (YYYY-MM-DD), summary*        title_en, summary_en   (EN toggle; falls back to VI)
  tags: [nam-gioi, phu-nu, ...]                source: facebook | vov | original
  external: <url>  + publisher: VOV World      → card links out, no page is generated
  series: <key> + series_order: <n>            draft: true      cover: /img/blog/x.jpg (infographic posts)
  photo: /img/blog/covers/<slug>.jpg  (hub cover photo; sources in img/blog/covers/SOURCES.json)
"""
import html, json, math, re, shutil, sys, unicodedata
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content" / "blog"
OUT = ROOT / "blog"
SITE = "https://quantamly.com"
DRAFTS = "--drafts" in sys.argv
# Comments (Waline, self-hosted on Vercel — see content/blog/README.md). Empty = comments off.
COMMENTS_SERVER = "https://comments.quantamly.com"
for _a in sys.argv:                      # local preview of the form: --comments=https://…
    if _a.startswith("--comments="): COMMENTS_SERVER = _a.split("=", 1)[1]
# Weekly email sign-up (MailerLite, see content/blog/README.md): the form's action URL, e.g.
# https://assets.mailerlite.com/jsonp/<account>/forms/<form>/subscribe. Empty = sign-up box and privacy page off.
SIGNUP_ACTION = "https://assets.mailerlite.com/jsonp/2894178/forms/208250176042698055/subscribe"
for _a in sys.argv:                      # local preview of the box: --signup=http://…
    if _a.startswith("--signup="): SIGNUP_ACTION = _a.split("=", 1)[1]
PRIVACY_URL = "/blog/quyen-rieng-tu/"
SIGNUP_URL = "/blog/dang-ky/"

# ----------------------------------------------------------------- taxonomy
# Order = display order. Promote a tag to a category by adding it here and
# moving its posts into content/blog/<slug>/ (see blog_plan.md §6).
CATEGORIES = {
    "adhd":       dict(vi="ADHD & Chú ý", en="ADHD & Attention", color="#2E6A4C",
                       intro_vi="Hiểu đúng về ADHD ở trẻ em và người lớn: vì sao biết việc mà không bắt đầu nổi, cách khởi động – giữ nhịp – chuyển việc (Start – Stay – Switch), và cách thiết kế môi trường để não làm việc thuận hơn.",
                       intro_en="Understanding ADHD in children and adults: why knowing what to do isn't enough, how to Start – Stay – Switch, and how to shape your environment so your brain can work with you."),
    "giac-ngu":   dict(vi="Giấc ngủ", en="Sleep", color="#574C86",
                       intro_vi="Cơ chế của giấc ngủ, vì sao ta mất ngủ, và những thay đổi nhỏ có cơ sở khoa học — từ vệ sinh giấc ngủ đến liệu pháp nhận thức hành vi cho mất ngủ (CBT-I).",
                       intro_en="How sleep works, why we lose it, and small evidence-based changes — from sleep hygiene to cognitive behavioral therapy for insomnia (CBT-I)."),
    "cang-thang": dict(vi="Căng thẳng & Cảm xúc", en="Stress & Emotions", color="#B07D2B",
                       intro_vi="Căng thẳng, kiệt sức, và những bẫy tư duy khiến cảm xúc cuốn ta đi — cùng các kỹ năng điều hòa dựa trên CBT và ACT.",
                       intro_en="Stress, burnout, and the thinking traps that sweep our emotions along — with regulation skills drawn from CBT and ACT."),
    "tram-cam":   dict(vi="Trầm cảm & Phục hồi", en="Depression & Recovery", color="#345F86",
                       intro_vi="Nhận biết trầm cảm ở bản thân và người bên cạnh, con đường phục hồi, và Kích hoạt Hành vi (Behavioral Activation) — liệu pháp Quân triển khai tại Dự án Đẹp.",
                       intro_en="Recognising depression in yourself and others, the road to recovery, and Behavioral Activation — the therapy Mr. Quan implemented through the DEP Project."),
    "gia-dinh":   dict(vi="Gia đình & Con cái", en="Family & Parenting", color="#A85A44",
                       intro_vi="Thấu hiểu để đồng hành cùng con: lắng nghe, kỷ luật không la mắng, các giai đoạn chuyển cấp, và sức khỏe tinh thần của cả gia đình.",
                       intro_en="Understanding your child to walk alongside them: listening, discipline without yelling, school transitions, and the whole family's mental health."),
    "quan-he":    dict(vi="Các mối quan hệ", en="Relationships", color="#8E4F63",
                       intro_vi="Tình yêu, hôn nhân, tình bạn — và những điều ta khó nói ra trong các mối quan hệ gần gũi nhất.",
                       intro_en="Love, marriage, friendship — and the things that are hardest to say in our closest relationships."),
    "song-khoe":  dict(vi="Sống khỏe", en="Wellness & Habits", color="#5E7A3A",
                       intro_vi="Thói quen, sự tập trung, vận động và dinh dưỡng — những nền tảng nhỏ hằng ngày cho sức khỏe tinh thần.",
                       intro_en="Habits, focus, movement and nutrition — the small daily foundations of mental health."),
    "tham-van":   dict(vi="Hiểu về Tham vấn", en="Understanding Therapy", color="#2F4C68",
                       intro_vi="Tham vấn tâm lý là gì, buổi đầu tiên diễn ra thế nào, và làm sao để biết người hỗ trợ trước mặt bạn có đủ chuyên môn.",
                       intro_en="What counseling is, what happens in a first session, and how to tell whether the person helping you is properly qualified."),
}
TAGS = {
    "nam-gioi":    ("Nam giới", "Men"),
    "phu-nu":      ("Phụ nữ", "Women"),
    "phu-huynh":   ("Phụ huynh", "Parents"),
    "noi-lam-viec":("Nơi làm việc", "Workplace"),
    "sinh-vien":   ("Sinh viên", "Students"),
}
SERIES = {
    "start-stay-switch": ("Start – Stay – Switch", "Start – Stay – Switch"),
}
# Static pages for sitemap.xml: (path, priority)
STATIC_PAGES = [("", "1.0"), ("about.html", "0.8"), ("approach.html", "0.8"), ("services.html", "0.8"),
                ("testimonials.html", "0.7"), ("press.html", "0.7")]
STATIC_LASTMOD = "2026-10-01"

# ----------------------------------------------------------------- helpers
esc = lambda s: html.escape(str(s), quote=True)

def bi(tag, vi, en=None, cls="", extra=""):
    """Element with data-vi / data-en, rendered in VI by default (app.js swaps)."""
    en = vi if en is None else en
    c = f' class="{cls}"' if cls else ""
    return f'<{tag}{c}{extra} data-vi="{esc(vi)}" data-en="{esc(en)}">{html.escape(vi, quote=False)}</{tag}>'

def slugify(s):
    s = s.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def fmt_date(d, month_only=False):
    if month_only:
        return d.strftime("%m/%Y"), d.strftime("%b %Y")
    return d.strftime("%d/%m/%Y"), d.strftime("%b %-d, %Y")

# ----------------------------------------------------------------- frontmatter + markdown
_ESC = {"n": "\n", "t": "\t", '"': '"', "\\": "\\", "/": "/", "0": "\0", " ": " "}

def _unquote(s):
    """Unquote a YAML scalar written as "…" or '…' (possibly folded over several lines already joined)."""
    q, s = s[0], s[1:-1]
    if q == "'":
        return s.replace("''", "'")
    def esc(m):
        c = m.group(1)
        if c[0] in "uUx": return chr(int(c[1:], 16))
        return _ESC.get(c, c)
    return re.sub(r'\\(u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|x[0-9a-fA-F]{2}|.)', esc, s)

def _closed(s):
    """True if s is a complete quoted scalar (the closing quote isn't escaped)."""
    if len(s) < 2 or s[-1] != s[0]: return False
    if s[0] == "'": return (len(s[1:]) - len(s[1:].rstrip("'"))) % 2 == 1   # '' is an escaped quote
    tail = s[1:-1]; bs = len(tail) - len(tail.rstrip("\\"))
    return bs % 2 == 0

def _scalar(v):
    v = v.strip()
    if not v: return ""
    if v[0] in "\"'": return _unquote(v)
    if v.startswith("[") and v.endswith("]"):
        return [_scalar(x) for x in v[1:-1].split(",") if x.strip()]
    v = re.sub(r"\s+#.*$", "", v)                       # trailing comment
    if v.lower() in ("true", "false"): return v.lower() == "true"
    if v in ("~", "null"): return ""
    return v

def _fold(lines):
    """YAML folding: single newlines become spaces, blank lines become newlines."""
    out, buf = [], []
    for l in lines:
        if l.strip(): buf.append(l.strip())
        else: out.append(" ".join(buf)); buf = []
    out.append(" ".join(buf))
    return "\n".join(x for x in out if x)

def parse_frontmatter(text):
    """Read the YAML frontmatter this blog uses — written by hand or by the /admin CMS.

    Handles key: value, quoted values (also spread over several lines), [a, b] and
    block lists (- a), folded/literal blocks (>-, |), comments and booleans.
    Dates and numbers stay strings. No dependencies (no PyYAML needed)."""
    text = text.lstrip("﻿").replace("\r\n", "\n")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m:
        raise ValueError("missing frontmatter")
    lines, meta, i = m.group(1).split("\n"), {}, 0
    while i < len(lines):
        line = lines[i]; i += 1
        km = re.match(r"^([A-Za-z_][\w-]*)\s*:(?:\s+(.*)|\s*)$", line)
        if not km:
            continue                                       # blank, comment or stray line
        k, v = km.group(1), (km.group(2) or "").strip()
        block = []                                         # following indented / list lines
        while i < len(lines) and (lines[i].startswith((" ", "\t", "- ")) or lines[i].strip() in ("", "-")):
            if not lines[i].strip() and (i + 1 >= len(lines) or not lines[i + 1].startswith((" ", "\t"))):
                break
            block.append(lines[i]); i += 1
        if v[:1] in ("|", ">"):                            # block scalar
            ind = min((len(l) - len(l.lstrip()) for l in block if l.strip()), default=0)
            body = [l[ind:] for l in block]
            meta[k] = ("\n".join(body) if v[0] == "|" else _fold(body)).strip("\n")
        elif not v and any(l.lstrip().startswith("-") for l in block):
            meta[k] = [_scalar(l.lstrip()[1:]) for l in block if l.lstrip().startswith("-") and l.lstrip()[1:].strip()]
        elif v[:1] in "\"'" and v and not _closed(v):    # quoted scalar folded over lines
            meta[k] = _unquote(_fold([v] + block))
        elif block and not v.startswith("["):              # plain scalar folded over lines
            meta[k] = _scalar(_fold([v] + block))
        else:
            meta[k] = _scalar(v)
    return meta, m.group(2)

def md_inline(s):
    # Backslash escapes (the /admin editor writes \* \_ \[ …): park them so they aren't read as markup
    esc = []
    def park(m):
        esc.append(html.escape(m.group(1), quote=False)); return f"\x00{len(esc) - 1}\x00"
    s = re.sub(r"\\([\\`*_{}\[\]()#+\-.!>~|])", park, s.rstrip("\\"))
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+&quot;[^)]*&quot;|\s+"[^)]*")?\)', r'<img src="\2" alt="\1" loading="lazy">', s)
    def link(m):
        url = m.group(2)
        ext = url.startswith("http") and not url.startswith(SITE)
        attrs = ' target="_blank" rel="noopener noreferrer"' if ext else ""
        return f'<a href="{url}"{attrs}>{m.group(1)}</a>'
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", s)
    s = re.sub(r"(?<!\w)__(?!\s)(.+?)(?<!\s)__(?!\w)", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![_\w])_(?!\s)(.+?)(?<!\s)_(?!\w)", r"<em>\1</em>", s)
    return re.sub(r"\x00(\d+)\x00", lambda m: esc[int(m.group(1))], s)

def md_to_html(text):
    """Small Markdown subset: ## / ### headings, paragraphs, - and 1. lists,
    > quotes, --- rules, **bold**, *italic*, `code`, [links](), ![images]()."""
    out, para, lst, quote, toc = [], [], None, [], []
    def flush():
        nonlocal lst
        if para:
            out.append("<p>" + md_inline(" ".join(para)) + "</p>"); para.clear()
        if lst:
            tag, items = lst
            out.append(f"<{tag}>" + "".join(f"<li>{md_inline(i)}</li>" for i in items) + f"</{tag}>"); lst = None
        if quote:
            out.append("<blockquote><p>" + md_inline(" ".join(quote)) + "</p></blockquote>"); quote.clear()
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            flush(); continue
        h = re.match(r"^(#{1,3})\s+(.*)$", line)
        ul = re.match(r"^\s*[-*]\s+(.*)$", line)
        ol = re.match(r"^\s*\d+[.)]\s+(.*)$", line)
        if h:
            flush()
            level = max(2, len(h.group(1)))
            hid = slugify(h.group(2))
            if level == 2: toc.append((hid, h.group(2)))
            out.append(f'<h{level} id="{hid}">{md_inline(h.group(2))}</h{level}>')
        elif re.match(r"^-{3,}$", line.strip()):
            flush(); out.append("<hr>")
        elif line.startswith(">"):
            if para or lst: flush()
            quote.append(line.lstrip("> ").strip())
        elif ul or ol:
            tag = "ul" if ul else "ol"
            if para or quote: flush()
            if lst and lst[0] != tag: flush()
            if not lst: lst = (tag, [])
            lst[1].append((ul or ol).group(1))
        elif lst and raw.startswith(("  ", "\t")):
            lst[1][-1] += " " + line.strip()          # list-item continuation
        else:
            if lst or quote: flush()
            para.append(line.strip())
    flush()
    return "\n".join(out), toc

# ----------------------------------------------------------------- load posts
def load_posts():
    posts = []
    for f in sorted(CONTENT.glob("*/*.md")):
        cat = f.parent.name
        if cat not in CATEGORIES:
            sys.exit(f"✗ {f.relative_to(ROOT)}: unknown category folder '{cat}'")
        meta, body = parse_frontmatter(f.read_text(encoding="utf-8"))
        for k in ("title", "date", "summary"):
            if not meta.get(k):
                sys.exit(f"✗ {f.relative_to(ROOT)}: missing '{k}'")
        if meta.get("draft") and not DRAFTS:
            continue
        tags = meta.get("tags") or []
        if isinstance(tags, str): tags = [tags]
        for t in tags:
            if t not in TAGS:
                sys.exit(f"✗ {f.relative_to(ROOT)}: unknown tag '{t}' (add it to TAGS)")
        p = dict(meta)
        p.update(slug=f.stem, cat=cat, tags=tags, src=f,
                 date=datetime.strptime(str(meta["date"])[:10], "%Y-%m-%d").date(),
                 external=meta.get("external") or None, draft=bool(meta.get("draft")))
        p["title_en"] = meta.get("title_en") or meta["title"]
        p["summary_en"] = meta.get("summary_en") or meta["summary"]
        if p["external"]:
            p["url"] = p["external"]
        else:
            p["url"] = f"/blog/{cat}/{p['slug']}/"
            p["html"], p["toc"] = md_to_html(body)
            p["html_en"] = md_to_html(meta["body_en"])[0] if meta.get("body_en") else ""
            words = len(re.findall(r"\w+", body))
            p["minutes"] = max(1, math.ceil(words / 220))
        posts.append(p)
    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts

# ----------------------------------------------------------------- shared chrome
MARK = '<svg class="mark" viewBox="0 0 61 55" aria-hidden="true"><path class="m1" d="M48.05,30.11c0,13.27-10.75,24.03-24.02,24.03S0,43.38,0,30.11,10.75,6.09,24.03,6.09c3.17,0,6.2.61,8.97,1.73-5.75,10.8,3.44,23.31,15.03,21.57,0,.24.01.49.01.73Z"/><path class="m2" d="M60.8,14.76c0,7.48-5.55,13.65-12.76,14.63-.29-9.78-6.42-18.1-15.03-21.57,2.48-4.65,7.39-7.82,13.03-7.82,8.16,0,14.77,6.61,14.77,14.76Z"/></svg>'

NAV_ITEMS = [("about.html", "Giới thiệu", "About"), ("approach.html", "Phương pháp", "My Approach"),
             ("services.html", "Dịch vụ", "Services"), ("testimonials.html", "Cảm nhận", "Testimonials"),
             ("blog/", "Bài viết", "Articles"), ("press.html", "Truyền thông", "Press")]

def nav_html(p, active):
    """p = link prefix ('' for root pages, '/' for blog pages)."""
    lines = ['<nav class="nav-links" id="navLinks">']
    for href, vi, en in NAV_ITEMS:
        on = ' class="active" aria-current="page"' if href == active else ""
        a = f'<a href="{p}{href}"{on} data-vi="{vi}" data-en="{en}">{vi}</a>'
        lines.append("      " + a)
    lines.append(f'      <a href="{p}index.html#contact" class="mob-contact" data-vi="Liên hệ" data-en="Contact me">Liên hệ</a>')
    lines.append("    </nav>")
    return "\n".join(lines)

PRIVACY_LINK = f'\n    <a href="{PRIVACY_URL}" data-vi="Quyền riêng tư" data-en="Privacy">Quyền riêng tư</a>' if SIGNUP_ACTION else ""

def page(title, desc, path, body, og_type="website", extra_head="", og_image=None, noindex=False):
    url = SITE + path
    img = og_image or f"{SITE}/og-cover.jpg"
    robots = '<meta name="robots" content="noindex" />\n' if noindex else ""
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}" />
{robots}<link rel="canonical" href="{url}" />
<meta property="og:type" content="{og_type}" />
<meta property="og:site_name" content="ThS. Vũ Anh Quân" />
<meta property="og:locale" content="vi_VN" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(desc)}" />
<meta property="og:url" content="{url}" />
<meta property="og:image" content="{img}" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:image" content="{img}" />
<meta name="twitter:title" content="{esc(title)}" />
<meta name="twitter:description" content="{esc(desc)}" />
<link rel="alternate" type="application/rss+xml" title="Bài viết · ThS. Vũ Anh Quân" href="/blog/feed.xml" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400;1,500&family=Platypi:ital,wght@0,400;0,500;0,600;0,700;1,400;1,500;1,600;1,700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet" />
<link rel="stylesheet" href="/style.css" />
<script src="/app.js" defer></script>
{extra_head}</head>
<body>
<header class="nav">
  <div class="nav-inner">
    <a href="/" class="brand" aria-label="ThS. Vũ Anh Quân">
      {MARK}
      <span data-vi="ThS. Vũ Anh Quân" data-en="Quan Anh Vu, MSW">ThS. Vũ Anh Quân</span>
    </a>
    {nav_html('/', 'blog/')}
    <div class="lang" role="group" aria-label="Language">
      <button data-lang="vi" class="active">VI</button>
      <button data-lang="en">EN</button>
    </div>
    <a href="/index.html#contact" class="nav-cta" data-vi="Liên hệ" data-en="Contact me">Liên hệ</a>
    <button class="nav-toggle" id="navToggle" aria-label="Menu"><span></span><span></span><span></span></button>
  </div>
</header>

{body}

<footer class="ft">
  <div class="brand" style="display:flex;align-items:center;gap:11px">
    {MARK}
    <span data-vi="ThS. Vũ Anh Quân" data-en="Quan Anh Vu, MSW">ThS. Vũ Anh Quân</span>
  </div>
  <div class="fsoc">
    <a href="/blog/feed.xml">RSS</a>{PRIVACY_LINK}
    <a href="https://www.linkedin.com/in/quandennisvu/" target="_blank" rel="noopener noreferrer">LinkedIn</a>
    <a href="https://www.facebook.com/quantamly92/" target="_blank" rel="noopener noreferrer">Facebook</a>
  </div>
  <p class="cp" data-vi="© 2026 Vũ Anh Quân · Tham vấn, Đào tạo &amp; Tư vấn Chiến lược" data-en="© 2026 Quan Anh Vu · Counseling, Training &amp; Strategic Consulting">© 2026 Vũ Anh Quân · Tham vấn, Đào tạo &amp; Tư vấn Chiến lược</p>
</footer>
</body>
</html>
"""

# ----------------------------------------------------------------- components
def card(p, prefix="/", big=False):
    c = CATEGORIES[p["cat"]]
    vi_d, en_d = fmt_date(p["date"], month_only=bool(p["external"]))
    ext = bool(p["external"])
    href = p["url"] if ext else prefix.rstrip("/") + p["url"]
    tgt = ' target="_blank" rel="noopener noreferrer"' if ext else ""
    src = f'<span class="src">{esc(p.get("publisher", ""))}</span><span class="dot"></span>' if ext else ""
    draft = '<span class="draft-badge">Bản nháp</span>' if p["draft"] else ""
    more = (bi("a", f"Đọc trên {p.get('publisher', 'nguồn')} ↗", f"Read on {p.get('publisher', 'source')} ↗", "more", f' href="{href}"{tgt}')
            if ext else bi("a", "Đọc bài →", "Read →", "more", f' href="{href}"'))
    return f"""<article class="post-card{' big' if big else ''}" style="--cat:{c['color']}">
  <p class="meta">{draft}<a class="cat" href="{prefix}blog/{p['cat']}/" data-vi="{esc(c['vi'])}" data-en="{esc(c['en'])}">{c['vi']}</a><span class="dot"></span>{src}{bi('span', vi_d, en_d)}</p>
  <h3><a href="{href}"{tgt} data-vi="{esc(p['title'])}" data-en="{esc(p['title_en'])}">{esc(p['title'])}</a></h3>
  {bi('p', p['summary'], p['summary_en'], 'sum')}
  {more}
</article>"""

def chips(posts, active=None):
    items = [f'<a href="/blog/" class="chip{" on" if active is None else ""}" data-vi="Tất cả" data-en="All">Tất cả</a>']
    for k, c in CATEGORIES.items():
        on = " on" if k == active else ""
        items.append(f'<a href="/blog/{k}/" class="chip{on}" style="--cat:{c["color"]}"><span data-vi="{esc(c["vi"])}" data-en="{esc(c["en"])}">{c["vi"]}</span></a>')
    return '<nav class="chips" aria-label="Chủ đề">' + "".join(items) + "</nav>"

def grid(posts):
    return '<div class="post-grid">' + "\n".join(card(p) for p in posts) + "</div>"

CTA = f"""<section class="blog-cta">
  <div class="wrap">
    {bi('h2', 'Nếu bạn muốn trò chuyện thêm', 'If you’d like to talk', 'h2')}
    {bi('p', 'Có những điều đọc thôi là chưa đủ, mà cần người có chuyên môn hỗ trợ để áp dụng hiệu quả với chính bạn. Khi nào bạn thấy cần, bạn có thể liên hệ với ThS. Quân.', 'Some things take more than reading: they need a professional’s support to work for you. Whenever you feel ready, you can reach out to Mr. Quân.', 'lead')}
    <a class="btn-cta" href="/index.html#contact" data-vi="Liên hệ" data-en="Get in touch">Liên hệ</a>
  </div>
</section>"""

def head_block(eyebrow, title, lead, color=None, h="h1"):
    style = f' style="--cat:{color}"' if color else ""
    cls = "blog-head cat-band" if color else "blog-head"
    return f"""<section class="{cls}"{style}>
  <div class="wrap">
    {bi('p', *eyebrow, cls='eyebrow')}
    {bi(h, *title, cls='h2 blog-title')}
    {bi('p', *lead, cls='lead')}
  </div>
</section>"""

# ----------------------------------------------------------------- pages

# ----------------------------------------------------------------- hub (magazine layout, "A5")
# Topic symbols: one per category, drawn from the logo's two circles. Animated on the hub (style.css).
P, G = "#F6C98A", "#C58A3A"   # peach (logo accent), gold
def _svg(inner): return f'<svg class="motif" viewBox="0 0 120 120" aria-hidden="true">{inner}</svg>'
MOTIF = {
 # Start – Stay – Switch: three circles on a path
 "adhd": _svg(f'<path d="M26 88 C44 70 54 70 60 60 S82 40 94 32" fill="none" stroke="currentColor" stroke-width="2.5" stroke-dasharray="3 5"/>'
              f'<circle cx="26" cy="88" r="13" fill="currentColor"/><circle cx="60" cy="60" r="13" fill="none" stroke="currentColor" stroke-width="5"/>'
              f'<circle cx="94" cy="32" r="13" fill="{P}"/>'),
 # sleep: crescent + a star dot
 "giac-ngu": _svg(f'<path d="M66 22a38 38 0 1 0 34 56a30 30 0 1 1-34-56z" fill="currentColor"/><circle cx="92" cy="30" r="6" fill="{P}"/><circle cx="104" cy="50" r="3" fill="{P}"/>'),
 # stress & emotions: waves + a sun
 "cang-thang": _svg(f'<circle cx="86" cy="36" r="16" fill="{P}"/>' + "".join(
     f'<path d="M10 {y}q12-13 25 0t25 0t25 0t25 0" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round"/>' for y in (66, 82, 98))),
 # depression & recovery: a circle mended with a gold seam (kintsugi)
 "tram-cam": _svg(f'<circle cx="60" cy="62" r="40" fill="currentColor"/><path d="M58 22l-8 18 14 10-12 16 10 12-6 24" fill="none" stroke="{G}" stroke-width="5" stroke-linejoin="round"/>'
                  f'<path d="M52 66l-22 6" fill="none" stroke="{G}" stroke-width="3.5"/>'),
 # family: nested circles
 "gia-dinh": _svg(f'<circle cx="60" cy="60" r="42" fill="none" stroke="currentColor" stroke-width="5"/><circle cx="50" cy="70" r="20" fill="currentColor"/><circle cx="78" cy="62" r="11" fill="{P}"/>'),
 # relationships: the logo's two overlapping circles
 "quan-he": _svg(f'<circle cx="48" cy="66" r="30" fill="currentColor"/><circle cx="78" cy="50" r="22" fill="{P}" style="mix-blend-mode:multiply"/>'),
 # wellness: a sprout
 "song-khoe": _svg(f'<path d="M60 104V58" stroke="currentColor" stroke-width="5" stroke-linecap="round"/><ellipse cx="44" cy="54" rx="17" ry="9" transform="rotate(-32 44 54)" fill="currentColor"/>'
                   f'<ellipse cx="77" cy="44" rx="20" ry="10" transform="rotate(-24 77 44)" fill="{P}"/><path d="M30 104h60" stroke="currentColor" stroke-width="5" stroke-linecap="round"/>'),
 # understanding therapy: two people facing each other, one shared point
 "tham-van": _svg(f'<circle cx="32" cy="46" r="13" fill="currentColor"/><path d="M12 98a20 22 0 0 1 40 0z" fill="currentColor"/>'
                  f'<circle cx="88" cy="46" r="13" fill="none" stroke="currentColor" stroke-width="5"/><path d="M68 98a20 22 0 0 1 40 0" fill="none" stroke="currentColor" stroke-width="5"/>'
                  f'<circle cx="60" cy="66" r="6" fill="{P}"/>'),
}
# Brand wash on cover photos, tinted per topic: ~70% real photo (slightly muted) + ~30% duotone
# running from a lightened version of the topic colour (shadows) to paper (highlights).
def _duo(fid, hexcol):
    r, g, b = (int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lo = [round(v + (1 - v) * 0.15, 3) for v in (r, g, b)]
    return (f'<filter id="{fid}" color-interpolation-filters="sRGB">'
            '<feColorMatrix in="SourceGraphic" type="saturate" values="0.75" result="soft"/>'
            '<feColorMatrix in="SourceGraphic" type="saturate" values="0" result="g"/>'
            f'<feComponentTransfer in="g" result="duo"><feFuncR type="table" tableValues="{lo[0]} 0.961"/>'
            f'<feFuncG type="table" tableValues="{lo[1]} 0.945"/><feFuncB type="table" tableValues="{lo[2]} 0.910"/></feComponentTransfer>'
            '<feComposite in="soft" in2="duo" operator="arithmetic" k1="0" k2="0.7" k3="0.3" k4="0"/></filter>')

DUO_FILTER = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true">'
              + _duo("brandduo", "#2E6A4C")
              + "".join(_duo(f"duo-{k}", c["color"]) for k, c in CATEGORIES.items()) + '</svg>')

HUB_JS = """<script>
(()=>{const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.closest('.a-topic').classList.add('on');io.unobserve(e.target)}}),{rootMargin:'0px 0px -15% 0px'});
 document.querySelectorAll('.a-topic[data-k]').forEach(s=>{const h=s.querySelector('.a-topic-h h2');if(!h)return;io.observe(h);
  h.addEventListener('mouseenter',()=>{s.classList.remove('on');void s.offsetWidth;s.classList.add('on')})});})();
</script>"""

# A short line from one post, shown between topic sections (only if that post is published).
HUB_QUOTE = ("2-phut-dau", "Start, trong ADHD, không phải là vấn đề ý chí mà là vấn đề điều kiện.",
             "In ADHD, starting isn't a matter of willpower — it's a matter of conditions.")
SERIES_LEAD = {"start-stay-switch": ("Đọc theo thứ tự: vì sao biết mà không làm được, và ba điểm nghẽn — bắt đầu, giữ nhịp, chuyển việc.",
                                     "Read in order: why knowing isn't doing, and the three sticking points — starting, staying, switching.")}

def hub_cover(p, eager=False):
    """Cover for hub cards: the post's photo (or infographic) in a true-colour layer under a tinted one;
    hovering fades the tint. Posts with no image get their topic symbol."""
    c = CATEGORIES[p["cat"]]; st = f'--cat:{c["color"]}'
    img = p.get("photo") or p.get("cover")
    if not img:
        return f'<div class="post-cv mo" style="{st}">{MOTIF[p["cat"]]}</div>'
    ld = "" if eager else ' loading="lazy"'
    return (f'<div class="post-cv br-ph" style="{st}"><img class="raw" src="{img}" alt=""{ld}>'
            f'<img class="tint" src="{img}" alt=""{ld} style="filter:url(#duo-{p["cat"]})">{bi("span", c["vi"], c["en"], "pill")}</div>')

def meta_line(p):
    vi_d, en_d = fmt_date(p["date"])
    return bi("span", f"{vi_d} · {p['minutes']} phút đọc", f"{en_d} · {p['minutes']} min read", "mins")

def kick(p, vi_extra="", en_extra=""):
    c = CATEGORIES[p["cat"]]
    dv, de = ("Bản nháp · ", "Draft · ") if p["draft"] else ("", "")
    return bi("span", dv + c["vi"] + vi_extra, de + c["en"] + en_extra, "kick")

def hub_title(tag, p, cls="ttl"):
    return bi(tag, p["title"], p["title_en"], cls)

def topic_section(k, internal):
    c = CATEGORIES[k]; ps = [p for p in internal if p["cat"] == k][:4]
    if not ps: return ""
    cards = "".join(f'<a href="{p["url"]}" style="--cat:{c["color"]}">{hub_cover(p)}{hub_title("h3", p)}{meta_line(p)}</a>' for p in ps)
    intro_vi = c["intro_vi"] if len(c["intro_vi"]) <= 140 else c["intro_vi"][:130].rsplit(" ", 1)[0] + "…"
    intro_en = c["intro_en"] if len(c["intro_en"]) <= 140 else c["intro_en"][:130].rsplit(" ", 1)[0] + "…"
    return (f'<section class="a-topic" data-k="{k}" style="--cat:{c["color"]}"><div class="wrap"><div class="a-topic-h">'
            f'<h2>{MOTIF[k]}{bi("span", c["vi"], c["en"])}</h2>{bi("p", intro_vi, intro_en)}'
            + bi("a", "Xem tất cả →", "See all →", "", ' href="/blog/' + k + '/"') + f'</div><div class="a-four">{cards}</div></div></section>')

def build_hub(posts):
    internal = [p for p in posts if not p["external"]]
    external = [p for p in posts if p["external"]]
    by_slug = {p["slug"]: p for p in internal}
    parts = [DUO_FILTER, f"""<section class="a-head"><div class="wrap">
  {bi('p', 'Bài viết', 'Articles', 'eyebrow')}
  {bi('h1', 'Sức khoẻ tinh thần 101', 'Mental Health 101')}
  {bi('p', 'Những kiến thức tâm lý và khoa học não bộ, có cơ sở khoa học, được sắp xếp theo những nhóm chủ đề thiết thực — dựa trên kinh nghiệm từ phòng tham vấn, các buổi chia sẻ cộng đồng, và các thông tin do ThS. Quân tổng hợp từ các nghiên cứu thực chứng về sức khoẻ tinh thần.', 'Psychology and brain science, grounded in evidence and organised into practical topics — drawn from the counseling room, community talks, and findings Mr. Quân has gathered from empirical research on mental health.', 'lead')}
</div></section>
<div class="wrap a-chips">{chips(posts)}</div>"""]
    if internal:
        lead, side = internal[0], internal[1:5]
        rows = "".join(f'<a class="a-row" href="{p["url"]}" style="--cat:{CATEGORIES[p["cat"]]["color"]}"><div>{kick(p)}{hub_title("h3", p)}{meta_line(p)}</div>{hub_cover(p)}</a>' for p in side)
        side_html = f'<div class="a-side">{bi("p", "Mới đăng", "Just published", "eyebrow")}{rows}</div>' if side else ""
        parts.append(f"""<div class="wrap"><div class="a-top{' solo' if not side else ''}">
  <a class="a-lead" href="{lead['url']}" style="--cat:{CATEGORIES[lead['cat']]['color']}">{hub_cover(lead, eager=True)}
    {kick(lead, ' · Bài mới nhất', ' · Latest')}{hub_title('h2', lead)}{bi('p', lead['summary'], lead['summary_en'], 's')}{meta_line(lead)}</a>
  {side_html}
</div></div>""")
        for key, (vi, en) in SERIES.items():
            sp = sorted([p for p in internal if p.get("series") == key], key=lambda p: int(p.get("series_order") or 0))
            if len(sp) < 2: continue
            lv, le = SERIES_LEAD.get(key, ("", ""))
            steps = "".join(f'<a href="{p["url"]}">{bi("span", p["title"], p["title_en"], "t")}'
                            + bi("span", f"{p['minutes']} phút đọc", f"{p['minutes']} min read", "m") + "</a>" for p in sp)
            parts.append(f"""<section class="a-series"><div class="wrap">{bi('p', 'Chuỗi bài · ' + CATEGORIES[sp[0]['cat']]['vi'], 'Series · ' + CATEGORIES[sp[0]['cat']]['en'], 'eyebrow')}
  {bi('h2', vi, en)}{bi('p', lv, le, 'lead') if lv else ''}<div class="a-steps">{steps}</div></div></section>""")
        topics = [k for k in CATEGORIES if any(p["cat"] == k for p in internal)]
        for i, k in enumerate(topics):
            parts.append(topic_section(k, internal))
            if i == 1 and HUB_QUOTE[0] in by_slug:
                q = by_slug[HUB_QUOTE[0]]
                parts.append(f'<section class="a-quote"><blockquote>{bi("span", "“" + HUB_QUOTE[1] + "”", "“" + HUB_QUOTE[2] + "”")}</blockquote>'
                             f'<cite><a href="{q["url"]}" data-vi="Trích · {esc(q["title"])} →" data-en="From · {esc(q["title_en"])} →">Trích · {esc(q["title"])} →</a></cite></section>')
    if external:
        parts.append('<section class="sec blog-body a-ext"><div class="wrap">' + bi("h2", "Đăng trên báo", "Published elsewhere", "blog-sub") +
                     bi("p", "Các bài ThS. Quân viết cho chuyên mục “Doctor at Home” của VOV World (Đài Tiếng nói Việt Nam). Tóm tắt do trang này biên soạn; bản quyền nội dung gốc thuộc đơn vị đăng tải.",
                        "Pieces Mr. Quan wrote for VOV World's “Doctor at Home” column (Voice of Vietnam). Summaries written for this site; original content © the publisher.", "blog-note") +
                     grid(external) + "</div></section>")
    parts.append(CTA)
    parts.append(HUB_JS)
    write(OUT / "index.html", page("Bài viết · ThS. Vũ Anh Quân",
          "Bài viết về sức khỏe tinh thần của ThS. Vũ Anh Quân: ADHD, giấc ngủ, căng thẳng, trầm cảm, gia đình, các mối quan hệ và hiểu về tham vấn tâm lý.",
          "/blog/", "\n".join(parts)))

def build_category(key, posts):
    c = CATEGORIES[key]
    mine = [p for p in posts if p["cat"] == key]
    empty = bi("p", "Bài viết cho chủ đề này đang được chuẩn bị. Quay lại sớm nhé!",
               "Articles on this topic are on their way — check back soon.", "blog-empty")
    body = (head_block(("Chủ đề", "Topic"), (c["vi"], c["en"]), (c["intro_vi"], c["intro_en"]), c["color"]) +
            f'<section class="sec blog-body"><div class="wrap">{chips(posts, key)}' +
            (grid(mine) if mine else empty) + "</div></section>" + CTA)
    write(OUT / key / "index.html", page(f"{c['vi']} · Bài viết · ThS. Vũ Anh Quân", c["intro_vi"], f"/blog/{key}/", body))

def build_tag(key, posts):
    vi, en = TAGS[key]
    mine = [p for p in posts if key in p["tags"]]
    if not mine: return
    body = (head_block(("Dành cho", "For"), (vi, en),
                       (f"Các bài viết liên quan đến chủ đề {vi.lower()}.", f"Articles tagged {en.lower()}.")) +
            f'<section class="sec blog-body"><div class="wrap">{chips(posts, "")}{grid(mine)}</div></section>' + CTA)
    write(OUT / "tag" / key / "index.html", page(f"{vi} · Bài viết · ThS. Vũ Anh Quân", f"Bài viết dành cho {vi.lower()}.", f"/blog/tag/{key}/", body))

WALINE = "https://unpkg.com/@waline/client@v3/dist/"

def signup_form():
    """The email form itself, shared by the box under each post and the sign-up page."""
    note_vi = f'Khi bấm Đăng ký, bạn đồng ý nhận email về bài viết mới, tối đa một email mỗi tuần, và có thể huỷ bất cứ lúc nào. <a href="{PRIVACY_URL}">Quyền riêng tư</a>'
    note_en = f'By signing up, you agree to receive emails about new articles, at most one a week, and can unsubscribe at any time. <a href="{PRIVACY_URL}">Privacy</a>'
    return f"""<form class="su-form" action="{esc(SIGNUP_ACTION)}" method="post">
      <label for="su-email" data-vi="Email của bạn" data-en="Your email">Email của bạn</label>
      <div class="su-row">
        <input id="su-email" type="email" name="fields[email]" autocomplete="email" inputmode="email" placeholder="email@example.com" required>
        <button type="submit" class="btn-cta" data-vi="Đăng ký" data-en="Sign up">Đăng ký</button>
      </div>
      <input type="hidden" name="ml-submit" value="1"><input type="hidden" name="anticsrf" value="true">
      <p class="su-note" data-vi="{esc(note_vi)}" data-en="{esc(note_en)}">{note_vi}</p>
    </form>
    <p class="su-status" role="status"></p>"""

def signup_html():
    """Weekly email sign-up under a post. Sends the address only, never which article it came from (health topics)."""
    if not SIGNUP_ACTION:
        return ""
    return f"""<section class="signup post-col" id="nhan-bai-moi" aria-labelledby="su-h">
  <div class="su-box">
    <h2 id="su-h" class="su-title" data-vi="Nhận bài viết mới mỗi tuần" data-en="Get new articles each week">Nhận bài viết mới mỗi tuần</h2>
    {bi('p', 'Để lại email, bạn sẽ nhận được thư khi có bài mới.', 'Leave your email and you’ll hear when there’s something new to read.', 'su-lead')}
    {signup_form()}
  </div>
</section>
"""

def build_signup_page():
    """Stand-alone sign-up page, for links shared by hand. Must never suggest that the reader is a client."""
    if not SIGNUP_ACTION:
        return
    items = [("Vài gợi ý ngắn, kèm lý do, để bạn thử ngay trong tuần.", "A few short suggestions to try that week, and the reasons behind them."),
             ("Bài viết mới trên trang, kèm đôi dòng Quân ghi thêm.", "New articles from the site, with a short note from Quân on each."),
             ("Một bài tập nhỏ, chỉ cần mười phút với giấy bút.", "One small exercise: ten minutes, pen and paper.")]
    lis = "\n".join("      " + bi("li", vi, en) for vi, en in items)
    desc = "Mỗi tuần một lá thư ngắn của ThS. Vũ Anh Quân về tâm lý trong đời sống hằng ngày. Miễn phí, huỷ lúc nào cũng được."
    body = f"""<section class="su-page">
  <div class="post-col">
    <img class="su-photo" src="/img/author.jpg" width="112" height="112" alt="ThS. Vũ Anh Quân">
    {bi('p', 'Thư của ThS. Vũ Anh Quân', 'A letter from Quan Anh Vu, MSW', 'su-from')}
    {bi('h1', 'Kể chuyện mỗi tuần', 'A story every week', 'post-title')}
    {bi('p', 'Mỗi tuần một lá thư ngắn về tâm lý trong đời sống hằng ngày: chuyện đi làm, chuyện gia đình, chuyện khó tập trung.', 'One short letter a week about the psychology of everyday life: work, family, trouble focusing. Letters are in Vietnamese.', 'post-dek')}
    <div class="su-box">
    {signup_form()}
    </div>
    {bi('h2', 'Trong mỗi thư', 'In each letter', 'su-title')}
    <ul class="su-list">
{lis}
    </ul>
    {bi('p', 'Thư để chia sẻ kiến thức, không thay cho việc thăm khám hay điều trị.', 'The letters share knowledge and do not replace medical or psychological care.', 'su-note')}
  </div>
</section>"""
    write(OUT / "dang-ky" / "index.html",
          page("Kể chuyện mỗi tuần · ThS. Vũ Anh Quân", desc, SIGNUP_URL, body))

def build_privacy():
    if not SIGNUP_ACTION:
        return
    mail = '<a href="mailto:quan.dennis.vu@gmail.com">quan.dennis.vu@gmail.com</a>'
    vi = f"""<h2>Email nhận bài viết mới</h2>
<p>Khi bạn đăng ký, trang web chỉ thu thập địa chỉ email, để gửi cho bạn thông báo về bài viết mới, tối đa một email mỗi tuần. Bạn chỉ có tên trong danh sách sau khi bấm xác nhận trong email đầu tiên. Trang web không gửi kèm thông tin bạn đăng ký từ bài viết nào.</p>
<p>Danh sách được lưu tại MailerLite, dịch vụ gửi email có máy chủ đặt ngoài Việt Nam. MailerLite cũng ghi lại thời điểm và địa chỉ IP khi bạn đăng ký, để làm bằng chứng cho sự đồng ý. Danh sách này không được bán hay chia sẻ cho bên nào khác, và không liên quan đến hồ sơ tham vấn.</p>
<p>Khi bạn mở thư, MailerLite ghi lại thư nào được mở và vào lúc nào, qua một ảnh ẩn trong thư. Thông tin này giúp ThS. Vũ Anh Quân biết thư nào được quan tâm. Nếu không muốn, bạn có thể tắt tự động tải ảnh trong ứng dụng email.</p>
<p>Email của bạn được giữ đến khi bạn huỷ đăng ký hoặc yêu cầu xoá. Email nào cũng có link huỷ đăng ký ở cuối thư.</p>
<h2>Bình luận</h2>
<p>Tên và nội dung bình luận bạn gửi được lưu trên máy chủ bình luận của trang web, và hiển thị công khai sau khi được duyệt. Bạn có thể dùng biệt danh.</p>
<h2>Thống kê truy cập</h2>
<p>Google Analytics chỉ chạy khi bạn bấm “Đồng ý” ở thông báo cookie. Nếu bạn từ chối, trang web không tải công cụ này.</p>
<h2>Quyền của bạn</h2>
<p>Bạn có thể yêu cầu xem, sửa hoặc xoá dữ liệu của mình, hoặc rút lại sự đồng ý bất cứ lúc nào, bằng cách viết cho ThS. Vũ Anh Quân tại {mail}.</p>"""
    en = f"""<h2>New-article emails</h2>
<p>When you sign up, this site collects only your email address, to let you know about new articles, at most once a week. You join the list only after you click the confirmation link in the first email. The site does not pass on which article you signed up from.</p>
<p>The list is stored with MailerLite, an email service whose servers are outside Vietnam. MailerLite also records the time and IP address of your sign-up as proof of consent. The list is never sold or shared with anyone else, and it is separate from counseling records.</p>
<p>When you open an email, MailerLite records which email was opened and when, using a hidden image. This helps Quan Anh Vu see which emails readers find useful. If you prefer not to be counted, turn off automatic image loading in your email app.</p>
<p>Your address is kept until you unsubscribe or ask for it to be deleted. Every email has an unsubscribe link at the bottom.</p>
<h2>Comments</h2>
<p>The name and text of any comment you send are stored on this site’s comment server and shown publicly once approved. You are welcome to use a nickname.</p>
<h2>Visitor statistics</h2>
<p>Google Analytics runs only if you choose “Accept” in the cookie notice. If you decline, it is not loaded.</p>
<h2>Your rights</h2>
<p>You can ask to see, correct or delete your data, or withdraw your consent at any time, by writing to Quan Anh Vu at {mail}.</p>"""
    body = f"""<article class="post" style="--cat:var(--green-mid)">
  <header class="post-head"><div class="post-col">
    <h1 class="post-title" data-vi="Quyền riêng tư" data-en="Privacy">Quyền riêng tư</h1>
    {bi('p', 'Trang web lưu thông tin gì của bạn, để làm gì, và bạn xoá đi bằng cách nào.', 'What this site keeps about you, why, and how to have it deleted.', 'post-dek')}
  </div></header>
  <div class="post-col prose only-vi" lang="vi">
{vi}
  </div>
  <div class="post-col prose only-en" lang="en">
{en}
  </div>
</article>"""
    write(OUT / "quyen-rieng-tu" / "index.html",
          page("Quyền riêng tư · ThS. Vũ Anh Quân", "Trang web lưu thông tin gì của bạn, để làm gì, và bạn xoá đi bằng cách nào.", PRIVACY_URL, body))

def comments_html(p):
    """Comment box under a post: name + comment only, no login. Loads Waline only when scrolled near."""
    if not COMMENTS_SERVER:
        return ""
    cfg = dict(serverURL=COMMENTS_SERVER, path=p["url"], lang="vi-VN",
               meta=["nick"], requiredMeta=["nick"], login="disable", wordLimit=0, pageSize=10, noRss=True,
               emoji=False, search=False, imageUploader=False, reaction=False,
               highlighter=False, texRenderer=False, noCopyright=True, dark=False, commentSorting="oldest",
               locale=dict(nick="Tên của bạn", nickError="Vui lòng điền tên (có thể là tên gọi hoặc biệt danh).",
                           placeholder="Bạn nghĩ gì về bài viết này? Chia sẻ của bạn sẽ hiển thị sau khi được duyệt.",
                           submit="Gửi bình luận", sofa="Chưa có bình luận nào. Bạn có thể là người đầu tiên chia sẻ.",
                           comment="bình luận", reply="Trả lời", cancelReply="Huỷ trả lời", preview="Xem trước",
                           waiting="Đang chờ duyệt", anonymous="Ẩn danh"))
    return f"""<section class="comments post-col" id="binh-luan" aria-labelledby="cm-h">
  {bi('h2', 'Bình luận', 'Comments', 'cm-title')}
  {bi('p', 'Bình luận được hiển thị công khai sau khi được duyệt. Vì sự riêng tư của bạn, đừng chia sẻ họ tên đầy đủ, số điện thoại hay chi tiết sức khoẻ có thể nhận ra bạn. Nếu bạn cần hỗ trợ riêng, hãy liên hệ trực tiếp với ThS. Quân.', 'Comments are public once approved. For your privacy, please don’t share your full name, phone number or health details that could identify you. For personal support, contact Mr. Quân directly.', 'cm-note')}
  <div id="waline" class="cm-box"><p class="cm-loading" data-vi="Đang tải bình luận…" data-en="Loading comments…">Đang tải bình luận…</p></div>
</section>
<script type="module">
const box = document.getElementById('waline');
const go = async () => {{
  const css = document.createElement('link'); css.rel = 'stylesheet'; css.href = '{WALINE}waline.css'; document.head.append(css);
  try {{ const {{ init }} = await import('{WALINE}waline.js'); box.textContent = ''; init({{ el: box, ...{json.dumps(cfg, ensure_ascii=False)} }}); }}
  catch (e) {{ box.innerHTML = '<p class="cm-loading">Không tải được phần bình luận. Vui lòng thử lại sau.</p>'; }}
}};
if ('IntersectionObserver' in window) {{
  const io = new IntersectionObserver(es => {{ if (es.some(e => e.isIntersecting)) {{ io.disconnect(); go(); }} }}, {{ rootMargin: '600px 0px' }});
  io.observe(box);
}} else go();
</script>"""

def build_post(p, posts):
    c = CATEGORIES[p["cat"]]
    vi_d, en_d = fmt_date(p["date"])
    src_note = {"facebook": ("Đăng lần đầu trên Facebook", "First published on Facebook"),
                "original": ("Bài viết gốc", "Original article")}.get(p.get("source"), None)
    meta_bits = [bi("span", vi_d, en_d), bi("span", f"{p['minutes']} phút đọc", f"{p['minutes']} min read")]
    if src_note: meta_bits.append(bi("span", *src_note))
    tags = "".join(f'<a href="/blog/tag/{t}/" class="post-tag" data-vi="{TAGS[t][0]}" data-en="{TAGS[t][1]}">{TAGS[t][0]}</a>' for t in p["tags"])
    series_box = ""
    if p.get("series") in SERIES:
        sp = sorted([q for q in posts if q.get("series") == p["series"] and not q["external"]], key=lambda q: int(q.get("series_order") or 0))
        li = "".join((f'<li class="on">{esc(q["title"])}</li>' if q is p else f'<li><a href="{q["url"]}">{esc(q["title"])}</a></li>') for q in sp)
        series_box = f'<aside class="series-box">{bi("p", "Chuỗi bài: " + SERIES[p["series"]][0], "Series: " + SERIES[p["series"]][1], "eyebrow")}<ol>{li}</ol></aside>'
    related = [q for q in posts if q is not p and q["cat"] == p["cat"]][:3]
    if len(related) < 3:
        related += [q for q in posts if q is not p and q not in related and set(q["tags"]) & set(p["tags"])][:3 - len(related)]
    rel_html = (f'<section class="sec related"><div class="wrap">{bi("h2", "Bài liên quan", "Related reading", "blog-sub")}{grid(related)}</div></section>'
                if related else "")
    draft = '<p class="draft-flag">BẢN NHÁP — chưa xuất bản</p>' if p["draft"] else ""
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"],
          "description": p["summary"], "datePublished": p["date"].isoformat(), "inLanguage": "vi",
          "mainEntityOfPage": SITE + p["url"], "articleSection": c["vi"],
          "author": {"@type": "Person", "name": "Vũ Anh Quân", "honorificPrefix": "ThS.", "url": SITE + "/about.html"},
          "publisher": {"@type": "Person", "name": "Vũ Anh Quân", "url": SITE + "/"},
          "image": SITE + p["cover"] if p.get("cover") else SITE + "/og-cover.jpg"}
    extra = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
    body = f"""<article class="post" style="--cat:{c['color']}">
  <header class="post-head">
    <div class="post-col">
      {draft}<p class="crumbs"><a href="/blog/" data-vi="Bài viết" data-en="Articles">Bài viết</a><span>/</span><a href="/blog/{p['cat']}/" data-vi="{esc(c['vi'])}" data-en="{esc(c['en'])}">{c['vi']}</a></p>
      <h1 class="post-title" data-vi="{esc(p['title'])}" data-en="{esc(p['title_en'])}">{esc(p['title'])}</h1>
      {bi('p', p['summary'], p['summary_en'], 'post-dek')}
      <p class="post-meta">{'<span class="dot"></span>'.join(meta_bits)}</p>
      {'' if p['html_en'] else '<p class="en-note" data-vi="" data-en="This article is currently available in Vietnamese only."></p>'}
    </div>
  </header>
  <div class="post-col prose{' only-vi' if p['html_en'] else ''}" lang="vi">
{p['html']}
  </div>{chr(10) + '  <div class="post-col prose only-en" lang="en">' + chr(10) + p['html_en'] + chr(10) + '  </div>' if p['html_en'] else ''}
  <div class="post-col post-foot">
    {('<p class="tags">' + tags + '</p>') if tags else ''}
    {series_box}
    <div class="author">
      <img src="/img/author.jpg" alt="ThS. Vũ Anh Quân" width="72" height="72" loading="lazy">
      <div>
        <p class="who" data-vi="ThS. Vũ Anh Quân" data-en="Quan Anh Vu, MSW">ThS. Vũ Anh Quân</p>
        {bi('p', 'Thạc sĩ Công tác Xã hội Lâm sàng (Hoa Kỳ). Tham vấn tâm lý, đào tạo và tư vấn chiến lược về sức khỏe tinh thần.', 'Master of Social Work, clinical (USA). Counseling, training and strategic consulting in mental health.', 'bio')}
        <a href="/about.html" class="more" data-vi="Về ThS. Quân →" data-en="About Mr. Quan →">Về ThS. Quân →</a>
      </div>
    </div>
    {bi('p', 'Bài viết mang tính giáo dục, không thay thế cho chẩn đoán hay điều trị chuyên môn. Nếu bạn hoặc người thân đang gặp nguy hiểm, hãy liên hệ ngay cơ sở y tế gần nhất.', 'This article is for education and does not replace professional diagnosis or treatment. If you or someone close to you is in danger, contact your nearest medical facility right away.', 'disclaimer')}
  </div>
</article>
{signup_html()}{comments_html(p)}
{rel_html}
{CTA}"""
    write(OUT / p["cat"] / p["slug"] / "index.html",
          page(f"{p['title']} · ThS. Vũ Anh Quân", p["summary"], p["url"], body, "article", extra,
               SITE + p["cover"] if p.get("cover") else None, noindex=p["draft"]))

def build_feed(posts):
    items = []
    for p in [q for q in posts if not q["external"] and not q["draft"]][:30]:
        d = datetime(p["date"].year, p["date"].month, p["date"].day).strftime("%a, %d %b %Y 00:00:00 +0700")
        items.append(f"""  <item>
    <title>{esc(p['title'])}</title>
    <link>{SITE}{p['url']}</link>
    <guid>{SITE}{p['url']}</guid>
    <pubDate>{d}</pubDate>
    <category>{esc(CATEGORIES[p['cat']]['vi'])}</category>
    <description>{esc(p['summary'])}</description>
  </item>""")
    write(OUT / "feed.xml", f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>Bài viết · ThS. Vũ Anh Quân</title>
  <link>{SITE}/blog/</link>
  <description>Bài viết về sức khỏe tinh thần của ThS. Vũ Anh Quân.</description>
  <language>vi</language>
{chr(10).join(items)}
</channel>
</rss>
""")

def build_sitemap(posts):
    live = [p for p in posts if not p["draft"]]
    urls = [(f"{SITE}/{path}", STATIC_LASTMOD, "monthly", pr) for path, pr in STATIC_PAGES]
    newest = max([p["date"] for p in live], default=date.today()).isoformat()
    urls.append((f"{SITE}/blog/", newest, "weekly", "0.8"))
    for k in CATEGORIES:
        mine = [p["date"] for p in live if p["cat"] == k]
        if mine:
            urls.append((f"{SITE}/blog/{k}/", max(mine).isoformat(), "weekly", "0.6"))
    for p in live:
        if not p["external"]:
            urls.append((SITE + p["url"], p.get("updated") or p["date"].isoformat(), "yearly", "0.7"))
    body = "\n".join(f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{m}</lastmod>\n    <changefreq>{f}</changefreq>\n    <priority>{pr}</priority>\n  </url>"
                     for u, m, f, pr in urls)
    (ROOT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n', encoding="utf-8")

# ----------------------------------------------------------------- root-page sync
NAV_RE = re.compile(r'<nav class="nav-links" id="navLinks">.*?</nav>', re.S)
LATEST_RE = re.compile(r"<!-- BLOG:LATEST -->.*?<!-- /BLOG:LATEST -->", re.S)

def sync_root_pages(posts):
    for f in sorted(ROOT.glob("*.html")):
        s = f.read_text(encoding="utf-8")
        new = NAV_RE.sub(lambda m: nav_html("", f.name), s, count=1)
        if f.name == "index.html" and LATEST_RE.search(new):
            latest = [p for p in posts if not p["draft"]][:3]
            strip = ""
            if latest:
                cards = "\n".join(card(p, prefix="") for p in latest)
                strip = f"""<section class="sec home-blog">
  <div class="wrap">
    <div class="home-blog-head">
      <div>{bi('p', 'Bài viết', 'Articles', 'eyebrow')}{bi('h2', 'Bài viết mới', 'Latest writing', 'h2')}</div>
      <a class="more" href="blog/" data-vi="Xem tất cả bài viết →" data-en="All articles →">Xem tất cả bài viết →</a>
    </div>
    <div class="post-grid">{cards}</div>
  </div>
</section>"""
            new = LATEST_RE.sub(lambda m: f"<!-- BLOG:LATEST -->\n{strip}\n<!-- /BLOG:LATEST -->", new)
        if new != s:
            f.write_text(new, encoding="utf-8")
            print(f"  synced {f.name}")

# ----------------------------------------------------------------- main
def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

def main():
    posts = load_posts()
    if OUT.exists():
        shutil.rmtree(OUT)
    build_hub(posts)
    for k in CATEGORIES: build_category(k, posts)
    for t in TAGS: build_tag(t, posts)
    for p in posts:
        if not p["external"]: build_post(p, posts)
    build_privacy()
    build_signup_page()
    build_feed(posts)
    build_sitemap(posts)
    sync_root_pages(posts)
    n_int = sum(1 for p in posts if not p["external"])
    n_dr = sum(1 for p in posts if p["draft"])
    print(f"✓ {len(posts)} posts ({n_int} on-site, {len(posts) - n_int} external, {n_dr} drafts) → blog/")
    if DRAFTS and n_dr:
        print("⚠ built WITH drafts — rebuild without --drafts before committing")

if __name__ == "__main__":
    main()
