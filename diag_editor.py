"""CI 진단: 로그인 후 글쓰기 화면이 뜨는지 확인하고 화면 캡처를 debug/에 남긴다 (글은 쓰지 않음)."""
import time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page, wait_sec=60)
    (BASE / "debug").mkdir(exist_ok=True)
    page.goto(f"https://blog.naver.com/{BLOG_ID}?Redirect=Write&"); time.sleep(15)
    page.screenshot(path=str(BASE / "debug/diag_write.png"))
    print("URL", page.url); print("FRAMES", [f.name + " " + f.url[:80] for f in page.frames])
    print("TEXT", page.locator("body").inner_text()[:800].replace("\n", " / "))
    ctx.close()
