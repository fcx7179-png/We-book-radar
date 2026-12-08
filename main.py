import os
import io
import time
import requests
from PIL import Image

TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = int(os.environ["CHAT_ID"])
GROUP_ID = int(os.getenv("GROUP_ID", "0"))

API = f"https://api.telegram.org/bot{TOKEN}"
offset = 0

def api(method, **data):
    r = requests.post(
        f"{API}/{method}",
        json=data,
        timeout=30
    )
    r.raise_for_status()
    return r.json()

def send(chat, text):
    return api("sendMessage", chat_id=chat, text=text)

def recolor(img):
    hsv = img.convert("HSV")
    pixels = []

    for h, s, v in hsv.getdata():
        if 25 <= h <= 48 and s > 100 and v > 100:
            pixels.append((151, s, v))
        else:
            pixels.append((h, s, v))

    hsv.putdata(pixels)
    return hsv.convert("RGB")

def handle(update):
    msg = update.get("message", {})
    if not msg:
        return

    chat = msg["chat"]["id"]
    sender = msg.get("from", {}).get("id")
    text = msg.get("text", "")

    if sender != CHAT_ID:
        return

    if text.split("@")[0] == "/groupid":
        send(chat, f"GROUP_ID: {chat}")
        return

    if chat != CHAT_ID:
        return

    if text == "/start":
        send(chat, "أرسل صورة مسموح بمشاركتها لتغيير اللون.")
        return

    if "photo" not in msg:
        return

    if not GROUP_ID:
        send(chat, "أضف GROUP_ID في Railway أولاً.")
        return

    file_id = msg["photo"][-1]["file_id"]
    info = api("getFile", file_id=file_id)
    path = info["result"]["file_path"]

    r = requests.get(
        f"https://api.telegram.org/file/bot{TOKEN}/{path}",
        timeout=30
    )
    r.raise_for_status()

    img = Image.open(io.BytesIO(r.content))
    img = recolor(img)

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    caption = msg.get("caption", "")
    origin = msg.get("forward_origin", {})
    source = origin.get("sender_user", {}).get("first_name")
    source = source or origin.get("chat", {}).get("title")
    source = source or origin.get("sender_user_name")
    source = source or "الصورة الأصلية المرسلة"

    caption = (
        f"🔵 تنبيه تذاكر\n"
        f"المصدر: {source}\n"
        "تم تعديل الألوان فقط\n\n"
        + caption
    )

    response = requests.post(
        f"{API}/sendPhoto",
        data={
            "chat_id": GROUP_ID,
            "caption": caption[:1024]
        },
        files={
            "photo": ("radar.png", buffer, "image/png")
        },
        timeout=30
    )
    response.raise_for_status()

    send(chat, "✅ تم إرسال الصورة إلى القروب")

print("Bot started", flush=True)

while True:
    try:
        result = api(
            "getUpdates",
            offset=offset,
            timeout=10
        )

        for update in result.get("result", []):
            offset = update["update_id"] + 1
            handle(update)

    except Exception as e:
        print(type(e).__name__, flush=True)
        time.sleep(5)
    post = update.get("channel_post")
    if post:
        if post.get("text", "").split("@")[0] == "/groupid":
            channel_id = post["chat"]["id"]
            print("CHANNEL ID:", channel_id, flush=True)
        return
