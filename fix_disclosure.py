"""8월 투오브어스 글(224381419047)에 운영자 표시 추가 + 후기형 문장 수정. --publish 없으면 미리보기만."""
import sys, time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE
LOGNO = "224381419047"; PUBLISH = "--publish" in sys.argv; D = BASE / "debug"
REPL = [
    ("폭풍 검색 끝에",
     "그렇다고 모바일 청첩장을 따로 3~5만 원씩 주고 유료 제작하자니 예산이 아깝죠… 그래서 오늘은 제가 직접 만들어 운영하고 있는 100% 무료 모바일 청첩장 '투오브어스'를 소개해 보려고 합니다!"),
    ("실제로 적용해 보니까",
     "예식장 위치만 넣으면 기본 안내가 채워져서 하나하나 찾아 적는 수고를 줄일 수 있어요. 자동으로 채워진 내용은 예식장 공식 안내와 한 번 비교해 확인해 주세요! Tmap, 카카오내비 연동은 기본이고 RSVP(참석 여부 조사) 기능까지 들어있어요."),
]
DISCLOSURE = "[운영자 안내] 투오브어스는 제가 직접 만들어 운영하는 서비스예요. 운영자로서 소개하는 글이라는 점 참고해 주세요!"
P = ".se-component.se-text .se-text-paragraph"

with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.on("dialog", lambda d: d.accept())
    page.goto(f"https://blog.naver.com/PostUpdateForm.naver?blogId={BLOG_ID}&logNo={LOGNO}")
    fr = page.main_frame
    fr.wait_for_selector(".se-documentTitle", timeout=30000); time.sleep(3)
    for sel in (".se-popup-button-cancel", ".se-help-panel-close-button"):
        if fr.locator(sel).count() and fr.locator(sel).first.is_visible():
            fr.locator(sel).first.click(); time.sleep(1)
    for key, new in REPL:
        allp = fr.locator(P)
        texts = [allp.nth(i).inner_text().strip() for i in range(allp.count())]
        idx = [i for i, t in enumerate(texts) if key in t]
        print("FOUND", key, idx, flush=True)
        if len(idx) != 1:
            raise SystemExit(f"NOT_UNIQUE {key}")
        el = allp.nth(idx[0]); full = texts[idx[0]]
        el.scroll_into_view_if_needed(); box = el.bounding_box()
        el.click(position={"x": 2, "y": max(1, box["height"] - 3)}); page.keyboard.press("End"); time.sleep(0.3)
        for _ in range(len(full)):
            page.keyboard.press("Backspace")
        time.sleep(0.5)
        left = el.inner_text().strip()
        if left:
            raise SystemExit(f"DELETE_INCOMPLETE {key}: {left[:40]}")
        page.keyboard.insert_text(new); time.sleep(1)
        now = fr.locator(P).nth(idx[0]).inner_text().strip()
        print("REPLACED_OK", now == new, flush=True)
        if now != new:
            raise SystemExit(f"REPLACE_MISMATCH {now[:60]}")
    # 인사말 문단 끝 → Enter → 운영자 표시
    g = fr.locator(P, has_text="예신랑입니다").first
    g.scroll_into_view_if_needed(); g.click(); page.keyboard.press("End"); time.sleep(0.3)
    page.keyboard.press("Enter"); time.sleep(0.5); page.keyboard.insert_text(DISCLOSURE); time.sleep(1.5)
    got = [t for t in (fr.locator(P).nth(i).inner_text().strip() for i in range(4)) if "운영자 안내" in t]
    print("DISCLOSURE_OK", bool(got and got[0] == DISCLOSURE), flush=True)
    if not (got and got[0] == DISCLOSURE):
        raise SystemExit(f"DISCLOSURE_FAIL {got}")
    txt = fr.evaluate("() => Array.from(document.querySelectorAll('.se-component.se-text .se-text-paragraph')).map(e => e.innerText.trim()).filter(Boolean).join(' || ')")
    (D / "disclosure_after.txt").write_text(txt, encoding="utf-8")
    fr.locator(".se-documentTitle").first.scroll_into_view_if_needed(); time.sleep(1)
    page.screenshot(path=str(D / "disclosure_top.png"))
    if PUBLISH:
        fr.locator("button[class*=publish_btn__]").first.click(); time.sleep(3)
        fr.locator("button[class*=confirm_btn]").first.click(); time.sleep(6)
        print("PUBLISHED", f"https://blog.naver.com/{BLOG_ID}/{LOGNO}", flush=True)
    else:
        print("PREVIEW_ONLY", flush=True)
    ctx.close()
