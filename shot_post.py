"""발행된 글 확인: python shot_post.py LOGNO → debug/post_LOGNO_*.png + 요소 개수 출력"""
import sys, time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
no = sys.argv[1]
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.set_viewport_size({"width": 1100, "height": 1400})
    page.goto(f"https://blog.naver.com/PostView.naver?blogId={BLOG_ID}&logNo={no}"); time.sleep(6)
    c = lambda s: page.locator(".se-main-container " + s).count()
    print("images", c(".se-image"), "stickers", c(".se-sticker"), "quotes", c(".se-quotation"), "lines", c(".se-horizontalLine"),
          "underline", c("u"), "highlight", page.locator(".se-main-container span[style*=background]").count(), flush=True)
    print("has 출처 입력:", "출처 입력" in page.locator(".se-main-container").inner_text())
    for i, y in enumerate([0, 1300, 2600]):
        page.evaluate(f"window.scrollTo(0,{y})"); time.sleep(1.5)
        page.screenshot(path=str(BASE / "debug" / f"post_{no}_{i}.png"))
    ctx.close()
