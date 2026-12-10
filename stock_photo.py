"""글에 넣을 무료 사진 찾기 (Openverse → StockSnap·rawpixel, CC0 라이선스만 = 상업적 이용·수정 자유, 출처 표기 의무 없음).
저작권 문제 없는 사진만 받는다. 출처는 그래도 본문 끝에 한 줄 남긴다.

사용:
  python stock_photo.py <슬러그> "english query"          # 후보 최대 6장 → posts/img_<슬러그>/cand/ (Read로 눈으로 보고 고른다)
  python stock_photo.py <슬러그> --pick 3                  # 후보 3번을 photo_1.jpg 로 확정 (두 번째는 photo_2.jpg …)
  python stock_photo.py <슬러그> --credit                  # 본문 끝에 넣을 출처 한 줄 출력
검색어는 영어 2~3단어가 잘 걸린다 (예: "wedding couple", "apartment", "calculator", "newborn baby")."""
import json, sys, urllib.parse, urllib.request
from io import BytesIO
from pathlib import Path
from PIL import Image

BASE = Path(__file__).parent
UA = {"User-Agent": "Mozilla/5.0 (blog-photo-helper)"}
SOURCES = ["stocksnap", "rawpixel"]           # 스톡 사진 위주 (위키미디어 보도사진·고문서 제외)
BAN = ("painting", "illustration", "drawing", "engraving", "vintage", "antique", "18", "19th", "(19", "(18", "poster", "nude")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()


def search(q, n=6):
    out = []
    for src in SOURCES:
        qs = urllib.parse.urlencode({"q": q, "license": "cc0", "source": src, "size": "large",
                                     "page_size": 12, "mature": "false"})
        for r in json.loads(get(f"https://api.openverse.org/v1/images/?{qs}")).get("results", []):
            t = (r.get("title") or "").lower()
            if any(b in t for b in BAN) or (r.get("width") or 0) < 1200:
                continue
            out.append(r)
        if len(out) >= n:
            break
    return out[:n]


def save_jpg(data, path, width=1080):
    im = Image.open(BytesIO(data)).convert("RGB")      # 변환 과정에서 원본 메타데이터 제거
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(path, "JPEG", quality=88)


def main():
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    d = BASE / "posts" / f"img_{a[0]}"; cand = d / "cand"; meta = cand / "cand.json"; cred = d / "credits.json"
    if "--pick" in a:
        i = int(a[a.index("--pick") + 1]); c = json.loads(meta.read_text(encoding="utf-8"))[i - 1]
        credits = json.loads(cred.read_text(encoding="utf-8")) if cred.exists() else []
        dst = d / f"photo_{len(credits) + 1}.jpg"
        dst.write_bytes((cand / f"{i}.jpg").read_bytes())
        credits.append({"file": dst.name, "source": c["source"], "title": c["title"], "license": "CC0", "url": c["foreign_landing_url"]})
        cred.write_text(json.dumps(credits, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"<!--IMG: posts/img_{a[0]}/{dst.name}-->"); return
    if "--credit" in a:
        credits = json.loads(cred.read_text(encoding="utf-8")) if cred.exists() else []
        srcs = sorted({"StockSnap" if c["source"] == "stocksnap" else "rawpixel" for c in credits})
        print(f"사진: {', '.join(srcs)} (CC0 무료 이미지)" if srcs else ""); return
    q = " ".join(x for x in a[1:] if not x.startswith("--"))
    cand.mkdir(parents=True, exist_ok=True)
    for f in cand.glob("*.jpg"): f.unlink()
    keep = []
    for r in search(q):
        try:
            save_jpg(get(r["url"]), cand / f"{len(keep) + 1}.jpg", width=960)
            keep.append({k: r.get(k) for k in ("title", "source", "foreign_landing_url", "license")})
        except Exception as e:
            print("skip", r.get("title"), e)
    meta.write_text(json.dumps(keep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"query": q, "candidates": [f"posts/img_{a[0]}/cand/{i + 1}.jpg  {c['title']}" for i, c in enumerate(keep)]},
                     ensure_ascii=False, indent=1))
    if not keep:
        print("NO_PHOTO: 다른 영어 검색어로 다시 시도하거나 사진 없이 진행")


if __name__ == "__main__":
    main()
