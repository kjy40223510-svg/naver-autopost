"""블로그 새 글 → 인스타그램(@duri_salim_lab) 카드 캐러셀 게시. 메타 공식 Instagram API만 사용 (비밀번호 로그인 없음).
사용: python ig_post.py            # 아직 인스타에 안 올린 최신 블로그 글 1개 게시 (하루 2개·3시간 간격)
      python ig_post.py --dry      # 캡션·이미지 준비만 하고 게시 안 함
      python ig_post.py --check    # 토큰·계정 연결 확인만
필요한 환경변수(GitHub Secrets): IG_ACCESS_TOKEN, IG_USER_ID
이미지는 공개 저장소에 JPG로 커밋한 뒤 raw.githubusercontent.com 주소로 넘긴다 (별도 이미지 호스팅 불필요).
토큰·권한·정책 오류가 나면 posts/IG_PAUSED.txt를 만들고 멈춘다 → 원인 확인 후 파일을 지우면 재개."""
import csv, json, os, re, subprocess, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image

BASE = Path(__file__).parent
POSTS = BASE / "posts"
IG_LOG = POSTS / "ig_log.csv"
PAUSE = POSTS / "IG_PAUSED.txt"
API = "https://graph.facebook.com/v27.0"
REPO_RAW = "https://raw.githubusercontent.com/kjy40223510-svg/naver-autopost/main"
USERNAME = "duri_salim_lab"
MAX_PER_DAY, MIN_GAP_H = 2, 3
DRY, CHECK = "--dry" in sys.argv, "--check" in sys.argv


class ApiError(RuntimeError):
    pass


def call(method, path, **params):
    token = os.environ.get("IG_ACCESS_TOKEN", "")
    data = urllib.parse.urlencode(params).encode() if method == "POST" else None
    url = f"{API}/{path}" + ("" if method == "POST" else "?" + urllib.parse.urlencode(params))
    req = urllib.request.Request(url, data=data, method=method, headers={"Authorization": f"Bearer {token}"})
    try:
        js = json.loads(urllib.request.urlopen(req, timeout=60).read())
    except urllib.error.HTTPError as e:
        js = json.loads(e.read() or b"{}")
    if "error" in js:
        err = js["error"]
        msg = f"{err.get('code')}/{err.get('error_subcode')} {str(err.get('message', ''))[:200]}"
        if err.get("code") in (4, 9, 10, 17, 25, 32, 102, 190, 200, 368, 613):
            PAUSE.write_text(f"{datetime.now():%Y-%m-%d %H:%M} {msg}\n원인을 확인한 뒤 이 파일을 지우면 재개됩니다.\n", encoding="utf-8")
        raise ApiError(msg)
    return js


def connect():
    uid = os.environ.get("IG_USER_ID", "")
    if not (uid and os.environ.get("IG_ACCESS_TOKEN")):
        raise SystemExit("IG_SKIP: IG_ACCESS_TOKEN / IG_USER_ID 시크릿이 아직 없습니다.")
    me = call("GET", uid, fields="username")
    if me.get("username") != USERNAME:
        raise SystemExit(f"IG_SKIP: 토큰 계정 불일치 ({me.get('username')})")
    return uid


def ig_rows():
    return list(csv.DictReader(IG_LOG.open(encoding="utf-8"))) if IG_LOG.exists() else []


def pace_ok(rows, now):
    done = [datetime.fromisoformat(r["at"]) for r in rows if r["status"] == "POSTED"]
    if sum(d.date() == now.date() for d in done) >= MAX_PER_DAY:
        return f"오늘 인스타 한도 {MAX_PER_DAY}개 도달"
    if done and now - max(done) < timedelta(hours=MIN_GAP_H):
        return f"직전 게시 후 {MIN_GAP_H}시간 미만"
    return ""


def find_draft(title):
    for f in sorted(POSTS.glob("2*.html"), reverse=True):
        raw = f.read_text(encoding="utf-8")
        m = re.search(r"<!--TITLE:\s*(.*?)-->", raw)
        if m and m.group(1).strip() == title.strip():
            return f, raw
    return None, None


def next_post(rows):
    done = {r["blog_url"] for r in rows}
    log = POSTS / "log.csv"
    pubs = [r for r in csv.DictReader(log.open(encoding="utf-8-sig")) if r["status"] == "PUBLISHED" and r["url"] not in done]
    # 최근 2일 글만 (오래된 글을 몰아서 올리지 않음), 최신 글 우선
    cutoff = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")
    for r in sorted(pubs, key=lambda r: (r["date"], r["time"]), reverse=True):
        if r["date"] < cutoff:
            break
        f, raw = find_draft(r["title"])
        if f:
            return r, f, raw
    return None, None, None


def strip(s):
    s = re.sub(r"<br\s*/?>", "\n", s)
    return re.sub(r"\s+\n", "\n", re.sub(r"<[^>]+>", "", s)).strip()


