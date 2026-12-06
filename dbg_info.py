import time, json
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.goto(f"https://admin.blog.naver.com/{BLOG_ID}/config/bloginfo"); time.sleep(5)
    fr = page.frame(name="papermain")
    info = fr.evaluate("""() => Array.from(document.querySelectorAll('input,textarea,a,button,img')).filter(e => e.offsetParent !== null || e.type==='file').map(e => [e.tagName, e.type||'', e.id, e.name||'', (e.className||'').toString().slice(0,40), (e.innerText||e.value||e.alt||e.src||'').toString().trim().slice(0,50)])""")
    (BASE/"debug"/"info.json").write_text(json.dumps(info, ensure_ascii=False, indent=0), encoding="utf-8")
    page.screenshot(path=str(BASE/"debug"/"info.png"), full_page=True)
    ctx.close()
