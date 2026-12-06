"""블로그 타이틀 이미지 (966x300)."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

OUT = Path(__file__).parent / "assets"; OUT.mkdir(exist_ok=True)
F, FB = "C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgunbd.ttf"
CREAM, NAVY, SAGE, PINK = "#FBF7F2", "#2E3A59", "#7FA28B", "#E8A0A8"
W, H = 966, 300
im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
# 장식: 겹친 두 원 (둘이 사는 집)
d.ellipse((60, 85, 190, 215), outline=SAGE, width=8)
d.ellipse((130, 85, 260, 215), outline=PINK, width=8)
# 집 아이콘 (가운데 겹친 부분)
d.polygon([(160, 150), (195, 120), (230, 150)], fill=NAVY)
d.rectangle((170, 150, 220, 185), fill=NAVY)
d.rectangle((189, 164, 201, 185), fill=CREAM)
f1 = ImageFont.truetype(FB, 64); f2 = ImageFont.truetype(F, 28); f3 = ImageFont.truetype(FB, 22)
d.text((300, 78), "두리살림 연구소", font=f1, fill=NAVY)
d.text((302, 168), "결혼 준비부터 신혼 생활까지, 놓치면 손해인 정보", font=f2, fill="#555555")
x = 302
for tag in ["지원금", "신혼집·청약", "혼수 가전", "맞벌이 꿀팁"]:
    w = d.textlength(tag, font=f3) + 28
    d.rounded_rectangle((x, 222, x + w, 256), 17, fill=SAGE if tag != "혼수 가전" else PINK)
    d.text((x + 14, 225), tag, font=f3, fill="white"); x += w + 10
d.line((0, H - 6, W, H - 6), fill=PINK, width=6)
im.save(OUT / "title_966x300.png")
print("OK")
