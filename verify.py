import time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.goto(f"https://blog.naver.com/{BLOG_ID}/224505832773"); time.sleep(6)
    fr = page.frame(name="mainFrame")
    txt = fr.evaluate("() => document.body.innerText")
    o = open(BASE/"debug"/"verify.txt","w",encoding="utf-8")
    o.write(txt[:6000])
    o.write("\nIMAGES=%d\n" % fr.locator(".se-main-container .se-image").count())
    page.goto(f"https://blog.naver.com/{BLOG_ID}"); time.sleep(6)
    page.screenshot(path=str(BASE/"debug"/"home_final.png"))
    ctx.close()
