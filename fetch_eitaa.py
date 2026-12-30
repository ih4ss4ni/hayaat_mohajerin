import datetime
import html
import json
import re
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

messages = soup.select(".etme_widget_message_text, .tgme_widget_message_text, [class*='message_text']")
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

posts = []
seen = set()
# آخرین پیام صفحه جدیدترین است، پس از آخر به اول می‌خوانیم
for el in reversed(messages):
    lines = clean(el)
    key = " ".join(lines)
    if not lines or key in seen:
        continue
    seen.add(key)
    title, text = split_title(lines)
    posts.append({
        "id": len(posts) + 1,
        "title": html.escape(title),
        "text": html.escape(text),
        "link": URL,
    })
    if len(posts) == 15:
        break

# اگر چیزی دریافت نشد، پست‌های قبلی پاک نشوند
if posts:
    with open("posts.json", "w", encoding="utf-8") as f:
        json.dump({"source": URL, "updated_at": now, "posts": posts}, f, ensure_ascii=False, indent=2)
else:
    print("هیچ پستی پیدا نشد؛ posts.json تغییر نکرد.")
