"""저장된 로그인으로 글쓰기 화면을 열고 에디터 구조를 덤프한다 (아무것도 입력·저장하지 않음)."""
import sys, time, json
from pathlib import Path
from playwright.sync_api import sync_playwright
from common import launch, ensure_login

BASE = Path(__file__).parent
BLOG_ID = "two-of-us-wedding"
OUT = BASE / "debug"
OUT.mkdir(exist_ok=True)

with sync_playwright() as p:
    ctx, page = launch(p)
    ensure_login(ctx, page)
    page.goto(f"https://blog.naver.com/{BLOG_ID}?Redirect=Write&")
    time.sleep(10)
    page.screenshot(path=str(OUT / "write_top.png"))
    frames = [(f.name[:40], f.url[:150]) for f in page.frames]
    info = {"url": page.url, "frames": frames}
    for f in [f for f in page.frames if "blog.naver.com" in f.url]:
        try:
            info.setdefault("probe", {})[f.name or f.url[:60]] = f.evaluate("""() => {
              const q = s => Array.from(document.querySelectorAll(s)).slice(0,5).map(e => (e.className||'').toString().slice(0,120) + ' | ' + (e.innerText||'').slice(0,40));
              return {
                title: q('.se-documentTitle, .se-title-text, [class*=documentTitle]'),
                para: q('.se-text-paragraph'),
                popup: q('.se-popup, [class*=popup]'),
                help: q('[class*=help]'),
                save: q('[class*=save_btn], button[class*=save]'),
                publish: q('[class*=publish_btn], button[class*=publish]'),
                buttons: Array.from(document.querySelectorAll('button')).slice(0,60).map(b => (b.className||'').toString().slice(0,60)+' | '+(b.innerText||'').trim().slice(0,20)),
              };
            }""")
        except Exception as e:
            info.setdefault("probe", {})[f.name or f.url[:60]] = str(e)
    (OUT / "editor_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print("DONE")
    ctx.close()
