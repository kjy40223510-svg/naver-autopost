"""타이틀 이미지 직접등록. --apply 없으면 업로드·미리보기 캡처까지만."""
import sys, time, json
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE

import os
IMG = os.environ.get("NAVER_TITLE_IMG") or str((BASE / "assets" / "title_966x300.png").resolve())
APPLY = "--apply" in sys.argv
D = BASE / "debug"

with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.on("dialog", lambda d: (print("DIALOG:", repr(d.message), flush=True), d.accept()))
    # 0) 레이아웃: 타이틀 메뉴 켜기
    page.goto(f"https://admin.blog.naver.com/{BLOG_ID}/config/blog"); time.sleep(3)
    page.goto(f"https://admin.blog.naver.com/LayoutSelect.naver?blogId={BLOG_ID}"); time.sleep(5)
    page.wait_for_load_state("networkidle"); time.sleep(2)
    print("URL", page.url, "CHECKED_BEFORE", page.locator("#r_title").is_checked(), flush=True)
    if not page.locator("#r_title").is_checked():
        try:
            page.locator("#r_title").dispatch_event("click")
        except Exception as e:
            print("CLICK_ERR", str(e)[:120], flush=True)
        time.sleep(3); page.wait_for_load_state("networkidle")
        print("URL", page.url, "CHECKED_NOW", page.locator("#r_title").is_checked(), flush=True)
        page.screenshot(path=str(D / "layout_checked.png"), full_page=True)
        page.locator("#doApplyConfirm").click(); time.sleep(3)
        page.screenshot(path=str(D / "layout_after_apply.png"))
        vis = page.evaluate("() => Array.from(document.querySelectorAll('a,button,input[type=button]')).filter(e => e.getBoundingClientRect().width>0 && /확인|적용/.test(e.innerText||e.value)).map(e => e.id + '|' + e.className + '|' + (e.innerText||e.value).trim())")
        print("AFTER_APPLY_BTNS", vis, flush=True)
        time.sleep(2)
        page.goto(f"https://admin.blog.naver.com/LayoutSelect.naver?blogId={BLOG_ID}"); time.sleep(5)
    print("TITLE_MENU_ON", page.locator("#r_title").is_checked(), flush=True)
    page.goto(f"https://admin.blog.naver.com/Remocon.naver?blogId={BLOG_ID}&loadType=admin&Redirect=Remocon&SelectedMenu=title"); time.sleep(8)
    fr = page.main_frame
    # 툴팁 닫기
    for sel in ("p.header__register-tooltip a, p.header__register-tooltip button",):
        if fr.locator(sel).count():
            try: fr.locator(sel).first.click(timeout=2000)
            except Exception: pass
    fr.locator("#list_menu1").click(); time.sleep(2)            # 타이틀 메뉴
    page.screenshot(path=str(D / "title_1_menu.png"))
    # 직접등록 탭 (타이틀 영역의 것)
    regs = fr.locator("a._registry")
    print("REGISTRY_TABS", regs.count(), [regs.nth(i).is_visible() for i in range(regs.count())], flush=True)
    vis = [i for i in range(regs.count()) if regs.nth(i).is_visible()]
    if vis: regs.nth(vis[0]).click(); time.sleep(1.5)
    page.screenshot(path=str(D / "title_2_registry.png"))
    fr.locator("#titleInputFile").set_input_files(IMG); time.sleep(6)
    page.screenshot(path=str(D / "title_3_uploaded.png"))
    # 타이틀 영역 체크박스/높이 상태 덤프
    info = fr.evaluate("""() => Array.from(document.querySelectorAll('input[type=checkbox], input[type=text], input[type=radio]')).filter(e => e.offsetParent !== null).map(e => [e.id, e.name, e.type, e.checked, e.value, (e.closest('li,div')?.innerText||'').trim().slice(0,40)])""")
    (D / "title_state.json").write_text(json.dumps(info, ensure_ascii=False, indent=0), encoding="utf-8")
    # 영역 높이 300
    h = fr.locator("input[type=text]:visible").filter(has=None)
    hin = None
    for i in range(fr.locator("input[type=text]:visible").count()):
        el = fr.locator("input[type=text]:visible").nth(i)
        if el.input_value().strip() in ("50", "325", "600") or el.input_value().strip().isdigit():
            hin = el; break
    if hin:
        hin.click(); hin.press("Control+A"); hin.type("300"); hin.press("Enter"); time.sleep(2)
        print("HEIGHT_NOW", hin.input_value(), flush=True)
    page.screenshot(path=str(D / "title_3b_height.png"))
    if APPLY:
        fr.locator("a.btn_submit._showConfirmLayer").first.click(); time.sleep(2)
        page.screenshot(path=str(D / "title_4_confirm.png"))
        btns = fr.evaluate("() => Array.from(document.querySelectorAll('a,button')).filter(e => e.offsetParent !== null && /적용|확인/.test(e.innerText)).map(e => (e.className||'') + ' | ' + e.innerText.trim())")
        print("CONFIRM_BTNS", btns, flush=True)
        cand = fr.locator("a:visible, button:visible").filter(has_text="적용")
        # 확인 레이어의 적용 버튼(리모콘 하단 적용 버튼 제외)
        for i in range(cand.count()):
            c = cand.nth(i)
            if "_showConfirmLayer" not in (c.get_attribute("class") or ""):
                c.click(); print("CLICKED", c.inner_text().strip(), c.get_attribute("class"), flush=True); break
        time.sleep(5)
        page.goto(f"https://blog.naver.com/{BLOG_ID}"); time.sleep(6)
        page.screenshot(path=str(D / "title_5_home.png"))
    ctx.close()
