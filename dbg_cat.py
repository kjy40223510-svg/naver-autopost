import time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.goto(f"https://admin.blog.naver.com/AdminCategoryView.naver?blogId={BLOG_ID}"); time.sleep(4)
    fr = next(f for f in page.frames if "AdminCategoryView" in f.url)
    html = fr.evaluate("""() => Array.from(document.querySelectorAll('*')).filter(e => /카테고리\s*추가/.test([e.alt,e.title,e.value,e.innerText].join(' ')) && e.children.length < 3).map(e => e.outerHTML.slice(0,300))""")
    open(BASE/"debug"/"cat_btn.txt","w",encoding="utf-8").write("\n---\n".join(html))
    ctx.close()
