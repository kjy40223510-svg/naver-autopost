"""글에 넣을 사진 찾기 (Openverse: StockSnap·rawpixel·Flickr·Wikimedia 등).
라이선스는 CC0·공개 도메인만 받는다 (상업적 이용·수정 자유, 출처 표기 의무 없음 → 본문에 출처 줄을 쓰지 않는다).
사진별 원본 링크는 credits.json에만 기록해 둔다 (나중에 확인용).

사용:
  python stock_photo.py <슬러그> "english query"        # 후보 6장 → posts/img_<슬러그>/cand/1.jpg… + cand/sheet.jpg(모아보기)
  python stock_photo.py <슬러그> --pick 3                # 후보 3번 확정 → photo_K.jpg (K = 순번)
  python stock_photo.py <슬러그> --row 2 3 4 --labels "병원·약국|마트·온라인몰|아기용품"
                                                        # 확정한 photo_2,3,4 → 1x3 가로 배열 row_N.jpg (아래 짧은 라벨)
검색어는 문단이 말하는 '구체적인 물건·장소·행동'을 영어 1~3단어로 (예: "pharmacy", "supermarket cart", "baby formula")."""
import json, os, re, sys, urllib.parse, urllib.request
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).parent
UA = {"User-Agent": "Mozilla/5.0 (blog-photo-helper)"}
BAN = ("painting", "illustration", "drawing", "engraving", "vintage", "antique", "19th", "(19", "(18",
       "poster", "nude", "clipart", "vector", "logo", "icon", "pattern", "museum", "met ",
       "etching", "faience", "founded", "jar", "lithograph", "print", "photograph of", "unidentified", "collection")
SRC_NAME = {"stocksnap": "StockSnap", "rawpixel": "rawpixel", "flickr": "Flickr", "wikimedia": "Wikimedia Commons"}
if os.path.exists("C:/Windows/Fonts/malgunbd.ttf"):
    FONT = "C:/Windows/Fonts/malgunbd.ttf"
else:
    FONT = "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()


def search(q, n=6):
    """출처별로 따로 검색해 섞는다 (한 출처의 옛 소장품 사진이 결과를 독차지하지 않게)."""
    per = {"stocksnap": 2, "flickr": 3, "rawpixel": 2, "wikimedia": 1}
    out = []
    for src, k in per.items():
        qs = urllib.parse.urlencode({"q": q, "license": "cc0,pdm", "source": src, "size": "large",
                                     "page_size": 20, "mature": "false"})
        try:
            res = json.loads(get(f"https://api.openverse.org/v1/images/?{qs}")).get("results", [])
        except Exception:
            continue
        got = 0
        for r in res:
            t = (r.get("title") or "").lower()
            if any(b in t for b in BAN) or any(ch.isdigit() for ch in t[:4]) or re.search(r"\b1[5-9]\d\d\b", t):
                continue
            if (r.get("width") or 0) < 1000 or (r.get("height") or 0) < 600:
                continue
            out.append(r); got += 1
            if got >= k: break
    return out[:n]


def save_jpg(data, path, width=1080):
    im = Image.open(BytesIO(data)).convert("RGB")      # 다시 저장하며 원본 메타데이터 제거
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(path, "JPEG", quality=88)


def cover(im, w, h):
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def row(d, nums, labels):
    """1x3(또는 1x2) 가로 배열. 흰 여백 + 아래 짧은 라벨."""
    tw, th, gap, lab = 340, 340, 14, 64 if labels else 0
    W = len(nums) * tw + (len(nums) + 1) * gap
    H = th + 2 * gap + lab
    canvas = Image.new("RGB", (W, H), "white"); dr = ImageDraw.Draw(canvas)
    f = ImageFont.truetype(FONT, 28)
    for i, n in enumerate(nums):
        x = gap + i * (tw + gap)
        canvas.paste(cover(Image.open(d / f"photo_{n}.jpg").convert("RGB"), tw, th), (x, gap))
        if labels:
            t = labels[i]; w = dr.textlength(t, font=f)
            dr.text((x + (tw - w) / 2, gap + th + 14), t, font=f, fill="#3a3a3a")
    k = len(list(d.glob("row_*.jpg"))) + 1
    out = d / f"row_{k}.jpg"; canvas.save(out, "JPEG", quality=90)
    return out


