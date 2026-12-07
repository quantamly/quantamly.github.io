#!/usr/bin/env python3
"""One-off importer: RevoMind page dump (JSON list of {i, author, text}) → content/blog/**.md drafts.

    python3 tools/import_revomind.py <revomind_posts.json>

Covers the long-form RevoMind posts (2022–23 and the 2026 ADHD series). Dates are
the real publish dates from Meta Business Suite unless marked approximate. Multi-part
posts are merged into one article. The 2020–21 infographic captions, reel captions,
podcast/webinar promos and greetings are deliberately left out. Existing files are
never overwritten. Every post is written as `draft: true`.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from import_fb import summary_from, yq, OUT  # reuse the Facebook importer's helpers

# prefix(es) — one per part, merged in order; category; slug; date; approx?; title; title_en; tags; strip first line
POSTS = [
  # --- ADHD series, Jan–Feb 2026
  (["Timeboxing 30–45 phút"], "adhd", "timeboxing-va-nghi-co-chu-dich", "2026-02-11", False,
   "Timeboxing 30–45 phút và nghỉ có chủ đích", "Timeboxing in 30–45 minute blocks, with intentional breaks", ["noi-lam-viec"], True),
  (["Vì sao phản hồi sớm giúp não ADHD"], "adhd", "phan-hoi-som-giup-nao-adhd-o-lai", "2026-02-09", False,
   "Vì sao phản hồi sớm giúp não ADHD “ở lại” với công việc", "Why early feedback helps the ADHD brain stay on task", [], True),
  (["Vào số: Vượt qua điểm tắc"], "adhd", "vao-so-vuot-qua-diem-tac", "2026-02-08", False,
   "Vào số: vượt qua điểm tắc ở khoảnh khắc bắt đầu", "Getting into gear: past the sticking point of starting", [], True),
  (["Cam kết ngoại vi"], "adhd", "cam-ket-ngoai-vi", "2026-02-06", False,
   "Cam kết ngoại vi: vì sao có người đồng hành giúp hành động bền bỉ hơn", "External commitment: why a companion helps you keep going", [], True),
  (["2 phút đầu & bước 1 nhìn thấy được"], "adhd", "2-phut-dau-va-buoc-1-nhin-thay-duoc", "2026-02-05", False,
   "2 phút đầu và bước 1 nhìn thấy được: giảm ma sát khởi động trong ADHD", "The first two minutes and a visible first step: lowering start-up friction in ADHD", [], True),
  (["Body doubling"], "adhd", "body-doubling", "2026-02-03", False,
   "Body doubling: vì sao “có người bên cạnh” giúp não dễ bắt đầu việc hơn?", "Body doubling: why having someone nearby makes it easier to start", [], True),
  (["Khi ADHD đi cùng vấn đề khác"], "adhd", "khi-adhd-di-cung-van-de-khac", "2026-01-31", False,
   "Khi ADHD đi cùng vấn đề khác: hiểu sao cho đúng", "When ADHD comes with other conditions", [], True),
  (["ADHD và trầm cảm – nguyên nhân hay hệ quả?"], "adhd", "adhd-va-tram-cam", "2026-01-30", False,
   "ADHD và trầm cảm: nguyên nhân hay hệ quả?", "ADHD and depression: cause or consequence?", [], True),
  (["ADHD vs Burnout"], "adhd", "adhd-va-burnout", "2026-01-28", False,
   "ADHD và burnout: giống nhau ở đâu, khác nhau ở gốc nào?", "ADHD vs burnout: where they overlap and where they differ", ["noi-lam-viec"], True),
  (["“AuDHD”"], "adhd", "audhd", "2026-01-26", False,
   "“AuDHD”: khi ADHD và rối loạn phổ tự kỷ cùng hiện diện", "“AuDHD”: when ADHD and autism occur together", [], True),
  (["ADHD – từ trẻ em đến người lớn"], "adhd", "adhd-tu-tre-em-den-nguoi-lon", "2026-01-26", False,
   "ADHD từ trẻ em đến người lớn: những điểm cốt lõi cần hiểu đúng", "ADHD from childhood to adulthood: the essentials", [], True),
  (["ADHD ở người lớn: mức độ phổ biến"], "adhd", "adhd-o-nguoi-lon-muc-do-pho-bien", "2026-01-24", False,
   "ADHD ở người lớn: mức độ phổ biến và các biểu hiện thường được sàng lọc", "ADHD in adults: how common it is and what screening looks for", ["noi-lam-viec"], True),
  (["ADHD ở trẻ em: Nhận diện biểu hiện"], "adhd", "adhd-o-tre-em-nhan-dien-bieu-hien", "2026-01-22", False,
   "ADHD ở trẻ em: nhận diện biểu hiện và hiểu đúng trước khi đi chẩn đoán", "ADHD in children: recognising the signs before seeking a diagnosis", ["phu-huynh"], True),
  (["Chẩn đoán ADHD dựa trên những nhóm thông tin nào?"], "adhd", "chan-doan-adhd-dua-tren-thong-tin-nao", "2026-01-20", False,
   "Chẩn đoán ADHD dựa trên những nhóm thông tin nào?", "What information is an ADHD diagnosis based on?", [], True),
  (["3 facts để hiểu đúng về ADHD"], "adhd", "3-su-that-ve-adhd", "2026-01-18", False,
   "3 sự thật để hiểu đúng về ADHD (và bớt trách nhầm)", "3 facts to understand ADHD (and stop blaming the wrong thing)", [], True),

  # --- UpMind / RevoMind long-form, Dec 2022 – Feb 2023
  (["[Chứng rối loạn trầm cảm lâm sàng - Phần 1]", "[Chứng rối loạn trầm cảm lâm sàng - Phần 2]"], "tram-cam", "roi-loan-tram-cam-lam-sang", "2023-02-04", False,
   "Rối loạn trầm cảm lâm sàng: khi “trầm cảm” không chỉ là buồn", "Clinical depression: when it's more than feeling low", [], True),
  (["[Về một cuộc đời vô vị]"], "tram-cam", "ve-mot-cuoc-doi-vo-vi", "2023-02-08", False,
   "Về một cuộc đời vô vị", "On a life that feels flat", [], True),
  (["[“Tự\" phát triển bản thân]"], "song-khoe", "tu-phat-trien-ban-than", "2023-02-01", False,
   "“Tự” phát triển bản thân", "Self-development, on your own terms", [], True),
  (["[Mặt “trái” của sự trì hoãn]"], "cang-thang", "mat-trai-cua-su-tri-hoan", "2023-01-29", False,
   "Mặt “trái” của sự trì hoãn", "The other side of procrastination", [], True),
  (["“Con nhà người ta.”"], "gia-dinh", "con-nha-nguoi-ta", "2023-01-27", False,
   "“Con nhà người ta”: áp lực bị so sánh suốt cuộc đời", "“Other people's children”: a lifetime of being compared", ["phu-huynh"], True),
  (["“Cha mẹ đặt đâu, con ngồi đấy?”"], "gia-dinh", "cha-me-dat-dau-con-ngoi-day", "2023-01-18", False,
   "“Cha mẹ đặt đâu, con ngồi đấy?”", "Must children always sit where their parents put them?", ["phu-huynh"], True),
  (["Một người trẻ lần đầu bước ra ngoài xã hội"], "cang-thang", "nguoi-tre-lan-dau-buoc-ra-xa-hoi", "2023-01-14", False,
   "Người trẻ lần đầu bước ra xã hội", "Young people stepping out into the world for the first time", ["sinh-vien"], False),
  (["Trong chữ Hán phồn thể, từ “lắng nghe”"], "quan-he", "lang-nghe-bang-tai-mat-va-tam", "2023-01-13", False,
   "Lắng nghe bằng tai, bằng mắt và bằng tâm", "Listening with your ears, eyes and heart", [], False),
  (["Có lẽ những ai may mắn được nhận thiên chức làm cha làm mẹ"], "gia-dinh", "khi-con-buoc-vao-tuoi-noi-loan", "2023-01-11", False,
   "Khi con bước vào tuổi nổi loạn", "When your child reaches the rebellious years", ["phu-huynh"], False),
  (["Khi tâm trí của chúng ta tĩnh tại trong một hành động"], "song-khoe", "van-dong-co-y-thuc", "2023-01-15", False,
   "Vận động có ý thức để tâm trí an yên", "Mindful movement for a calmer mind", [], False),
  (["“Quá khứ đã đi qua, tương lai thì chưa đến"], "song-khoe", "hien-tai-dang-o-dau", "2023-01-08", False,
   "Quá khứ đã qua, tương lai chưa đến, vậy hiện tại đang ở đâu?", "The past is gone and the future isn't here — so where is the present?", [], True),
  (["“Năm mới đến rồi, bạn đang có những dự định gì vậy?” [Phần I]", "“Năm mới đến rồi, bạn đang có dự định gì vậy?” [Phần II]"], "song-khoe", "nam-moi-ban-dang-co-du-dinh-gi", "2023-01-03", False,
   "Năm mới đến rồi, bạn đang có dự định gì?", "A new year — what are you planning?", [], True),
  (["\"Cuối năm rồi, các bạn có ổn không?\" [Phần II]", "“Viết lách để thư giãn.” [Phần II]"], "cang-thang", "viet-lach-de-thu-gian", "2022-12-28", False,
   "Viết lách để thư giãn", "Writing to unwind", ["noi-lam-viec"], True),
  (["Trời cuối năm trở lạnh"], "tram-cam", "troi-lanh-va-tram-cam-mua-le", "2022-12-30", False,
   "Trời lạnh, thiếu nắng và “trầm cảm mùa lễ”", "Cold weather, short days and the holiday blues", [], True),
  (["\"Công việc của bạn vẫn ổn chứ?\" [Phần 1]", "\"Công việc của bạn vẫn ổn chứ ?”  [Phần 2]"], "cang-thang", "mau-thuan-noi-cong-so", "2022-12-24", True,
   "Công việc của bạn vẫn ổn chứ? Mâu thuẫn nơi công sở và sức khoẻ tinh thần", "Is work going okay? Workplace conflict and your mental health", ["noi-lam-viec"], True),
  (["\"Cuối năm rồi, các bạn có ổn không?\"\nDịp cuối năm"], "cang-thang", "cuoi-nam-roi-ban-co-on-khong", "2022-12-23", True,
   "Cuối năm rồi, bạn có ổn không? Nhận diện kiệt sức trong công việc", "It's the end of the year — are you okay? Recognising burnout at work", ["noi-lam-viec"], True),
  (["\"Ôi không, Giáng sinh đang đến rồi sao?\""], "cang-thang", "giang-sinh-va-holiday-blues", "2022-12-22", True,
   "“Ôi không, Giáng sinh đang đến rồi sao?” Khi kỳ nghỉ lễ lại thấy nặng nề", "“Oh no, is it Christmas already?” When the holidays feel heavy", [], True),
]

DROP_LINE = re.compile(r"^(Facebook fanpage|Instagram:|Hòm thư CSKH|Follow us|Hotline|Contact:|Email:)", re.I)
DROP_PHRASE = re.compile(r"\s*Hãy tiếp tục đón chờ bài viết tiếp theo của UpMind bạn nhé!?\s*")
REF_HEAD = re.compile(r"^(•\s*)?(Nguồn|Tham khảo( thêm)?)\s*:?\s*", re.I)

def preclean(text):
    """Strip the UpMind sign-off and split off the references. Returns (body_text, [refs])."""
    lines = text.replace("\r", "").split("\n")
    out, refs, in_refs = [], [], False
    for l in lines:
        s = l.strip().strip(" ")
        if re.match(r"^_{5,}", s):
            break                                         # everything after the rule is the sign-off block
        if DROP_LINE.match(s):
            continue
        m = REF_HEAD.match(s)
        if m and (len(s) < 20 or "http" in s or s.lower().startswith(("tham khảo", "nguồn"))):
            in_refs = True
            rest = s[m.end():].strip()
            if rest: refs.append(rest)
            continue
        if in_refs:
            if s and not re.fullmatch(r"(#\S+\s*)+", s): refs.append(s)
            continue
        out.append(DROP_PHRASE.sub(" ", l).rstrip())
    return "\n".join(out), refs

END = tuple(".!?;…”\")»")
HASHTAGS = re.compile(r"\s#\S+(\s#\S+)*\s*$")

def to_md(text, strip_first):
    """Facebook text → Markdown, tuned for the RevoMind long-form layout:
    short label lines before a long paragraph become H2s; lines after a "…:" become bullets."""
    lines = [HASHTAGS.sub("", l.strip().strip(" ")) for l in text.split("\n")]
    lines = [l for l in lines if l and not re.fullmatch(r"(#\S+\s*)+", l)]
    if strip_first and lines:
        lines = lines[1:]
    out, in_list = [], False
    for i, l in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if re.match(r"^\d+[.)]\s+", l):
            out.append(re.sub(r"^(\d+)[.)]\s+", r"\1. ", l)); in_list = True; continue
        if re.match(r"^[–—•\-]\s*", l) or (l[:1] and not l[:1].isalnum() and l[:1] not in "“\"'([«"):
            out.append("- " + re.sub(r"^[^\w“\"'(\[]+\s*", "", l)); in_list = True; continue
        if len(l) < 60 and (not l.endswith(END) or l.endswith("?")) and not l.endswith(":") and len(nxt) > 90:
            out.append("\n## " + l + "\n"); in_list = False; continue
        if in_list and len(l) < 200 and not l.endswith(":"):
            out.append("- " + l); continue
        out.append("\n" + l + "\n")
        in_list = l.endswith(":")
    md = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"
    return md, lines

def tidy_refs(refs):
    """Drop bullet glyphs and join a label line with the URL line that follows it."""
    refs = [re.sub(r"^[•\-–]\s*", "", r).strip() for r in refs]
    out = []
    for r in refs:
        if out and r.startswith("http") and not re.search(r"https?://", out[-1]):
            out[-1] = out[-1].rstrip(":") + ": " + r
        else:
            out.append(r)
    return list(dict.fromkeys(out))

def find(texts, prefix):
    return next((t for t in texts if t.startswith(prefix)), None)

def main():
    posts = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    texts = [p["text"] for p in posts]
    written, skipped, missing = [], [], []
    for prefixes, cat, slug, date, approx, title, title_en, tags, strip in POSTS:
        f = OUT / cat / f"{slug}.md"
        if f.exists():
            skipped.append(slug); continue
        parts = [m for m in (find(texts, p) for p in prefixes) if m]
        if not parts:
            missing.append(slug); continue
        body, all_refs, first_lines = "", [], None
        for n, raw in enumerate(parts):
            txt, refs = preclean(raw)
            md, lines = to_md(txt, strip)
            first_lines = first_lines or lines
            all_refs += refs
            sep = "" if not n else ("\n" if md.startswith("## ") else "\n## Phần 2\n\n")
            body += sep + md
        if len(prefixes) > 1 and len(parts) < len(prefixes):
            missing.append(f"{slug} (only {len(parts)} of {len(prefixes)} parts)")
        all_refs = tidy_refs(all_refs)
        if all_refs:
            body += "\n## Tham khảo\n\n" + "\n".join("- " + r for r in all_refs) + "\n"
        note = ["imported from the RevoMind page",
                "date APPROXIMATE (Business Suite showed none)" if approx else "date = real publish date (Meta Business Suite)"]
        if len(prefixes) > 1: note.append("merged from a 2-part series — smooth the join at “Phần 2”")
        if any("..." in r or "…" in r for r in all_refs): note.append("some reference URLs are truncated (…) — replace with full links")
        if re.search(r"UpMind|Upmind|RevoMind", body): note.append("mentions UpMind/RevoMind — reword")
        note.append("check facts/sources")
        fm = ["---", f"title: {yq(title)}", f"title_en: {yq(title_en)}", f"date: {date}",
              "source: facebook", "draft: true"]
        if tags: fm.append("tags: [" + ", ".join(tags) + "]")
        fm += [f"summary: {yq(summary_from(first_lines))}", "# REVIEW: " + "; ".join(note), "---", ""]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n".join(fm) + body, encoding="utf-8")
        written.append(f"{cat}/{slug}")
        print(f"  + {cat}/{slug}.md")
    print(f"✓ {len(written)} written, {len(skipped)} already existed")
    if missing:
        print("✗ not found:", ", ".join(missing))

if __name__ == "__main__":
    main()
