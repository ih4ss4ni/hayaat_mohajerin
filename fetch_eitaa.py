import datetime
import json
import re
import urllib.request
from bs4 import BeautifulSoup

URL = "https://eitaa.com/hayaat_mohajerin"
HEADERS = {"User-Agent": "Mozilla/5.0"}

req = urllib.request.Request(URL, headers=HEADERS)
html = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", errors="ignore")
soup = BeautifulSoup(html, "html.parser")

posts = []
messages = soup.select(".etme_widget_message_text, .tgme_widget_message_text, [class*='message_text']")

for idx, el in enumerate(messages[:15]):
    text = re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()
    if not text:
        continue
    title = text[:65] + ("..." if len(text) > 65 else "")
    posts.append({
        "id": idx + 1,
        "title": title,
        "text": text,
        "date": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        "link": URL,
    })

payload = {
    "source": URL,
    "updated_at": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    "posts": posts,
}

with open("posts.json", "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=2)
