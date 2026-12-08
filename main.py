
import os
import requests
import io
from PIL import Image, ImageDraw

TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

old_seats = {1, 2, 3}
current_seats = {1, 2, 3, 7, 8, 9, 10}
new_seats = current_seats - old_seats

img = Image.new("RGB", (800, 450), "#151515")
draw = ImageDraw.Draw(img)

draw.rectangle((250, 25, 550, 75), fill="#555555")
draw.text((375, 45), "STAGE", fill="white")
draw.text((30, 100), "B4 - DEMO", fill="white")

for seat in range(1, 101):
    x = 130 + ((seat - 1) % 10) * 55
    y = 140 + ((seat - 1) // 10) * 27

    color = "#555555"

    if seat in current_seats:
        color = "#22c55e"

    if seat in new_seats:
        color = "#ffdd00"

    draw.ellipse((x, y, x+18, y+18), fill=color)

buffer = io.BytesIO()
img.save(buffer, format="PNG")
buffer.seek(0)

message = (
    "🧪 اختبار Webook Radar\n"
    f"🎟 مقاعد جديدة: {len(new_seats)}\n"
    "📍 القطاع: B4\n"
    "🟡 الأصفر: المقاعد الجديدة\n"
    "🟢 الأخضر: المتاحة سابقاً\n"
    "⚠️ بيانات تجريبية وليست مباشرة"
)

response = requests.post(
    f"https://api.telegram.org/bot{TOKEN}/sendPhoto",
    data={"chat_id": CHAT_ID, "caption": message},
    files={"photo": ("radar.png", buffer, "image/png")},
    timeout=30
)

response.raise_for_status()
