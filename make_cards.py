"""카드 이미지 생성기. 사용: python make_cards.py spec.json
spec 예:
{
 "out": "posts/img_슬러그",
 "thumbnail": {"line1": "2027 혼인지원금", "big": "100만원", "line3": "12월 vs 1월", "line4": "혼인신고, 언제가 유리할까?"},
 "compare": {"title": "A vs B", "header": ["", "A", "B"], "rows": [["대상", "..", ".."]], "note": "* 기준"},
 "checklist": {"title": "체크리스트", "items": ["..", "..", ".."], "note": "2026.12.6 기준"}
}
  "category": "지원금 정책",   ← 썸네일 색 테마 (카테고리명)
 "steps": {"title": "신청 방법", "items": [["복지로 접속", "온라인 신청 메뉴"], ["서류 제출", "출생증명서 등"], ["지급", "매월 25일"]], "note": "..."}
thumbnail/compare/checklist/steps 중 있는 것만 만든다 (01_thumbnail.png, 02_compare.png, 03_checklist.png, 04_steps.png)."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).parent
import os as _os
if _os.path.exists("C:/Windows/Fonts/malgun.ttf"):
    F, FB = "C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgunbd.ttf"
else:  # 리눅스(GitHub Actions): fonts-nanum
    F, FB = "/usr/share/fonts/truetype/nanum/NanumGothic.ttf", "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"
CREAM, NAVY, SAGE, PINK, GRAY, MUST = "#FBF7F2", "#2E3A59", "#7FA28B", "#E8A0A8", "#6B6B6B", "#E3B04B"
THEME = {"지원금 정책": SAGE, "신혼집 청약": NAVY, "혼수 가전 비교": PINK, "맞벌이 시간 절약": MUST,
         "출산·육아 지원금": "#6FA8C7", "신혼부부 대출": "#8E7CB8", "웨딩 준비": PINK,
         "신혼여행": "#4FA3A5", "결혼 비용·예산": "#D9A05B", "세금·연말정산": "#5B7DB1", "신혼집 꾸미기": "#B5838D",
         "연말정산·세금": "#C8302B", "연금·건강보험": "#2F7D5B", "지원금·청약": "#C98F1F"}  # 새 블로그(30초 돈꿀팁)
ACCENT = PINK
W = H = 1080
BRAND = _os.environ.get("CARD_BRAND") or "두리살림 연구소"  # 새 블로그는 CARD_BRAND·CARD_LOGO(이미지 파일)로 바꿔 씀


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


def thumbnail(s, out, cat=""):
    from brand_logo import logo
    acc = THEME.get(cat, PINK)
    im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 150), fill=acc)
    if cat:
        center(d, 42, cat, 56, "white", True)
    center(d, 230, s.get("line1", ""), 92, NAVY, True)
    center(d, 360, s.get("big", ""), 150, acc if acc not in (MUST, PINK) else "#D9707F" if acc == PINK else "#C98F1F", True)
    center(d, 575, s.get("line3", ""), 76, NAVY, True)
    center(d, 680, s.get("line4", ""), 54, NAVY)
    lg = Image.open(_os.environ["CARD_LOGO"]).convert("RGBA").resize((110, 110)) if _os.environ.get("CARD_LOGO") else logo(110); fb = ImageFont.truetype(FB, 42)
    tw = 110 + 18 + d.textlength(BRAND, font=fb); x0 = (W - tw) / 2
    im.paste(lg, (int(x0), 840), lg)
    d.text((x0 + 128, 868), BRAND, font=fb, fill=NAVY)
    d.rectangle((0, H - 14, W, H), fill=acc)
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


def steps(s, out, cat=""):
    acc = THEME.get(cat, SAGE)
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    center(d, 90, s["title"], 70, NAVY, True)
    items = s["items"][:4]; n = len(items)
    gap = 640 / n; y0 = 250
    for i, it in enumerate(items):
        head, sub = (it + [""])[:2] if isinstance(it, list) else (it, "")
        y = y0 + i * gap; cy = y + gap / 2 - 30
        d.ellipse((100, cy - 55, 210, cy + 55), fill=acc)
        f = ImageFont.truetype(FB, 60); t = str(i + 1)
        d.text((155 - d.textlength(t, font=f) / 2, cy - 38), t, font=f, fill="white")
        if i < n - 1:
            d.line((155, cy + 60, 155, cy + gap - 60), fill="#DDD6CE", width=6)
        fh = fit(d, head, 50, W - 260 - 80, True)
        d.text((260, cy - (40 if sub else 28)), head, font=fh, fill=NAVY)
        if sub:
            fs = fit(d, sub, 36, W - 260 - 80)
            d.text((262, cy + 22), sub, font=fs, fill=GRAY)
    if s.get("note"):
        center(d, H - 110, s["note"], 32, GRAY)
    im.save(out / "04_steps.png")


if __name__ == "__main__":
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = BASE / spec["out"]; out.mkdir(parents=True, exist_ok=True)
    cat = spec.get("category", "")
    if "thumbnail" in spec: thumbnail(spec["thumbnail"], out, cat)
    if "compare" in spec: compare(spec["compare"], out)
    if "checklist" in spec: checklist(spec["checklist"], out)
    if "steps" in spec: steps(spec["steps"], out, cat)
    print("CARDS_OK", out)
