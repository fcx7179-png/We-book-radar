import os
import io
import time
import requests
from urllib.parse import urlparse
from PIL import Image, ImageDraw

TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = int(os.environ["CHAT_ID"])
API = f"https://api.telegram.org/bot{TOKEN}"

INTERVAL = 10
MIN_BATCH = 10
events = {}
offset = 0

def api(method, **data):
    r = requests.post(
        f"{API}/{method}",
        json=data,
        timeout=20
    )
    r.raise_for_status()
    return r.json()

def send(text, keyboard=None):
    data = {"chat_id": CHAT_ID, "text": text}
    if keyboard:
        data["reply_markup"] = {
            "inline_keyboard": keyboard
        }
    return api("sendMessage", **data)

def send_map(event_id, highlight=None):
    highlight = highlight or set()
    event = events[event_id]

    img = Image.new("RGB", (1000, 400), "#151515")
    draw = ImageDraw.Draw(img)

    draw.rectangle((350, 20, 650, 65), fill="#555555")
    draw.text((475, 38), "STAGE", fill="white")
    draw.text((40, 90), "B4 - DEMO", fill="white")

    for seat in range(1, 101):
        x = 50 + ((seat - 1) % 20) * 45
        y = 130 + ((seat - 1) // 20) * 45

        color = "#555555"
        if seat in event["seats"]:
            color = "#22c55e"
        if seat in highlight:
            color = "#ffdd00"

        draw.ellipse(
            (x, y, x + 22, y + 22),
            fill=color
        )

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    caption = (
        "🎤 Webook Radar\n"
        f"🔗 {event['url']}\n"
        "📍 B4 - DEMO\n"
        "⚠️ مخطط وبيانات تجريبية"
    )

    if highlight:
        caption += (
            f"\n🚨 مقاعد جديدة متجاورة: {len(highlight)}"
        )

    r = requests.post(
        f"{API}/sendPhoto",
        data={"chat_id": CHAT_ID, "caption": caption},
        files={"photo": ("map.png", buffer, "image/png")},
        timeout=30
    )
    r.raise_for_status()

def check_event(event_id):
    event = events[event_id]

    # بيانات تجريبية فقط
    current = {1, 2, 3} | set(range(21, 31))
    new = current - event["seats"]
    batches = []

    for row in range(5):
        group = []

        for seat in range(row * 20 + 1, row * 20 + 21):
            if seat in new:
                group.append(seat)
            else:
                if len(group) >= MIN_BATCH:
                    batches.extend(group)
                group = []

        if len(group) >= MIN_BATCH:
            batches.extend(group)

    event["seats"] = current

    if batches:
        send_map(event_id, set(batches))

def handle(update):
    if "message" in update:
        msg = update["message"]

        if msg["chat"]["id"] != CHAT_ID:
            return

        text = msg.get("text", "").strip()

        if text == "/start":
            send("👋 أرسل رابط فعالية Webook")
            return

        url = urlparse(text)

        if url.scheme == "https" and url.hostname in (
            "webook.com", "www.webook.com"
        ):
            event_id = str(len(events) + 1)

            events[event_id] = {
                "url": text,
                "active": False,
                "seats": {1, 2, 3},
                "last": 0
            }

            send_map(event_id)

            send(
                "هل تريد متابعة الرصد التجريبي؟",
                [[
                    {
                        "text": "🔔 متابعة الرصد",
                        "callback_data": f"start:{event_id}"
                    },
                    {
                        "text": "⏹ إيقاف الرصد",
                        "callback_data": f"stop:{event_id}"
                    }
                ]]
            )
        else:
            send("أرسل رابط فعالية Webook صحيح")

    elif "callback_query" in update:
        q = update["callback_query"]

        if q["message"]["chat"]["id"] != CHAT_ID:
            return

        api("answerCallbackQuery", callback_query_id=q["id"])

        action, event_id = q["data"].split(":", 1)

        if event_id not in events:
            send("أرسل رابط الفعالية من جديد")
            return

        events[event_id]["active"] = action == "start"

        if action == "start":
            send("🟢 بدأ الرصد التجريبي كل 10 ثوانٍ")
        else:
            send("🔴 تم إيقاف الرصد")

print("Webook Radar started", flush=True)

while True:
    try:
        result = api(
            "getUpdates",
            offset=offset,
            timeout=2
        )

        for update in result.get("result", []):
            offset = update["update_id"] + 1
            handle(update)

        for event_id, event in list(events.items()):
            if event["active"]:
                now = time.monotonic()

                if now - event["last"] >= INTERVAL:
                    event["last"] = now
                    check_event(event_id)

        time.sleep(1)

    except Exception as e:
        print(type(e).__name__, flush=True)
        time.sleep(5)
