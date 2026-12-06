"""로고 그리기 (집 + 하트 + 결혼반지). make_brand.py / make_cards.py 공용."""
from PIL import Image, ImageDraw
NAVY, PINK, SAGE, MUST = "#2E3A59", "#E8A0A8", "#7FA28B", "#E3B04B"
SS = 4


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


