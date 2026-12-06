import time, json
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.goto(f"https://admin.blog.naver.com/Remocon.naver?blogId={BLOG_ID}&loadType=admin&Redirect=Remocon&SelectedMenu=title"); time.sleep(8)
    page.screenshot(path=str(BASE/"debug"/"title_editor.png"))
    out=[]
    for f in page.frames:
        try:
            out.append({"url": f.url[:120], "name": f.name, "els": f.evaluate("""() => Array.from(document.querySelectorAll('input,button,a,label,select,p,span,em,strong')).map(e => [e.tagName, e.type||'', e.id, (e.className||'').toString().slice(0,40), (e.innerText||e.value||'').trim().slice(0,50)]).filter(x => /타이틀|이미지|등록|파일|px|크기|적용|높이|직접|디자인|폰트|블로그명|표시/.test(x[4]) || x[1]=='file').slice(0,80)""")})
        except Exception as e: out.append({"url": f.url[:120], "err": str(e)[:80]})
    (BASE/"debug"/"title_editor.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    ctx.close()
