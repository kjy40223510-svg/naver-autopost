"""블로그 통계 수집: 오늘 방문자·전체 방문자·이웃 수·글 수 → stats/history.csv 에 1줄 추가.
매일 23:50 KST 실행 ('오늘'이 하루 방문자 수가 됨)."""
import csv, re, time
from datetime import datetime
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE

num = lambda s: int(s.replace(",", "")) if s else None
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.set_viewport_size({"width": 420, "height": 900})
    page.goto(f"https://m.blog.naver.com/{BLOG_ID}"); time.sleep(6)
    t = page.locator("body").inner_text()
    today = re.search(r"오늘\s*([\d,]+)", t); total = re.search(r"전체\s*([\d,]+)", t)
    nb = re.search(r"([\d,]+)\s*명의\s*이웃", t)
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(f"https://blog.naver.com/PostList.naver?blogId={BLOG_ID}&categoryNo=0&from=postList"); time.sleep(5)
    t2 = page.locator("body").inner_text()
    posts = re.search(r"([\d,]+)\s*개의\s*글", t2)
    # 게시물별 조회수 순위 + 네이버 검색 유입 키워드 (오늘 기준) → 주제 선정 피드백용
    views, kws = [], []
    try:
        page = ctx.new_page()   # 모바일 뷰를 거친 탭 대신 새 탭
        page.goto(f"https://admin.blog.naver.com/{BLOG_ID}/stat/today")
        st = ""
        for _ in range(15):
            time.sleep(2)
            st = chr(10).join(f.evaluate("() => document.body ? document.body.innerText : ''") for f in page.frames)
            if "게시물별 조회수" in st and "유입경로" in st:
                break
        blk = st.split("게시물별 조회수", 1)[1].split("동영상", 1)[0] if "게시물별 조회수" in st else ""
        views = [(m.group(1).strip(), int(m.group(2))) for m in re.finditer(r"^\d+	(.+?)	(\d+)\s*$", blk, re.M)]
        kb = st.split("네이버 검색 상세 유입 경로", 1)[1] if "네이버 검색 상세 유입 경로" in st else ""
        kws = [(m.group(1).strip(), float(m.group(2))) for m in re.finditer(r"^(.+?)	([\d.]+)%\s*$", kb, re.M)][:20]
    except Exception as e:
        print("RANK_ERR", str(e)[:100])
    # 지난 7일 날짜별 글 조회수 (PC가 꺼져 있던 날도 채움) — 통계 내부 API, 읽기만
    back = {}
    try:
        pg = ctx.new_page(); pg.goto(f"https://blog.stat.naver.com/blog/rank/cv/content?blogId={BLOG_ID}"); time.sleep(4)
        from datetime import timedelta
        for i in range(1, 8):
            d_ = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            j = pg.request.get(f"https://blog.stat.naver.com/api/blog/rank/cvContentPc?timeDimension=DATE&startDate={d_}&exclude=",
                               headers={"Referer": pg.url}).json()
            rw = j["result"]["statDataList"][0]["data"]["rows"]
            back[d_] = [(t, int(c)) for t, c in zip(rw.get("title", []), rw.get("cv", [])) if t]
            time.sleep(1)
    except Exception as e:
        print("BACKFILL_ERR", str(e)[:100])
    ctx.close()
row = {"date": datetime.now().strftime("%Y-%m-%d"), "time": datetime.now().strftime("%H:%M"),
       "today": num(today and today.group(1)), "total": num(total and total.group(1)),
       "neighbors": num(nb and nb.group(1)), "posts": num(posts and posts.group(1))}
f = BASE / "stats" / "history.csv"; new = not f.exists()
with f.open("a", encoding="utf-8", newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=list(row)); new and w.writeheader(); w.writerow(row)
print("STATS", row)

d = datetime.now().strftime("%Y-%m-%d")
for name, rows, head in (("post_views.csv", views, ["date", "title", "views"]), ("search_keywords.csv", kws, ["date", "keyword", "share_pct"])):
    f = BASE / "stats" / name; new = not f.exists()
    with f.open("a", encoding="utf-8", newline="") as fp:
        w = csv.writer(fp); new and w.writerow(head)
        for a, b in rows: w.writerow([d, a, b])
print("VIEWS", views[:10], "KEYWORDS", kws[:10])

# 백필: 해당 날짜 기존 줄을 지우고 API 값으로 교체 (오늘 줄은 그대로)
if back:
    f = BASE / "stats" / "post_views.csv"
    keep = [r for r in csv.reader(f.open(encoding="utf-8"))][1:] if f.exists() else []
    keep = [r for r in keep if r and r[0] not in back]
    keep += [[d_, t, c] for d_, rows_ in back.items() for t, c in rows_]
    keep.sort(key=lambda r: r[0])
    with f.open("w", encoding="utf-8", newline="") as fp:
        w = csv.writer(fp); w.writerow(["date", "title", "views"]); w.writerows(keep)
    print("BACKFILL", {k: len(v) for k, v in back.items()})
