#!/usr/bin/env python3
"""One-off importer: the 2020 RevoMind/UpMind infographic posts → image posts (drafts).

    python3 tools/import_revomind_images.py <revomind_posts.json> <imgsets.json> <downloads_dir>

<imgsets.json> maps each post's photo set ("pcb.<id>") to its images in viewer order;
<downloads_dir> holds the originals as "<id>_<n>" (downloaded from Facebook). Images are
resized to max 1080px into img/blog/revomind/<slug>-<n>.jpg and shown in the article in
order, under the post's caption. Dates are the real publish dates (Meta Business Suite).
Existing files are never overwritten. Every post is written as `draft: true`.
"""
import json, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from import_fb import yq, OUT

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "img" / "blog" / "revomind"

# set id, caption prefix, category, slug, date, title, title_en, tags
POSTS = [
  ("129074629005219", "BẠN CÓ ĐANG HIỂU SAI", "tham-van", "suc-khoe-tam-than-khong-phai-benh-tam-than", "2020-11-27",
   "“Sức khoẻ tâm thần” không có nghĩa là “bệnh tâm thần”", "Mental health doesn't mean mental illness", []),
  ("129152305664118", "STRESS LÀ \"THỨ\" GÌ?", "cang-thang", "stress-la-gi", "2020-11-28",
   "Stress là gì? Sao lại đáng sợ?", "What is stress, and why does it matter?", []),
  ("129572108955471", "ẢNH HƯỞNG CỦA STRESS ĐẾN", "cang-thang", "anh-huong-cua-stress", "2020-11-29",
   "Stress ảnh hưởng đến bạn ở mức nào?", "How far does stress affect you?", []),
  ("131223778790304", "BẠN ĐÃ BIẾT GÌ VỀ STRESS TRONG HỌC ĐƯỜNG?", "cang-thang", "stress-hoc-duong", "2020-11-30",
   "Bạn đã biết gì về stress học đường?", "What do you know about school stress?", ["sinh-vien"]),
  ("132199645359384", "11 TIPS \"GIẢI VÂY\"", "song-khoe", "11-meo-quan-ly-thoi-gian-cho-hoc-sinh-sinh-vien", "2020-12-02",
   "11 mẹo “giải vây” quỹ thời gian cho học sinh, sinh viên", "11 time-management tips for students", ["sinh-vien"]),
  ("134396408473041", "CÁCH LÀM \"CHỦ\", QUẢN LÝ THỜI GIAN", "song-khoe", "lam-chu-thoi-gian", "2020-12-02",
   "Cách làm “chủ” thời gian của chính mình", "How to take charge of your own time", []),
  ("135276915051657", "BẠN ĐÃ TỪNG BỊ QUÁ TẢI", "song-khoe", "ma-tran-eisenhower", "2020-12-03",
   "Quá tải, “lỡ việc” hằng ngày? Thử ma trận Eisenhower", "Overloaded every day? Try the Eisenhower matrix", ["noi-lam-viec"]),
  ("135651615014187", "BẠN BIẾT GÌ VỀ NGUYÊN LÝ 80-20?", "song-khoe", "nguyen-ly-80-20", "2020-12-04",
   "Bạn biết gì về nguyên lý 80/20?", "What do you know about the 80/20 rule?", ["noi-lam-viec"]),
  ("135983754980973", "SỰ \"CÂN BẰNG\" LIỆU CÓ TỒN TẠI", "cang-thang", "can-bang-cong-viec-cuoc-song", "2020-12-05",
   "Sự “cân bằng” giữa công việc và cuộc sống có tồn tại không?", "Does work–life balance really exist?", ["noi-lam-viec"]),
  ("136692158243466", "TRẦM CẢM THỰC CHẤT LÀ GÌ?", "tram-cam", "tram-cam-thuc-chat-la-gi", "2020-12-06",
   "Trầm cảm thực chất là gì?", "What is depression, really?", []),
  ("137718524807496", "\"VÒNG XOÁY\" CỦA TRẦM CẢM", "tram-cam", "vong-xoay-cua-tram-cam", "2020-12-07",
   "“Vòng xoáy” của trầm cảm trông như thế nào?", "What does the depression spiral look like?", []),
  ("138505141395501", "BẠN RÕ VỀ PHQ-9", "tram-cam", "phq-9-bo-cau-hoi-sang-loc-tram-cam", "2020-12-08",
   "PHQ-9: bộ câu hỏi sàng lọc trầm cảm", "PHQ-9: the depression screening questionnaire", []),
  ("138850641360951", "6 TIPS \"ĐÁNH BAY\" CĂNG THẲNG", "cang-thang", "meo-giam-cang-thang-mua-thi", "2020-12-09",
   "Mẹo “đánh bay” căng thẳng trong mùa thi", "Tips to beat exam stress", ["sinh-vien"]),
  ("139321727980509", "PHƯƠNG PHÁP QUẢ CÀ CHUA", "song-khoe", "phuong-phap-pomodoro", "2020-12-10",
   "Phương pháp quả cà chua (Pomodoro): bạn đã dùng hiệu quả chưa?", "The Pomodoro technique: are you using it well?", ["sinh-vien"]),
  ("139696724609676", "CÁCH GIÚP BẠN LUÔN Ở TRẠNG THÁI \"READY\"", "song-khoe", "luon-o-trang-thai-san-sang", "2020-12-11",
   "Cách giúp bạn luôn ở trạng thái “sẵn sàng”", "How to stay ready", []),
  ("140072054572143", "TÌNH BẠN NGÀY CÀNG \"NHẠT\"", "quan-he", "tinh-ban-ngay-cang-nhat", "2020-12-12",
   "Tình bạn ngày càng “nhạt”, “xa cách” thì phải làm gì?", "What to do when a friendship drifts apart", []),
  ("140783331167682", "5 ĐIỀU CẦN TUYỆT ĐỐI TRÁNH", "quan-he", "5-dieu-can-tranh-trong-tinh-ban", "2020-12-13",
   "5 điều cần tránh trong mối quan hệ bạn bè", "5 things to avoid in a friendship", []),
  ("141421187770563", "Bạn biết gì về rối loạn lo âu?", "cang-thang", "roi-loan-lo-au-la-gi", "2020-12-15",
   "Bạn biết gì về rối loạn lo âu?", "What do you know about anxiety disorders?", []),
  ("142365444342804", "ÁP LỰC THI CỬ", "cang-thang", "ap-luc-thi-cu", "2020-12-15",
   "Áp lực thi cử", "Exam pressure", ["sinh-vien"]),
  ("143018990944116", "TẤT TẦN TẬT VỀ CÁC HORMONES", "song-khoe", "hormone-hanh-phuc", "2020-12-16",
   "Tất tần tật về các hormone “hạnh phúc” (và cách kích hoạt)", "All about the “happy hormones” (and how to boost them)", []),
  ("144115227501159", "4 MẶT TRÁI CỦA MẠNG XÃ HỘI", "song-khoe", "4-mat-trai-cua-mang-xa-hoi", "2020-12-17",
   "4 mặt trái của mạng xã hội với sức khoẻ tâm lý", "4 downsides of social media for your mental health", []),
]