def credit_html(credits):
    if not credits:
        return ""
    items = []
    for i, c in enumerate(credits, 1):
        lic = "CC0" if c["license"] in ("cc0", "CC0") else ("공개 도메인" if c["license"] == "pdm" else f"CC BY {c.get('license_version', '')}".strip())
        who = f"{c['creator']} / " if c.get("creator") else ""
        items.append(f'{i}. <a href="{c["url"]}">{c["title"]}</a> — {who}{SRC_NAME.get(c["source"], c["source"])} ({lic})')
    return '<p><span style="color:#999999">📷 사진 출처<br>' + "<br>".join(items) + "</span></p>"


def main():
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    d = BASE / "posts" / f"img_{a[0]}"; cand = d / "cand"; meta = cand / "cand.json"; cred = d / "credits.json"
    credits = json.loads(cred.read_text(encoding="utf-8")) if cred.exists() else []
    if "--pick" in a:
        i = int(a[a.index("--pick") + 1]); c = json.loads(meta.read_text(encoding="utf-8"))[i - 1]
        dst = d / f"photo_{len(credits) + 1}.jpg"
        dst.write_bytes((cand / f"{i}.jpg").read_bytes())
        credits.append({"file": dst.name, "source": c["source"], "title": c["title"], "creator": c.get("creator") or "",
                        "license": c["license"], "license_version": c.get("license_version") or "", "url": c["foreign_landing_url"]})
        cred.write_text(json.dumps(credits, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"<!--IMG: posts/img_{a[0]}/{dst.name}-->  ({c['title']} / {c.get('creator') or '-'} / {c['license']})"); return
    if "--row" in a:
        j = a.index("--row"); nums = []
        for x in a[j + 1:]:
            if not x.isdigit(): break
            nums.append(int(x))
        labels = a[a.index("--labels") + 1].split("|") if "--labels" in a else []
        out = row(d, nums, labels)
        print(f"<!--IMG: posts/img_{a[0]}/{out.name}-->"); return
    if "--credit" in a:
        print(credit_html(credits)); return
    q = " ".join(x for x in a[1:] if not x.startswith("--"))
    cand.mkdir(parents=True, exist_ok=True)
    for f in cand.glob("*.jpg"): f.unlink()
    keep = []
    for r in search(q):
        try:
            save_jpg(get(r["url"]), cand / f"{len(keep) + 1}.jpg", width=960)
            keep.append({k: r.get(k) for k in ("title", "creator", "source", "foreign_landing_url", "license", "license_version")})
        except Exception as e:
            print("skip", r.get("title"), e)
    meta.write_text(json.dumps(keep, ensure_ascii=False, indent=1), encoding="utf-8")
    if keep:   # 모아보기 한 장 (Read로 한 번에 확인)
        sheet = Image.new("RGB", (960, 426), "white"); dr = ImageDraw.Draw(sheet); f = ImageFont.truetype(FONT, 26)
        for i in range(len(keep)):
            x, y = (i % 3) * 320, (i // 3) * 213
            sheet.paste(cover(Image.open(cand / f"{i + 1}.jpg").convert("RGB"), 320, 213), (x, y))
            dr.rectangle((x, y, x + 34, y + 34), fill="black"); dr.text((x + 9, y + 1), str(i + 1), font=f, fill="white")
        sheet.save(cand / "sheet.jpg", quality=85)
    print(json.dumps({"query": q, "sheet": f"posts/img_{a[0]}/cand/sheet.jpg",
                      "candidates": [f"{i + 1}. {c['title']} ({c['source']}, {c['license']})" for i, c in enumerate(keep)]},
                     ensure_ascii=False, indent=1))
    if not keep:
        print("NO_PHOTO: 다른 영어 검색어로 다시 시도하거나 사진 없이 진행")


if __name__ == "__main__":
    main()
