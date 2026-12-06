"""스킨 '와이드' 적용 + 카테고리 관리 화면 구조 덤프."""
import time, json
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE

SKIN = "와이드"
D = BASE / "debug"

with sync_playwright() as p:
    ctx, page = launch(p)
    ensure_login(ctx, page)
    page.on("dialog", lambda d: (print("DIALOG:", d.message, flush=True), d.accept()))

    page.goto(f"https://admin.blog.naver.com/{BLOG_ID}/skin/list"); time.sleep(4)
    fr = page.frame(name="papermain")
    # 이름 옆 라디오 버튼 찾기
    rid = fr.evaluate("""(name) => {
      for (const r of document.querySelectorAll('input[type=radio]')) {
        let el = r.parentElement;
        for (let i = 0; i < 3 && el; i++, el = el.parentElement) {
          const t = (el.innerText || '').trim();
          if (t.startsWith(name + ' ') || t.startsWith(name + '\\n') || t.split('|')[0].trim() === name) {
            r.click(); return r.value || r.id || 'clicked';
          }
        }
      }
      return null;
    }""", SKIN)
    print("RADIO", rid, flush=True)
    time.sleep(1)
    if fr.locator("._closeSkinPreviewLayer").count() and fr.locator("._closeSkinPreviewLayer").first.is_visible():
        fr.locator("._closeSkinPreviewLayer").first.click(); time.sleep(1)
    if rid:
        fr.locator("input._skinSave").first.click(); time.sleep(4)
    page.screenshot(path=str(D / "after_skin.png"), full_page=True)

    # 카테고리 관리 화면 구조
    page.goto(f"https://admin.blog.naver.com/AdminCategoryView.naver?blogId={BLOG_ID}"); time.sleep(4)
    page.screenshot(path=str(D / "category.png"), full_page=True)
    info = []
    for f in page.frames:
        if "naver.com" not in f.url: continue
        info.append({"url": f.url[:120], "name": f.name, "els": f.evaluate("""() => Array.from(document.querySelectorAll('button,a,input[type=button],input[type=submit],li[class*=cate],div[class*=cate] span')).map(e => [e.tagName, (e.className||'').toString().slice(0,50), e.id, (e.innerText||e.value||'').trim().slice(0,25), (e.getAttribute('onclick')||'').slice(0,50)]).filter(x => x[3] && /카테고리|추가|확인|저장|삭제|웨딩|전체/.test(x[3])).slice(0,60)""")})
    (D / "category.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")

    page.goto(f"https://blog.naver.com/{BLOG_ID}"); time.sleep(6)
    page.screenshot(path=str(D / "blog_home.png"))
    print("DONE", flush=True)
    ctx.close()
