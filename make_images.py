"""혼인지원금 글용 카드 이미지 3장 생성 (직접 그린 그래픽)."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

OUT = Path(__file__).parent / "posts" / "img_2027_혼인지원금"
OUT.mkdir(parents=True, exist_ok=True)
F = "C:/Windows/Fonts/malgun.ttf"; FB = "C:/Windows/Fonts/malgunbd.ttf"
font = lambda s, b=False: ImageFont.truetype(FB if b else F, s)
CREAM, NAVY, SAGE, PINK, GRAY = "#FBF7F2", "#2E3A59", "#7FA28B", "#E8A0A8", "#6B6B6B"
W = H = 1080


def center(d, y, text, f, fill):
    w = d.textlength(text, font=f); d.text(((W - w) / 2, y), text, font=f, fill=fill)


# 1) 대표 썸네일
im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
d.rounded_rectangle((70, 70, W - 70, H - 70), 40, outline=PINK, width=6)
center(d, 210, "2027 혼인지원금", font(96, True), NAVY)
center(d, 340, "100만원", font(150, True), PINK)
center(d, 560, "12월 vs 1월", font(80, True), NAVY)
center(d, 670, "혼인신고, 언제가 유리할까?", font(56), NAVY)
d.rounded_rectangle((300, 820, W - 300, 900), 40, fill=SAGE)
center(d, 832, "두리살림 연구소", font(44, True), "white")
im.save(OUT / "01_thumbnail.png")

# 2) 비교표 카드
im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
center(d, 80, "혼인세액공제 vs 혼인지원금", font(64, True), NAVY)
rows = [("", "혼인세액공제", "2027 혼인지원금"),
        ("대상", "2024~2026 신고", "2027.1.1 이후 신고"),
        ("금액", "1인 50만원 공제", "1인 50만원 현금"),
        ("조건", "낸 세금 안에서만", "나이·소득 무관*"),
        ("시기", "연말정산·종소세", "2027 하반기 예정"),
        ("횟수", "생애 1회", "생애 1회")]
x = [70, 240, 640]; y0 = 220; rh = 120
for i, r in enumerate(rows):
    y = y0 + i * rh
    if i == 0:
        d.rectangle((x[1], y, 630, y + rh - 10), fill=SAGE); d.rectangle((640, y, W - 60, y + rh - 10), fill=PINK)
    else:
        d.line((70, y - 5, W - 70, y - 5), fill="#E5E0DA", width=2)
    for j, cell in enumerate(r):
        f = font(40, True) if (i == 0 or j == 0) else font(37)
        c = "white" if i == 0 else (NAVY if j == 0 else "#333333")
        d.text((x[j] + 10, y + 30), cell, font=f, fill=c)
d.text((80, H - 110), "* 정부안 기준 · 세부 내용은 법령 정비 후 확정", font=font(32), fill=GRAY)
im.save(OUT / "02_compare.png")

# 3) 체크리스트 카드
im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
center(d, 110, "혼인신고 전 체크리스트", font(72, True), NAVY)
items = ["두 사람 각각 결정세액 50만원 이상?", "지원금, 하반기까지 기다려도 OK?", "대출·청약 계획에 영향은 없을까?"]
for i, t in enumerate(items):
    y = 330 + i * 200
    d.rounded_rectangle((90, y, W - 90, y + 150), 30, fill="white", outline=SAGE, width=4)
    d.rounded_rectangle((130, y + 45, 190, y + 105), 10, outline=SAGE, width=6)
    d.line((142, y + 75, 158, y + 92), fill=PINK, width=8); d.line((158, y + 92, 182, y + 55), fill=PINK, width=8)
    d.text((225, y + 48), t, font=font(42, True), fill=NAVY)
center(d, H - 140, "2026.12.6 기준 · 공식 발표 꼭 확인하세요", font(36), GRAY)
im.save(OUT / "03_checklist.png")
print("OK", list(OUT.iterdir()))
