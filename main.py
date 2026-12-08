
import os
import io
import requests
from PIL import Image, ImageDraw

TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
MIN_BATCH = 10

# بيانات اختبار
old_seats = {1, 2, 3}
current_seats = {1, 2, 3} | set(range(21, 31))
new_seats = current_seats - old_seats

batches = []

for row in range(5):
    group = []
    for seat in range(row * 20 + 1, row * 20 + 21):
        if seat in new_seats:
            group.append(seat)
        else:
            if len(group) >= MIN_BATCH:
                batches.append(group)
            group = []

    if len(group) >= MIN_BATCH:
        batches.append(group)

if not batches:
    print("No new batches")
    exit()

highlight = {s for batch in batches for s in batch}

img = Image.new("RGB", (1000, 400), "#151515")
draw = ImageDraw.Draw(img)

draw.rectangle((350, 20, 650, 65), fill="#555555")
draw.text((475, 38), "STAGE", fill="white")
draw.text((40, 90), "B4 - DEMO", fill="white")

for seat in range(1, 101):
    x = 50 + ((seat - 1) % 20) * 45
    y = 130 + ((seat - 1) // 20) * 45

    color = "#555555"

    if seat in current_seats:
        color = "#22c55e"

    if seat in highlight:
        color = "#ffdd00"

    draw.ellipse((x, y, x+22, y+22), fill=color)

buffer = io.BytesIO()
img.save(buffer, format="PNG")
buffer.seek(0)

message = (
    "🚨 Webook Radar\n"
    "🎤 حفلة تامر عاشور\n"
    "📍 القطاع: B4\n"
    f"🎟 مقاعد متجاورة: {len(highlight)}\n"
    "💰 السعر التجريبي: 635 ريال\n"
    "🟡 الدفعة الجديدة\n"
    "⚠️ بيانات اختبار وليست مباشرة"
)

response = requests.post(
    f"https://api.telegram.org/bot{TOKEN}/sendPhoto",
    data={"chat_id": CHAT_ID, "caption": message},
    files={"photo": ("radar.png", buffer, "image/png")},
    timeout=30
)

response.raise_for_status()
