"""카테고리 추가 (기존 카테고리는 건드리지 않음). 매번 최상위를 선택한 뒤 추가."""
import time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE

import sys
NEW = sys.argv[1:] or ["지원금 정책", "신혼집 청약", "혼수 가전 비교", "둘이 가본 곳", "맞벌이 시간 절약"]
D = BASE / "debug"


def tree(fr):
    return fr.eval_on_selector_all("._categoryName", "els => els.map(e => e.innerText.trim())")


with sync_playwright() as p:
    ctx, page = launch(p)
    ensure_login(ctx, page)
    page.on("dialog", lambda d: (print("DIALOG:", repr(d.message), d.type, flush=True), d.accept()))
    page.goto(f"https://admin.blog.naver.com/{BLOG_ID}/config/blog"); time.sleep(5)
    fr = next(f for f in page.frames if "AdminCategoryView" in f.url)
    print("EXISTING", tree(fr), flush=True)
    for name in NEW:
        if name in tree(fr):
            continue
        fr.get_by_text("카테고리 전체보기").first.click(); time.sleep(0.8)
        fr.locator("img._addCategoryView").click(); time.sleep(1)
        fr.wait_for_function("() => !document.querySelector('#category_name').disabled", timeout=5000)
        inp = fr.locator("#category_name")
        inp.click(); inp.press("Control+A"); inp.press("Backspace")
        inp.type(name, delay=80); time.sleep(0.8)
        print("AFTER", name, tree(fr), flush=True)
    page.screenshot(path=str(D / "category_before_save.png"), full_page=True)
    page.on("request", lambda r: r.method == "POST" and print("POST", r.url[:120], flush=True))
    page.on("console", lambda m: print("CONSOLE", m.text[:150], flush=True))
    print("BTN", fr.locator("#submit_button").count(), fr.evaluate("() => Array.from(document.querySelectorAll('#submit_button')).map(b => b.outerHTML.slice(0,200) + ' visible=' + (b.offsetParent!==null))"), flush=True)
    btn = fr.locator("#submit_button").first
    btn.scroll_into_view_if_needed(); box = btn.bounding_box(); print("BOX", box, flush=True)
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    time.sleep(8)
    page.screenshot(path=str(D / "category_after_save.png"), full_page=True)
    page.goto(f"https://admin.blog.naver.com/{BLOG_ID}/config/blog"); time.sleep(5)
    fr = next(f for f in page.frames if "AdminCategoryView" in f.url)
    print("RELOADED", tree(fr), flush=True)
    ctx.close()
