import datetime
import hashlib
import html
import json
import os
import re
import urllib.parse
import urllib.request
from bs4 import BeautifulSoup

URL = "https://eitaa.com/hayaat_mohajerin"
HEADERS = {"User-Agent": "Mozilla/5.0"}

# خط‌های تزئینی مثل ---- یا ▪️▪️▪️
DECOR = re.compile(r"^[\W_]*$")


def clean(el):
    """متن پست را با حفظ خط‌بندی مرتب می‌کند و خط‌ها را برمی‌گرداند."""
    for br in el.find_all("br"):
        br.replace_with("\n")
    text = el.get_text()
    text = re.sub(r"https?://\S+|@[A-Za-z0-9_]{3,}", "", text)  # لینک و آیدی
    text = re.sub(r"#(?=\w)", "", text).replace("_", " ")  # علامت هشتگ
    text = re.sub(r"([^\w\s\u200c.])\1{1,}", r"\1", text)  # ایموجی و علامت تکراری

    lines = []
    for line in text.split("\n"):
        line = re.sub(r"[ \t\xa0]+", " ", line).strip()
        if line and not DECOR.match(line):
            lines.append(line)
    return lines


def find_image(box):
    """نشانی اولین عکس پست؛ اگر عکس نداشته باشد خالی برمی‌گرداند."""
    for el in box.select("[class*='photo_wrap'], [class*='message_photo'], [class*='video_thumb'], video[poster]"):
        found = re.search(r"url\(['\"]?([^'\")]+)", el.get("style", ""))
        img = el if el.name == "img" else el.find("img")
        src = found.group(1) if found else (img.get("src") if img else el.get("poster", ""))
        if src:
            return urllib.parse.urljoin(URL, src)
    return ""


def save_image(url):
    """عکس را در پوشه images ذخیره می‌کند تا همه مرورگرها آن را ببینند."""
    if not url:
        return ""
    name = "images/" + hashlib.md5(url.split("?")[0].encode()).hexdigest() + ".jpg"
    if os.path.exists(name):
        return name
    try:
        req = urllib.request.Request(url, headers={**HEADERS, "Referer": URL})
        with urllib.request.urlopen(req, timeout=25) as res:
            data = res.read()
        # فقط فایل‌هایی که واقعاً عکس هستند ذخیره می‌شوند
        if not (data.startswith((b"\xff\xd8", b"\x89PNG", b"GIF8")) or data[8:12] == b"WEBP"):
            raise ValueError("not an image")
        with open(name, "wb") as f:
            f.write(data)
        return name
    except Exception as e:
        print("عکس دانلود نشد:", url, e)
        return url


def post_link(box):
    """نشانی خود پست در ایتا؛ اگر پیدا نشد نشانی کانال."""
    a = box.select_one("a[class*='message_date']")
    if a and a.get("href"):
        return urllib.parse.urljoin(URL, a["href"])
    post = box.get("data-post")
    return "https://eitaa.com/" + post if post else URL


def split_title(lines):
    """خط اول عنوان می‌شود و بقیه متن."""
    first = lines[0]
    if len(first) <= 70:
        return first, "\n".join(lines[1:])
    short = first[:60].rsplit(" ", 1)[0]
    return short + "...", "\n".join(lines)


req = urllib.request.Request(URL, headers=HEADERS)
page = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", errors="ignore")
soup = BeautifulSoup(page, "html.parser")

TEXT = ".etme_widget_message_text, .tgme_widget_message_text, [class*='message_text']"
boxes = soup.select(".etme_widget_message, .tgme_widget_message") or soup.select(TEXT)
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

os.makedirs("images", exist_ok=True)
posts = []
seen = set()
# آخرین پیام صفحه جدیدترین است، پس از آخر به اول می‌خوانیم
for box in reversed(boxes):
    image = find_image(box)
    video = bool(box.select_one("video, [class*='video_player'], [class*='video_thumb'], [class*='video_wrap'], [class*='not_supported_label'], .open_in_eitaa"))
    el = box if "message_text" in " ".join(box.get("class", [])) else box.select_one(TEXT)
    lines = clean(el) if el else []
    key = (" ".join(lines), image, post_link(box) if video else "")
    if not (lines or image or video) or key in seen:
        continue
    seen.add(key)
    title, text = split_title(lines) if lines else ("برنامه هیئت", "")
    posts.append({
        "id": len(posts) + 1,
        "title": html.escape(title),
        "text": html.escape(text),
        "image": html.escape(save_image(image)),
        "video": video,
        "link": html.escape(post_link(box)),
    })
    if len(posts) == 15:
        break

# اگر چیزی دریافت نشد، پست‌های قبلی پاک نشوند
if posts:
    with open("posts.json", "w", encoding="utf-8") as f:
        # برای عیب‌یابی: اگر ویدیویی پیدا نشد، بخشی از کد صفحه ثبت می‌شود
        debug = ""
        if not any(p["video"] for p in posts):
            debug = re.sub(r"base64,[^'\")]+", "base64,...", page)
            at = debug.find("video_")
            debug = debug[max(at - 600, 0):at + 1500] if at >= 0 else "no video in page"
        json.dump({"version": 3, "debug": debug, "source": URL, "updated_at": now, "posts": posts}, f, ensure_ascii=False, indent=2)
    # عکس پست‌های قدیمی پاک می‌شود تا مخزن سنگین نشود
    used = {p["image"] for p in posts}
    for file in os.listdir("images"):
        if "images/" + file not in used:
            os.remove("images/" + file)
else:
    print("هیچ پستی پیدا نشد؛ posts.json تغییر نکرد.")
