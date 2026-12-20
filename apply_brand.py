"""프로필 이미지 + 모바일 커버 + 소개글 적용 (블로그 정보 페이지)."""
import sys, time
from playwright.sync_api import sync_playwright
from pathlib import Path
from common import launch, ensure_login, BLOG_ID, BASE
import os
A = Path(os.environ["NAVER_ASSETS"]) if os.environ.get("NAVER_ASSETS") else BASE / "assets"; D = BASE / "debug"
INTRO = ("안녕하세요, 웨딩마스타예요~\n"
         "결혼 준비하다 보면 지원금, 청약, 대출… 알아볼 게 끝이 없죠?\n"
         "찾을 때마다 말이 달라 헷갈리는 것들, 공식 발표 직접 확인해서 쉽게 풀어드릴게요.\n"
         "무료 모바일 청첩장 '투오브어스'도 제가 만들어 운영하고 있어요 :)")


def upload(page, fr, btn_cls, img, tag):
    """등록 버튼 → 파일선택 또는 팝업창 업로드"""
    try:
        with page.expect_file_chooser(timeout=5000) as fc:
            fr.locator(f"a.{btn_cls}").first.click()
        fc.value.set_files(str(img)); time.sleep(5); print(tag, "filechooser", flush=True); return
    except Exception as e:
        print(tag, "no filechooser:", str(e)[:60], flush=True)
    pops = [pg for pg in page.context.pages if pg != page]
    if not pops:
        raise SystemExit(f"{tag}_NO_POPUP")
    pop = pops[-1]; pop.wait_for_load_state(); time.sleep(2)
    pop.screenshot(path=str(D / f"brand_{tag}_popup.png"))
    for f in [pop.main_frame] + pop.frames:
        if f.locator("input[type=file]").count():
            f.locator("input[type=file]").first.set_input_files(str(img)); time.sleep(5); break
    pop.screenshot(path=str(D / f"brand_{tag}_popup2.png"))
    for f in pop.frames:
        h = f.content()
        i = h.find("확인")
        (D / f"brand_{tag}.html").write_text(h, encoding="utf-8")
    print(tag, "popup", pop.url[:80], flush=True)
    btns = pop.evaluate("() => Array.from(document.querySelectorAll('a,button,input[type=button],input[type=submit]')).filter(e=>e.offsetParent).map(e => (e.innerText||e.value||'').trim()).filter(Boolean)")
    print(tag, "popup buttons", btns, flush=True)
    b = pop.locator("#submitBtn, img#sbtn")
    print(tag, "confirm candidates", b.count(), flush=True)
    if b.count():
        try:
            b.first.click(); time.sleep(4); print(tag, "clicked 확인", flush=True)
        except Exception as e:
            print(tag, "click err", str(e)[:80], flush=True)
    time.sleep(2)


with sync_playwright() as p:
    ctx, page = launch(p); ensure_login(ctx, page)
    page.on("dialog", lambda d: (print("DIALOG:", d.message, flush=True), d.accept()))
    page.goto(f"https://admin.blog.naver.com/{BLOG_ID}/config/bloginfo"); time.sleep(5)
    fr = page.frame(name="papermain")
    if not ({"--cover-only", "--intro-only"} & set(sys.argv)): upload(page, fr, "_btnProfileImageUpload", A / "profile_500.png", "PROFILE")
    fr = page.frame(name="papermain")
    if not ({"--intro-only", "--profile-only"} & set(sys.argv)): upload(page, fr, "_btnMobileTitleImageUpload", A / "cover_mobile.png", "COVER")
    fr = page.frame(name="papermain")
    if "--cover-only" not in sys.argv: fr.fill("#frmIntroduce", INTRO); time.sleep(0.8)  # 새 블로그는 커버만
    page.screenshot(path=str(D / "brand_before_confirm.png"), full_page=True)
    print("IMGS", fr.locator("#profile_161").get_attribute("src")[:70], "|", fr.locator("#mobile_title_image").get_attribute("src")[:70], flush=True)
    if "--save" in sys.argv: fr.locator("input._btnConfirm").first.click(); time.sleep(4)
    page.goto(f"https://admin.blog.naver.com/{BLOG_ID}/config/bloginfo"); time.sleep(4)
    fr = page.frame(name="papermain")
    print("AFTER", fr.locator("#profile_161").get_attribute("src")[:70], "|", fr.locator("#mobile_title_image").get_attribute("src")[:70], flush=True)
    print("INTRO_NOW", fr.input_value("#frmIntroduce").replace("\n", " / "), flush=True)
    ctx.close()
