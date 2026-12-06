"""스티커 패널 구조 확인 (아무것도 저장하지 않음)."""
import time, json
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE

with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.on("dialog", lambda d: d.accept())
    page.goto(f"https://blog.naver.com/{BLOG_ID}?Redirect=Write&")
    page.wait_for_selector("iframe#mainFrame", timeout=30000)
    fr = page.frame(name="mainFrame")
    fr.wait_for_selector(".se-documentTitle", timeout=30000); time.sleep(3)
    for sel in (".se-popup-button-cancel", ".se-help-panel-close-button"):
        if fr.locator(sel).count() and fr.locator(sel).first.is_visible(): fr.locator(sel).first.click(); time.sleep(1)
    fr.locator(".se-components-wrap .se-component.se-text .se-text-paragraph").last.click(); time.sleep(1)
    fr.locator("button.se-sticker-toolbar-button").first.click(); time.sleep(3)
    page.screenshot(path=str(BASE / "debug" / "sticker_panel.png"))
    info = fr.evaluate("""() => {
      const panel = document.querySelector('[class*=sticker][class*=panel], .se-sidebar, [class*=sidebar]');
      const root = panel || document;
      return {
        panel: panel ? panel.className.toString().slice(0,100) : null,
        tabs: Array.from(root.querySelectorAll('[class*=sticker] button, [class*=sticker] li')).slice(0,40).map(e => [e.tagName, (e.className||'').toString().slice(0,70), (e.innerText||e.getAttribute('aria-label')||e.title||'').trim().slice(0,30)]),
        imgs: Array.from(root.querySelectorAll('[class*=sticker] img')).slice(0,12).map(e => [(e.className||'').toString().slice(0,50), e.alt, (e.src||'').slice(-60), (e.closest('button,a,li')?.className||'').toString().slice(0,60)])
      }; }""")
    (BASE / "debug" / "sticker.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    ctx.close()