def caption(row, raw):
    title = row["title"]
    tags = [t.strip() for t in (re.search(r"<!--TAGS:\s*(.*?)-->", raw) or [0, ""])[1].split(",") if t.strip()]
    q = re.search(r"<blockquote>(.*?)</blockquote>", raw, re.S)
    bullets = [strip(p) for p in re.findall(r"<p>(.*?)</p>", q.group(1), re.S)] if q else []
    base = re.findall(r"※\s*(\d{4}년\s*\d{1,2}월\s*\d{1,2}일\s*기준)", raw)
    lines = [f"📌 {title}", ""] + [b for b in bullets if b][:4]
    lines += ["", "👉 자세한 조건·신청 방법은 프로필 링크의 네이버 블로그 '두리살림 연구소'에서 확인하세요.",
              "💾 필요할 때 다시 보려면 저장해 두세요!"]
    if base:
        lines += ["", f"※ {base[-1]} · 세부 내용은 공식 발표를 꼭 확인하세요."]
    hs = []
    for t in tags[:6] + ["신혼부부", "결혼준비", "두리살림연구소"]:
        h = "#" + re.sub(r"[^0-9A-Za-z가-힣_]", "", t)
        if len(h) > 1 and h not in hs:
            hs.append(h)
    lines += ["", " ".join(hs[:9])]
    return "\n".join(lines)[:2100]


def to_jpgs(f, raw):
    imgs = [BASE / p.strip() for p in re.findall(r"<!--IMG:\s*(.*?)-->", raw)]
    imgs = [p for p in imgs if p.exists()][:10]
    out = POSTS / "ig" / f.stem
    out.mkdir(parents=True, exist_ok=True)
    jpgs = []
    for i, p in enumerate(imgs, 1):
        im = Image.open(p).convert("RGB")
        w, h = im.size   # 인스타 허용 비율 4:5 ~ 1.91:1 → 벗어나면 흰 여백으로 맞춤
        r = w / h
        if r < 0.8 or r > 1.91:
            W, H = (w, int(w / 1.91)) if r > 1.91 else (int(h * 0.8), h)
            W, H = max(W, w), max(H, h)
            c = Image.new("RGB", (W, H), "white"); c.paste(im, ((W - w) // 2, (H - h) // 2)); im = c
        j = out / f"{i}.jpg"
        im.save(j, "JPEG", quality=90)
        jpgs.append(j)
    return jpgs


def git(*args):
    return subprocess.run(["git", *args], cwd=BASE, capture_output=True, text=True)


def push(msg):
    if not os.environ.get("CI"):
        return
    git("add", "posts")
    if git("diff", "--cached", "--quiet").returncode:
        git("commit", "-m", msg)
        for _ in range(3):
            git("pull", "--rebase")
            if git("push").returncode == 0:
                return
            time.sleep(5)
        raise SystemExit("IG_FAIL: git push 실패")


def wait_ready(cid):
    for _ in range(20):
        s = call("GET", cid, fields="status_code").get("status_code")
        if s == "FINISHED":
            return
        if s in ("ERROR", "EXPIRED"):
            raise ApiError(f"미디어 처리 실패: {s}")
        time.sleep(10)
    raise ApiError("미디어 처리 시간 초과")


def log_row(row, f, status, extra=""):
    new = not IG_LOG.exists()
    with IG_LOG.open("a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["at", "blog_url", "file", "status", "ig_url"])
        w.writerow([datetime.now().isoformat(timespec="minutes"), row["url"], f.name, status, extra])


def main():
    if PAUSE.exists():
        raise SystemExit(f"IG_PAUSED: {PAUSE.read_text(encoding='utf-8').splitlines()[0]}")
    if CHECK:
        print("IG_OK", connect()); return
    rows = ig_rows()
    why = pace_ok(rows, datetime.now())
    if why and not DRY:
        print("IG_SKIP:", why); return
    row, f, raw = next_post(rows)
    if not row:
        print("IG_SKIP: 인스타에 올릴 새 블로그 글 없음"); return
    cap = caption(row, raw)
    jpgs = to_jpgs(f, raw)
    print(f"IG 대상: {row['title']} / 이미지 {len(jpgs)}장\n--- caption ---\n{cap}\n---------------")
    if DRY:
        return
    if len(jpgs) < 2:
        raise SystemExit("IG_SKIP: 카드 이미지 2장 미만")
    uid = connect()
    push(f"ig: images {f.stem}")
    urls = [f"{REPO_RAW}/{j.relative_to(BASE).as_posix()}" for j in jpgs]
    for u in urls:   # raw 주소가 열릴 때까지 대기
        for _ in range(12):
            try:
                if urllib.request.urlopen(u, timeout=20).status == 200:
                    break
            except Exception:
                time.sleep(10)
    try:
        kids = [call("POST", f"{uid}/media", image_url=u, is_carousel_item="true")["id"] for u in urls]
        for k in kids:
            wait_ready(k)
        parent = call("POST", f"{uid}/media", media_type="CAROUSEL", children=",".join(kids), caption=cap)["id"]
        wait_ready(parent)
        mid = call("POST", f"{uid}/media_publish", creation_id=parent)["id"]
        link = call("GET", mid, fields="permalink").get("permalink", "")
    except ApiError as e:
        log_row(row, f, "FAILED", str(e)[:150]); push(f"ig: failed {f.stem}")
        raise SystemExit(f"IG_FAIL: {e}")
    log_row(row, f, "POSTED", link); push(f"ig: posted {f.stem}")
    print("IG_POSTED", link)


if __name__ == "__main__":
    main()
