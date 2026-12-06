"""기존 글의 카테고리·태그만 수정해서 다시 발행. 본문은 건드리지 않음.
사용: python fix_layer.py LOGNO "카테고리" "태그1,태그2,..." """
import sys, time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE

LOG_NO, CATEGORY, TAGS = sys.argv[1], sys.argv[2], [t.strip() for t in sys.argv[3].split(",")]
D = BASE / "debug"


def tag_list(fr):
    return [t.replace("#", "").strip() for t in fr.eval_on_selector_all("span[class*=tag__]", "els => els.map(e => e.innerText)")]


with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.on("dialog", lambda d: (print("DIALOG:", repr(d.message), flush=True), d.accept()))
    page.goto(f"https://blog.naver.com/PostUpdateForm.naver?blogId={BLOG_ID}&logNo={LOG_NO}")
    fr = page.main_frame
    fr.wait_for_selector(".se-documentTitle", timeout=30000); time.sleep(3)
    for sel in (".se-popup-button-cancel", ".se-help-panel-close-button"):
        if fr.locator(sel).count() and fr.locator(sel).first.is_visible(): fr.locator(sel).first.click(); time.sleep(1)
    fr.locator("button[class*=publish_btn__]").first.click(); time.sleep(2)

    # 카테고리
    fr.locator("button[class*=selectbox_button]").first.click(); time.sleep(1)
    fr.locator("[class*=option_list_layer] label", has_text=CATEGORY).first.click(); time.sleep(1)
    print("CATEGORY_NOW", fr.locator("button[class*=selectbox_button]").first.inner_text().strip(), flush=True)

    # 태그: 전부 지우고 다시 입력
    inp = fr.locator("input[class*=tag_input]").first
    inp.click()
    for _ in range(len(tag_list(fr)) + 2):
        page.keyboard.press("Backspace"); time.sleep(0.3)
    print("TAGS_AFTER_CLEAR", tag_list(fr), flush=True)
    for t in TAGS:
        inp.click(); page.keyboard.insert_text(t); time.sleep(0.5)
        page.keyboard.press("Enter"); time.sleep(0.8)
    now = tag_list(fr)
    print("TAGS_NOW", now, flush=True)
    page.screenshot(path=str(D / "fix_layer.png"))
    if now != TAGS:
        raise SystemExit("TAG_MISMATCH - 발행 안 함")
    fr.locator("button[class*=confirm_btn]").first.click(); time.sleep(5)
    print("PUBLISHED", page.url, flush=True)
    ctx.close()
