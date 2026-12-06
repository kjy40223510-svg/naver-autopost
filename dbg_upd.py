import time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.goto(f"https://blog.naver.com/PostUpdateForm.naver?blogId={BLOG_ID}&logNo=224505832773"); time.sleep(10)
    page.screenshot(path=str(BASE/"debug"/"upd_open.png"))
    out=[]
    for f in page.frames:
        try:
            r=f.evaluate("""() => Array.from(document.querySelectorAll('.se-component')).slice(0,6).map(e => {let p=e.parentElement; return (p.className||'').toString().slice(0,60)+' > '+(e.className||'').toString().slice(0,70)})""")
            out.append(f"{f.name} {f.url[:90]} {r}")
        except Exception as e: out.append(f"{f.url[:60]} ERR")
    open(BASE/"debug"/"upd_struct.txt","w",encoding="utf-8").write("\n".join(out))
    ctx.close()
