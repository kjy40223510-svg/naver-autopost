import time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.goto(f"https://admin.blog.naver.com/LayoutSelect.naver?blogId={BLOG_ID}"); time.sleep(5)
    r = page.evaluate("""() => Array.from(document.querySelectorAll('*')).filter(e => e.children.length < 2 && /적용/.test(e.innerText||e.value||e.alt||'') ).map(e => e.outerHTML.slice(0,250) + ' VIS=' + (e.getBoundingClientRect().width>0))""")
    open(BASE/"debug"/"apply_btn.txt","w",encoding="utf-8").write("\n".join(r))
    ctx.close()
