"""카드 이미지 생성기. 사용: python make_cards.py spec.json
spec 예:
{
 "out": "posts/img_슬러그",
 "thumbnail": {"line1": "2027 혼인지원금", "big": "100만원", "line3": "12월 vs 1월", "line4": "혼인신고, 언제가 유리할까?"},
 "compare": {"title": "A vs B", "header": ["", "A", "B"], "rows": [["대상", "..", ".."]], "note": "* 기준"},
 "checklist": {"title": "체크리스트", "items": ["..", "..", ".."], "note": "2026.12.6 기준"}
}
thumbnail/compare/checklist 중 있는 것만 만든다 (01_thumbnail.png, 02_compare.png, 03_checklist.png)."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).parent
import os as _os
if _os.path.exists("C:/Windows/Fonts/malgun.ttf"):
    F, FB = "C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgunbd.ttf"
else:  # 리눅스(GitHub Actions): fonts-nanum
    F, FB = "/usr/share/fonts/truetype/nanum/NanumGothic.ttf", "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"
CREAM, NAVY, SAGE, PINK, GRAY = "#FBF7F2", "#2E3A59", "#7FA28B", "#E8A0A8", "#6B6B6B"
W = H = 1080
BRAND = "두리살림 연구소"


def fit(d, text, size, maxw, bold=False, minsize=22):
    while size > minsize:
        f = ImageFont.truetype(FB if bold else F, size)
        if d.textlength(text, font=f) <= maxw:
            return f
        size -= 2
    return ImageFont.truetype(FB if bold else F, minsize)


def center(d, y, text, size, fill, bold=False, maxw=W - 200):
    f = fit(d, text, size, maxw, bold)
    d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)


def thumbnail(s, out):
    im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
    d.rounded_rectangle((70, 70, W - 70, H - 70), 40, outline=PINK, width=6)
    center(d, 210, s.get("line1", ""), 96, NAVY, True)
    center(d, 340, s.get("big", ""), 150, PINK, True)
    center(d, 560, s.get("line3", ""), 80, NAVY, True)
    center(d, 670, s.get("line4", ""), 56, NAVY)
    d.rounded_rectangle((300, 820, W - 300, 900), 40, fill=SAGE)
    center(d, 832, BRAND, 44, "white", True)
    im.save(out / "01_thumbnail.png")


def compare(s, out):
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    center(d, 80, s["title"], 64, NAVY, True)
    rows = [s["header"]] + s["rows"]
    rh = min(120, int(700 / len(rows)))
    x = [70, 240, 645]; widths = [160, 390, 365]; y0 = 220
    for i, r in enumerate(rows):
        y = y0 + i * rh
        if i == 0:
            d.rectangle((x[1], y, 635, y + rh - 10), fill=SAGE); d.rectangle((645, y, W - 60, y + rh - 10), fill=PINK)
        else:
            d.line((70, y - 5, W - 70, y - 5), fill="#E5E0DA", width=2)
        for j, cell in enumerate(r[:3]):
            bold = i == 0 or j == 0
            f = fit(d, cell, 40 if bold else 37, widths[j] - 20, bold)
            c = "white" if i == 0 else (NAVY if j == 0 else "#333333")
            d.text((x[j] + 10, y + (rh - 10 - f.size) / 2 - 4), cell, font=f, fill=c)
    if s.get("note"):
        d.text((80, H - 110), s["note"], font=fit(d, s["note"], 32, W - 160), fill=GRAY)
    im.save(out / "02_compare.png")


def checklist(s, out):
    im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
    center(d, 110, s["title"], 72, NAVY, True)
    items = s["items"][:4]
    gap = 200 if len(items) <= 3 else 150
    for i, t in enumerate(items):
        y = 330 + i * gap; bh = gap - 50
        d.rounded_rectangle((90, y, W - 90, y + bh), 30, fill="white", outline=SAGE, width=4)
        cy = y + bh / 2
        d.rounded_rectangle((130, cy - 30, 190, cy + 30), 10, outline=SAGE, width=6)
        d.line((142, cy, 158, cy + 17), fill=PINK, width=8); d.line((158, cy + 17, 182, cy - 20), fill=PINK, width=8)
        f = fit(d, t, 42, W - 90 - 225 - 30, True)
        d.text((225, cy - f.size / 2 - 6), t, font=f, fill=NAVY)
    if s.get("note"):
        center(d, H - 140, s["note"], 36, GRAY)
    im.save(out / "03_checklist.png")


if __name__ == "__main__":
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = BASE / spec["out"]; out.mkdir(parents=True, exist_ok=True)
    for k, fn in (("thumbnail", thumbnail), ("compare", compare), ("checklist", checklist)):
        if k in spec:
            fn(spec[k], out)
    print("CARDS_OK", out)
