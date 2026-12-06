import sys, time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BASE
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.goto("https://admin.blog.naver.com/two-of-us-wedding/config/blog"); time.sleep(4)
    out = open(BASE/"debug"/"links.txt", "w", encoding="utf-8")
    for f in page.frames:
        if "naver.com" not in f.url: continue
        for t, h in f.evaluate("() => Array.from(document.querySelectorAll('a')).map(a => [(a.innerText||'').trim().slice(0,25), a.getAttribute('href')||''])"):
            if t and ("admin" in h or h.startswith("/") or "Admin" in h): out.write(f"{t}\t{h}\n")
    ctx.close()
