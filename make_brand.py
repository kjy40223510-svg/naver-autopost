"""브랜드 이미지: 로고(집+하트+반지) → 프로필, PC 타이틀(966x300), 모바일 커버.
python make_brand.py  → assets/logo.png, profile_500.png, title_966x300_v2.png, cover_mobile.png"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import os
OUT = Path(__file__).parent / "assets"; OUT.mkdir(exist_ok=True)
if os.path.exists("C:/Windows/Fonts/malgun.ttf"):
    F, FB = "C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgunbd.ttf"
else:
    F, FB = "/usr/share/fonts/truetype/nanum/NanumGothic.ttf", "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"
CREAM, NAVY, SAGE, PINK, MUST = "#FBF7F2", "#2E3A59", "#7FA28B", "#E8A0A8", "#E3B04B"
SS = 4  # 슈퍼샘플링


def heart(d, cx, cy, r, fill):
    import math
    pts = []
    for i in range(200):
        t = 2 * math.pi * i / 200
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * r / 16, cy - y * r / 16))
    d.polygon(pts, fill=fill)


def logo(size, bg=None):
    S = size * SS
    im = Image.new("RGBA", (S, S), bg or (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    u = S / 100
    # 집 (지붕 + 몸체)
    d.polygon([(14 * u, 47 * u), (50 * u, 14 * u), (86 * u, 47 * u)], fill=NAVY)
    d.rounded_rectangle((22 * u, 42 * u, 78 * u, 86 * u), radius=5 * u, fill=NAVY)
    # 하트 (둘의 마음)
    heart(d, 50 * u, 63 * u, 17 * u, PINK)
    # 결혼반지 두 개 (지붕 위 굴뚝 자리)
    w = 3.2 * u
    d.ellipse((60 * u, 6 * u, 76 * u, 22 * u), outline=MUST, width=int(w))
    d.ellipse((69 * u, 6 * u, 85 * u, 22 * u), outline=SAGE, width=int(w))
    return im.resize((size, size), Image.LANCZOS)


def text_c(d, cx, y, t, f, fill):
    d.text((cx - d.textlength(t, font=f) / 2, y), t, font=f, fill=fill)


def pills(d, x, y, f, tags, h):
    for t, c in tags:
        w = d.textlength(t, font=f) + h
        d.rounded_rectangle((x, y, x + w, y + h), h // 2, fill=c)
        d.text((x + h / 2, y + (h - f.size) / 2 - f.size * 0.12), t, font=f, fill="white"); x += w + h * 0.3
    return x


TAGS = [("지원금", SAGE), ("신혼집·청약", NAVY), ("혼수 가전", PINK), ("맞벌이 꿀팁", MUST)]

# 1) 로고 단독 + 프로필(원형 크림 배경)
logo(600).save(OUT / "logo.png")
p = Image.new("RGB", (500, 500), CREAM); p.paste(logo(380), (60, 50), logo(380)); p.save(OUT / "profile_500.png")

# 2) PC 타이틀 966x300
W, H = 966, 300
im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
lg = logo(210); im.paste(lg, (55, 40), lg)
d.text((300, 52), "두리살림 연구소", font=ImageFont.truetype(FB, 62), fill=NAVY)
d.text((303, 138), "신혼부부가 꼭 챙길 돈·집·살림 정보", font=ImageFont.truetype(FB, 30), fill="#5B5B5B")
pills(d, 303, 202, ImageFont.truetype(FB, 22), TAGS, 40)
d.rectangle((0, H - 8, W, H), fill=PINK)
im.save(OUT / "title_966x300_v2.png")

# 3) 모바일 커버: 네이버가 아래 40%를 어둡게 덮고 흰 글씨(블로그명·방문수)를 얹음 → 내용은 위쪽(0~440px)에만
W, H = 1200, 1200
im = Image.new("RGB", (W, H), NAVY); d = ImageDraw.Draw(im)
d.ellipse((120, 70, 440, 390), fill=CREAM)
lg = logo(250); im.paste(lg, (155, 100), lg)
d.text((500, 120), "신혼부부가 꼭 챙길", font=ImageFont.truetype(FB, 58), fill=CREAM)
d.text((500, 205), "돈·집·살림 정보", font=ImageFont.truetype(FB, 80), fill=PINK)
pills(d, 503, 325, ImageFont.truetype(FB, 30), [("지원금", SAGE), ("청약", PINK), ("혼수·살림", MUST)], 50)
for i in range(0, W, 60):  # 아래쪽 은은한 점 무늬
    for j in range(520, H, 60):
        d.ellipse((i + 28, j + 28, i + 32, j + 32), fill="#3A4870")
im.save(OUT / "cover_mobile.png")
print("OK")
