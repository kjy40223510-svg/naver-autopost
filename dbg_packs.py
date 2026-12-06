"""스티커 묶음별 패널 캡처 (저장 안 함) → debug/pack_<이름>.png, debug/packs.txt"""
import time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
PACKS = ["motion2d_01", "motion3d_02", "cafe_001", "cafe_002", "cafe_004", "cafe_005", "clip_001"]
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.set_viewport_size({"width": 1400, "height": 1000})
    page.on("dialog", lambda d: d.accept())
    page.goto(f"https://blog.naver.com/{BLOG_ID}?Redirect=Write&")
    page.wait_for_selector("iframe#mainFrame", timeout=30000)
    fr = page.frame(name="mainFrame")
    fr.wait_for_selector(".se-documentTitle", timeout=30000); time.sleep(3)
    for sel in (".se-popup-button-cancel", ".se-help-panel-close-button"):
        if fr.locator(sel).count() and fr.locator(sel).first.is_visible(): fr.locator(sel).first.click(); time.sleep(1)
    fr.locator(".se-components-wrap .se-component.se-text .se-text-paragraph").last.click(); time.sleep(1)
    fr.locator("button.se-sticker-toolbar-button").first.click(); time.sleep(3)
    out = []
    for pk in PACKS:
        t = fr.locator("button.se-tab-button", has_text=pk)
        if not t.count():
            nxt = fr.locator("button.se-panel-tab-next-button")
            if nxt.count() and nxt.first.is_visible(): nxt.first.click(); time.sleep(1)
        t = fr.locator("button.se-tab-button", has_text=pk)
        if not t.count(): out.append(f"{pk}: NO TAB"); continue
        t.first.evaluate("e => { e.scrollIntoView(); e.click(); }"); time.sleep(3)
        ids = fr.eval_on_selector_all("button.se-sidebar-element-sticker", "els => els.map(e => (e.innerText||e.getAttribute('aria-label')||'').trim())")
        out.append(f"{pk}: {len(ids)} {ids[:3]}..{ids[-1:]}")
        fr.locator(".se-sidebar").first.screenshot(path=str(BASE / "debug" / f"pack_{pk}.png"))
    (BASE / "debug" / "packs.txt").write_text("\n".join(out), encoding="utf-8")
    ctx.close()
