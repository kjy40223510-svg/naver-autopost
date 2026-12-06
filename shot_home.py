import time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.goto(f"https://blog.naver.com/{BLOG_ID}"); time.sleep(6)
    page.screenshot(path=str(BASE/"debug"/"home_title.png"))
    ctx.close()
