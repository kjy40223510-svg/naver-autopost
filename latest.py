"""블로그 최신 글 목록(제목·logNo) 확인용."""
import re, time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.goto(f"https://blog.naver.com/PostList.naver?blogId={BLOG_ID}&categoryNo=0&from=postList"); time.sleep(5)
    links = page.evaluate("() => Array.from(document.querySelectorAll('a')).map(a => [a.innerText.trim().slice(0,60), a.href]).filter(x => /logNo=\d+/.test(x[1]) && x[0])")
    seen = set()
    out = open(BASE/"debug"/"latest.txt","w",encoding="utf-8")
    for t, h in links:
        n = re.search(r"logNo=(\d+)", h).group(1)
        if n not in seen: seen.add(n); out.write(f"{n}\t{t}\n")
    ctx.close()
