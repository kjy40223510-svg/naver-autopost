import time, json
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.goto(f"https://admin.blog.naver.com/{BLOG_ID}/config/blog"); time.sleep(3)
    page.goto(f"https://admin.blog.naver.com/LayoutSelect.naver?blogId={BLOG_ID}"); time.sleep(6)
    page.screenshot(path=str(BASE/"debug"/"layout.png"), full_page=True)
    out=[]
    for f in page.frames:
        try: out.append([f.url[:100], f.evaluate("""() => Array.from(document.querySelectorAll('input[type=checkbox], a, button, input[type=button], input[type=submit], img[alt]')).map(e => [e.tagName, e.id, (e.className||'').toString().slice(0,40), e.type==='checkbox'?e.checked:'', (e.innerText||e.value||e.alt||'').trim().slice(0,25), (e.closest('label,li,td')?.innerText||'').trim().slice(0,25)]).filter(x => /타이틀|적용|메뉴|확인|저장/.test(x[4]+x[5]) || x[0]=='INPUT').slice(0,60)""")])
        except Exception: pass
    (BASE/"debug"/"layout.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    ctx.close()
