import time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.goto(f"https://blog.naver.com/PostUpdateForm.naver?blogId={BLOG_ID}&logNo=224505832773")
    fr = page.main_frame; fr.wait_for_selector(".se-documentTitle", timeout=30000); time.sleep(3)
    for sel in (".se-popup-button-cancel", ".se-help-panel-close-button"):
        if fr.locator(sel).count() and fr.locator(sel).first.is_visible(): fr.locator(sel).first.click(); time.sleep(1)
    fr.locator("button[class*=publish_btn__]").first.click(); time.sleep(2)
    o = open(BASE/"debug"/"layer2.txt","w",encoding="utf-8")
    o.write(fr.evaluate("() => document.querySelector('[class*=tag__]').parentElement.parentElement.outerHTML.slice(0,1500)")+"\n=====\n")
    fr.locator("button[class*=selectbox_button]").first.click(); time.sleep(1.5)
    o.write(fr.evaluate("() => document.querySelector('button[class*=selectbox_button]').parentElement.outerHTML.slice(0,3000)"))
    ctx.close()
