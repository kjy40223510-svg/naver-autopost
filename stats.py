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
    ctx.close()
row = {"date": datetime.now().strftime("%Y-%m-%d"), "time": datetime.now().strftime("%H:%M"),
       "today": num(today and today.group(1)), "total": num(total and total.group(1)),
       "neighbors": num(nb and nb.group(1)), "posts": num(posts and posts.group(1))}
f = BASE / "stats" / "history.csv"; new = not f.exists()
with f.open("a", encoding="utf-8", newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=list(row)); new and w.writeheader(); w.writerow(row)
print("STATS", row)
