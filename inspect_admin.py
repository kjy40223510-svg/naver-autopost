"""블로그 관리 화면 구조 덤프 (읽기 전용). 사용: python inspect_admin.py URL 이름"""
import sys, time, json
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BASE

url, name = sys.argv[1], sys.argv[2]
OUT = BASE / "debug"; OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    ctx, page = launch(p)
    ensure_login(ctx, page)
    page.goto(url); time.sleep(5)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
    info = {"url": page.url, "frames": []}
    for f in page.frames:
        if "naver.com" not in f.url: continue
        try:
            d = f.evaluate("""() => ({
              inputs: Array.from(document.querySelectorAll('input,textarea,select')).map(e => [e.tagName, e.type, e.id, e.name, (e.className||'').toString().slice(0,50), (e.value||'').slice(0,80), e.maxLength]),
              buttons: Array.from(document.querySelectorAll('button,a[class*=btn],input[type=button],input[type=submit],a[onclick]')).map(b => [(b.className||'').toString().slice(0,50), b.id, (b.innerText||b.value||'').trim().slice(0,20), (b.getAttribute('onclick')||'').slice(0,60)]).filter(x => x[2] || x[3]).slice(0,80),
              skins: Array.from(document.querySelectorAll('[class*=skin] img, li[class*=skin]')).slice(0,40).map(e => [(e.className||'').toString().slice(0,40), e.alt || (e.innerText||'').trim().slice(0,20), e.getAttribute('src')?.slice(-40)])
            })""")
            info["frames"].append({"url": f.url[:150], "name": f.name, **d})
        except Exception as e:
            info["frames"].append({"url": f.url[:150], "err": str(e)})
    (OUT / f"{name}.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print("DONE", page.url)
    ctx.close()
