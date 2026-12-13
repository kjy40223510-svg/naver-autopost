"""네이버 블로그 검색 노출 확인: 발행 글 제목을 그대로 블로그 탭에 검색해 우리 글이 나오는지 본다.
사용: python index_check.py   → O/X, 순위, 노출 수 출력 + stats/index_check.csv 누적"""
import csv, re, time, datetime, html as H, glob, urllib.parse, urllib.request
from pathlib import Path
BASE = Path(__file__).parent; BLOG = "two-of-us-wedding"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36"}
rows = [r for r in csv.DictReader((BASE / "posts/log.csv").open(encoding="utf-8-sig")) if r["status"] == "PUBLISHED" and r["url"]]
seen, out = set(), []
# 본문 문장 검색 = 네이버 검색에 '등록'됐는지 (순위와 별개). 안 나오면 검색 누락.
drafts = {}
for fp_ in sorted(glob.glob(str(BASE / "posts/2026*.html"))):
    t = open(fp_, encoding="utf-8", errors="ignore").read(); m = re.search(r"<!--TITLE:\s*(.*?)\s*-->", t)
    if m: drafts[m.group(1)] = t
def probe(title):
    t = drafts.get(title)
    if not t: return ""
    b = H.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<!--.*?-->", "", t, flags=re.S))))
    ss = [x.strip() for x in re.split(r"(?<=[.요다])\s", b) if 25 < len(x.strip()) < 60]
    return ss[len(ss) // 2] if ss else ""
body_rows = []
for r in rows:
    no = r["url"].rstrip("/").split("/")[-1]
    if no in seen: continue
    seen.add(no)
    h = urllib.request.urlopen(urllib.request.Request("https://search.naver.com/search.naver?ssc=tab.blog.all&query=" + urllib.parse.quote(r["title"]), headers=UA), timeout=20).read().decode("utf-8", "ignore")
    ids = []; [ids.append(i) for i in re.findall(r'blog\.naver\.com/([A-Za-z0-9_-]+)/\d+', h) if i not in ids]
    rank = ids.index(BLOG) + 1 if BLOG in ids else 0
    sent = probe(r["title"]); idx = ""
    if sent:
        time.sleep(1.2)
        hb = urllib.request.urlopen(urllib.request.Request("https://search.naver.com/search.naver?ssc=tab.blog.all&query=" + urllib.parse.quote('"' + sent + '"'), headers=UA), timeout=20).read().decode("utf-8", "ignore")
        idx = 1 if BLOG in hb else 0
        body_rows.append((datetime.date.today().isoformat(), r["date"], no, idx, r["title"]))
    out.append((r["date"], no, rank, r["title"])); print("O" if rank else "X", rank or "-", "등록" if idx == 1 else ("누락" if idx == 0 else "?"), r["date"], r["title"][:40], flush=True)
    time.sleep(1.2)
n = sum(1 for o in out if o[2]); print(f"검색 노출 {n}/{len(out)}")
f = BASE / "stats/index_check.csv"; new = not f.exists()
with f.open("a", encoding="utf-8", newline="") as fp:
    w = csv.writer(fp)
    if new: w.writerow(["checked", "post_date", "logno", "rank", "title"])
    for o in out: w.writerow([datetime.date.today().isoformat(), *o])

n2 = sum(1 for b in body_rows if b[3]); print(f"검색 등록(본문 문장) {n2}/{len(body_rows)}")
f = BASE / "stats/index_body.csv"; new = not f.exists()
with f.open("a", encoding="utf-8", newline="") as fp:
    w = csv.writer(fp)
    if new: w.writerow(["checked", "post_date", "logno", "indexed", "title"])
    w.writerows(body_rows)
