#!/usr/bin/env python3
"""One-off importer: Facebook post dump (JSON list of {text}) → content/blog/**.md drafts.

    python3 tools/import_fb.py <fb_posts.json>

Each POSTS entry matches a post by the start of its text. Every imported post is
written as `draft: true`. Dates are APPROXIMATE (Facebook hides exact timestamps
from the page), so correct them during editorial review. Existing files are never
overwritten.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "content" / "blog"

# prefix, category, slug, date, title, title_en, tags, series_order (start-stay-switch), strip_first_line
POSTS = [
  # --- ADHD & Chú ý
  ("ADHD không phải là “thiếu chú ý”", "adhd", "adhd-khong-phai-la-thieu-chu-y", "2026-01-10", "ADHD không phải là “thiếu chú ý”. Vậy nó là gì?", "ADHD isn't a lack of attention. So what is it?", [], 1, True),
  ("“Hiểu rồi mà vẫn không làm được”", "adhd", "hieu-roi-ma-van-khong-lam-duoc", "2026-01-14", "“Hiểu rồi mà vẫn không làm được” không phải là nguỵ biện", "“I get it, but I still can't do it” is not an excuse", [], 2, True),
  ("\"Hiểu rồi mà vẫn không làm được”", "adhd", "hieu-roi-ma-van-khong-lam-duoc", "2026-01-14", "“Hiểu rồi mà vẫn không làm được” không phải là nguỵ biện", "“I get it, but I still can't do it” is not an excuse", [], 2, True),
  ("2 phút đầu không phải để làm xong", "adhd", "2-phut-dau", "2026-02-14", "2 phút đầu không phải để làm xong, mà để bắt đầu", "The first two minutes are for starting, not finishing", [], 3, True),
  ("STAY không có nghĩa là cố làm cho xong", "adhd", "stay-khong-phai-co-lam-cho-xong", "2026-02-20", "STAY không có nghĩa là cố làm cho xong, mà là biết khi nào nên nghỉ", "STAY doesn't mean pushing through — it means knowing when to pause", [], 4, True),
  ("Với nhiều người, đặc biệt là người có ADHD, điện thoại", "adhd", "dien-thoai-va-start-stay-switch", "2026-01-22", "Điện thoại phá Start – Stay – Switch như thế nào?", "How your phone breaks Start – Stay – Switch", [], 5, False),
  ("3 câu hỏi giúp bạn hiểu đúng về ADHD", "adhd", "3-cau-hoi-hieu-dung-ve-adhd", "2026-01-11", "3 câu hỏi giúp bạn hiểu đúng về ADHD", "3 questions to understand ADHD properly", [], None, True),
  ("“Ai mà chẳng có một chút ADHD”", "adhd", "ai-ma-chang-co-mot-chut-adhd", "2026-01-12", "“Ai mà chẳng có một chút ADHD” — câu nói tưởng chừng vô hại", "“Everyone's a little ADHD” — a harmless-sounding phrase", [], None, True),
  ("Rối loạn tăng động giảm chú ý (Attention", "adhd", "adhd-dang-bi-hieu-sai", "2026-01-06", "ADHD đang bị hiểu sai ở Việt Nam như thế nào?", "How ADHD is misunderstood in Vietnam", [], None, False),
  ("ADHD: đa dạng não bộ hay rối loạn?", "adhd", "da-dang-nao-bo-hay-roi-loan", "2026-01-12", "ADHD: đa dạng não bộ hay rối loạn?", "ADHD: neurodiversity or disorder?", [], None, True),
  ("Không có \"xét nghiệm\" để kết luận ADHD", "adhd", "khong-co-xet-nghiem-adhd", "2026-01-26", "Không có “xét nghiệm” để kết luận ADHD", "There is no “test” for ADHD", [], None, True),
  ("Không phải cứ nghịch, không tập trung là ADHD", "adhd", "chan-doan-adhd-o-tre-em", "2026-01-27", "Không phải cứ nghịch, không tập trung là ADHD", "Not every restless, distracted child has ADHD", ["phu-huynh"], None, True),
  ("Nhiều khi ta trách nhầm", "adhd", "dung-trach-nham-adhd", "2026-01-25", "Đừng trách nhầm: nhìn ADHD qua cách não và môi trường tương tác", "Don't blame the wrong thing: ADHD as brain–environment interaction", ["phu-huynh"], None, False),
  ("Nhiều người lớn chỉ “vỡ ra”", "adhd", "adhd-o-nguoi-lon", "2026-01-29", "Vì sao nhiều người lớn chỉ phát hiện mình có ADHD khi đã đi làm?", "Why many adults only discover their ADHD after starting work", ["noi-lam-viec"], None, False),
  ("Có những việc không bắt đầu được", "adhd", "khi-boi-canh-thay-doi", "2026-02-12", "Có những việc không bắt đầu được… cho đến khi bối cảnh thay đổi", "Some tasks won't start… until the context changes", [], None, True),
  ("Có những khách hàng nói với Quân rằng họ vừa cần cấu trúc", "adhd", "vua-can-cau-truc-vua-chan-cau-truc", "2026-01-31", "Vừa cần cấu trúc, vừa chán cấu trúc", "Needing structure — and being bored by it", [], None, False),
  ("ADHD và lo âu", "adhd", "adhd-va-lo-au", "2026-01-13", "ADHD và lo âu: đôi khi gốc rễ không nằm ở cảm xúc", "ADHD and anxiety: sometimes the root isn't emotional", ["phu-huynh"], None, True),
  ("Điện thoại có khiến triệu chứng ADHD nặng hơn", "adhd", "dien-thoai-va-adhd", "2026-01-16", "Điện thoại có khiến triệu chứng ADHD nặng hơn không?", "Do phones make ADHD symptoms worse?", ["phu-huynh"], None, True),
  ("Tại sao đang làm việc giữa chừng", "adhd", "vi-sao-tay-lai-voi-lay-dien-thoai", "2026-02-18", "Tại sao đang làm việc giữa chừng, tay lại với lấy điện thoại?", "Why do we reach for the phone mid-task?", ["noi-lam-viec"], None, True),
  # --- Giấc ngủ
  ("NẰM LÂU HƠN CÓ GIÚP BẠN NGỦ NGON HƠN?", "giac-ngu", "nam-lau-hon-co-ngu-ngon-hon", "2026-11-12", "Nằm lâu hơn có giúp bạn ngủ ngon hơn?", "Does spending longer in bed help you sleep better?", ["noi-lam-viec"], None, True),
  # --- Căng thẳng & Cảm xúc
  ("ĐIỀU GÌ QUYẾT ĐỊNH CẢM XÚC CỦA BẠN?", "cang-thang", "dieu-gi-quyet-dinh-cam-xuc", "2026-09-23", "Điều gì quyết định cảm xúc của bạn?", "What really determines how you feel?", [], None, True),
  ("Khi những quy tắc cũ không còn phù hợp", "cang-thang", "khi-quy-tac-cu-khong-con-phu-hop", "2026-03-10", "Khi những quy tắc cũ không còn phù hợp với thực tại", "When old rules no longer fit your life", [], None, True),
  ("Mình gặp không ít người từng làm việc rất ổn", "cang-thang", "kiet-suc-va-tri-hoan", "2026-02-02", "Khi người từng “gánh team” bắt đầu trì hoãn: kiệt sức hay ADHD?", "When the team's rock starts procrastinating: burnout or ADHD?", ["noi-lam-viec"], None, False),
  ("TÂM TRẠNG CỦA PHỤ NỮ", "cang-thang", "tam-trang-phu-nu-va-hormones", "2026-10-20", "Tâm trạng của phụ nữ có phải chỉ là chuyện hormones?", "Is women's mood really just hormones?", ["phu-nu"], None, True),
  # --- Trầm cảm & Phục hồi
  ("Nhiều người khi đến với Quân đã từng được chẩn đoán", "tram-cam", "khong-buon-nua-nhung-khong-thay-song", "2026-02-08", "“Em không buồn nữa, nhưng cũng không thấy sống”", "“I'm not sad anymore, but I don't feel alive”", [], None, False),
  ("KHI NGƯỜI BÊN CẠNH KHÔNG ỔN", "tram-cam", "khi-nguoi-ben-canh-khong-on", "2026-09-16", "Khi người bên cạnh không ổn, liệu bạn có nhận ra?", "When someone close isn't okay — would you notice?", [], None, True),
  ("Kintsugi là một nghệ thuật của Nhật", "tram-cam", "kintsugi-va-hanh-trinh-on-lai", "2025-06-20", "Kintsugi và hành trình “ổn lại”", "Kintsugi and the road to recovery", [], None, False),
  # --- Gia đình & Con cái
  # --- Các mối quan hệ
  ("TÌNH YÊU THÂN MẬT BẮT ĐẦU TỪ LÚC NÀO?", "quan-he", "tinh-yeu-than-mat-bat-dau-tu-luc-nao", "2026-10-14", "Tình yêu thân mật bắt đầu từ lúc nào?", "When does intimacy really begin?", [], None, True),
  ("IM LẶNG LÀ VÀNG?", "quan-he", "im-lang-la-vang", "2026-09-09", "Im lặng là vàng?", "Is silence golden?", ["nam-gioi"], None, True),
  # --- Sống khỏe
  ("VÌ SAO NGỒI CAFE LÀM VIỆC LẠI HIỆU QUẢ HƠN", "song-khoe", "vi-sao-ngoi-cafe-lam-viec-hieu-qua-hon", "2026-11-19", "Vì sao ngồi cafe làm việc lại hiệu quả hơn ở nhà?", "Why do we get more done at a café than at home?", ["noi-lam-viec"], None, True),
  ("BẠN HAY ĐIỆN THOẠI CỦA BẠN", "song-khoe", "ban-hay-dien-thoai-nam-quyen-kiem-soat", "2026-10-28", "Bạn hay điện thoại của bạn đang nắm quyền kiểm soát?", "Who's in charge — you or your phone?", ["noi-lam-viec"], None, True),
  ("Vì sao những dự định cho năm mới", "song-khoe", "vi-sao-du-dinh-nam-moi-ngom-som", "2026-02-16", "Vì sao những dự định cho năm mới thường “ngỏm” sớm?", "Why New Year's resolutions die early", [], None, True),
  # --- Hiểu về Tham vấn
  ("BẠN CÓ THỂ MONG ĐỢI GÌ TỪ BUỔI THAM VẤN", "tham-van", "buoi-tham-van-dau-tien", "2026-10-07", "Bạn có thể mong đợi gì từ buổi tham vấn tâm lý đầu tiên?", "What to expect from your first counseling session", [], None, True),
  ("NGƯỜI ĐANG HỖ TRỢ TÂM LÝ TRƯỚC MẮT BẠN LÀ AI?", "tham-van", "nguoi-ho-tro-tam-ly-la-ai", "2026-11-26", "Người đang hỗ trợ tâm lý trước mắt bạn là ai?", "Who is the person helping you with your mental health?", [], None, True),
]

END_PUNCT = tuple(".!?:;…”\")»")

def yq(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

BULLET_RE = re.compile(r"^[^\w“\"'(\[]+\s*")   # leading symbols/emoji/nbsp used as bullets

def to_markdown(text, strip_first):
    lines = [l.strip().strip("\u00a0") for l in text.replace("\r", "").split("\n")]
    lines = [l for l in lines if l]
    if strip_first and lines:
        lines = lines[1:]
    while lines and re.fullmatch(r"(#\S+\s*)+", lines[-1]):
        lines.pop()
    joined = []                                   # re-join "…:" + lowercase continuation
    for l in lines:
        if joined and joined[-1].endswith(":") and l[:1].islower():
            joined[-1] += " " + l
        else:
            joined.append(l)
    lines = [re.sub(r"\s#\S+(\s#\S+)*\s*$", "", l) for l in joined]
    short = lambda l: bool(l) and len(l) < 90 and not l.endswith(END_PUNCT)
    long_post = sum(len(l) for l in lines) > 2500
    out = []
    for i, l in enumerate(lines):
        prv = lines[i - 1] if i else ""
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if re.match(r"^\d+[.)]\s+", l):
            out.append(re.sub(r"^(\d+)[.)]\s+", r"\1. ", l))
        elif re.match(r"^[–—•\-]\s+", l) or (BULLET_RE.match(l) and not l[:1].isalnum()):
            out.append("- " + BULLET_RE.sub("", l))
        elif short(l) and (short(prv) or short(nxt)) and i > 0:
            out.append("- " + l)
        elif long_post and short(l) and len(prv) > 120 and len(nxt) > 120:
            out.append("\n## " + l + "\n")
        else:
            out.append("\n" + l + "\n")
    md = "\n".join(out)
    md = re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"
    return md, lines

def summary_from(lines):
    text = ""
    for l in lines:
        if re.match(r"^(\d+[.)]|[–—•\-])\s", l):
            if text: break
            continue
        text = (text + " " + l).strip()
        if len(text) >= 140:
            break
    s = ""
    for sent in re.split(r"(?<=[.!?…])\s+", text):
        if len(s) + len(sent) > 230 and s:
            break
        s = (s + " " + sent).strip()
    return s if len(s) <= 260 else s[:250].rsplit(" ", 1)[0] + "…"

def main():
    posts = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    texts = [p["text"] for p in posts]
    done, missing, skipped = set(), [], []
    for prefix, cat, slug, date, title, title_en, tags, order, strip in POSTS:
        if slug in done:
            continue
        match = next((t for t in texts if t.startswith(prefix)), None)
        if not match:
            missing.append(slug); continue
        f = OUT / cat / f"{slug}.md"
        if f.exists():
            skipped.append(slug); done.add(slug); continue
        body, lines = to_markdown(match, strip)
        fm = ["---", f"title: {yq(title)}", f"title_en: {yq(title_en)}", f"date: {date}",
              "source: facebook", "draft: true"]
        if tags: fm.append("tags: [" + ", ".join(tags) + "]")
        if order: fm += ["series: start-stay-switch", f"series_order: {order}"]
        fm += [f"summary: {yq(summary_from(lines))}",
               "# TODO review: date is approximate; check facts/sources; check client details are anonymised", "---", ""]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n".join(fm) + body, encoding="utf-8")
        done.add(slug)
        print(f"  + {cat}/{slug}.md")
    print(f"✓ {len(done) - len(skipped)} written, {len(skipped)} already existed")
    if missing:
        print("✗ not found in dump:", ", ".join(sorted(set(missing) - done)))

if __name__ == "__main__":
    main()