SIGNOFF = re.compile(r"^(-{3,}|_{3,}|Follow us|Mr\.? Quan|Contact:|Email:|Hotline|Website:)", re.I)
BRAND = [(r"Hãy cùng (Upmind|UpMind|RevoMind)\s*", "Hãy cùng "), (r"Cùng (Upmind|UpMind|RevoMind)\s*", "Cùng "),
         (r"(Upmind|UpMind|RevoMind) sẽ giới thiệu", "Bài này giới thiệu")]

def caption(text):
    """The post text minus its title line, sign-off block and hashtags, as Markdown paragraphs."""
    lines = []
    for l in text.replace("\r", "").split("\n")[1:]:
        s = re.sub(r"\s#\S+(\s#\S+)*\s*$", "", l.strip().strip(" "))
        if SIGNOFF.match(s):
            break
        if s and not re.fullmatch(r"(#\S+\s*)+", s):
            for pat, rep in BRAND:
                s = re.sub(pat, rep, s)
            lines.append(s)
    return "\n\n".join(lines)

def main():
    posts = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    sets = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    dl = Path(sys.argv[3])
    IMG.mkdir(parents=True, exist_ok=True)
    written = 0
    for sid, prefix, cat, slug, date, title, title_en, tags in POSTS:
        f = OUT / cat / f"{slug}.md"
        if f.exists():
            print(f"  = {cat}/{slug}.md exists"); continue
        text = next((p["text"] for p in posts if p["text"].lstrip().startswith(prefix)), None)
        imgs = sets.get("pcb." + sid, [])
        if text is None or not imgs:
            print(f"  ✗ {slug}: text={'ok' if text else 'missing'} images={len(imgs)}"); continue
        n = len(imgs)
        figs = []
        for k in range(1, n + 1):
            src, dst = dl / f"{sid}_{k}", IMG / f"{slug}-{k}.jpg"
            if not dst.exists():
                subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "80", "-Z", "1080",
                                str(src), "--out", str(dst)], check=True, capture_output=True)
            figs.append(f"![{title} — hình {k}/{n}](/img/blog/revomind/{slug}-{k}.jpg)")
        cap = caption(text)
        summary = re.split(r"(?<=[.!?…])\s+", cap.replace("\n\n", " "))[0][:220] if cap else title
        note = "infographic post imported from the RevoMind (then UpMind) page; date = real publish date (Meta Business Suite); the content is in the images — transcribe the text under each image for search engines and screen readers; check facts"
        if re.search(r"Upmind|UpMind|RevoMind", cap): note += "; caption still mentions UpMind/RevoMind — reword"
        fm = ["---", f"title: {yq(title)}", f"title_en: {yq(title_en)}", f"date: {date}",
              "source: facebook", "draft: true"]
        if tags: fm.append("tags: [" + ", ".join(tags) + "]")
        fm += [f"cover: /img/blog/revomind/{slug}-1.jpg", f"summary: {yq(summary)}", "# REVIEW: " + note, "---", ""]
        body = (cap + "\n\n" if cap else "") + "\n\n".join(figs) + "\n"
        f.write_text("\n".join(fm) + body, encoding="utf-8")
        written += 1
        print(f"  + {cat}/{slug}.md ({n} images)")
    print(f"✓ {written} written")

if __name__ == "__main__":
    main()
