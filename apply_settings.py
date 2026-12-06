"""블로그명·소개글 변경 + 스킨 적용."""
import time
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE

BLOG_NAME = "두리살림 연구소"
INTRO = ("결혼 준비부터 신혼 생활까지, 둘이 살며 알아보고 비교한 기록입니다.\n"
         "지원금·청약처럼 놓치면 손해인 정보, 혼수 가전 비교, 주말 핫플 후기를 정리해요.")
SKIN = "와이드"
D = BASE / "debug"

with sync_playwright() as p:
    ctx, page = launch(p)
    ensure_login(ctx, page)
    page.on("dialog", lambda d: (print("DIALOG:", d.message, flush=True), d.accept()))

    # 1) 블로그 정보
    page.goto(f"https://admin.blog.naver.com/{BLOG_ID}/config/bloginfo"); time.sleep(4)
    fr = page.frame(name="papermain")
    fr.fill("#papername", BLOG_NAME); time.sleep(0.8)
    fr.fill("#frmIntroduce", INTRO); time.sleep(0.8)
    fr.locator("input._btnConfirm").first.click(); time.sleep(4)
    page.screenshot(path=str(D / "after_info.png"), full_page=True)
    page.goto(f"https://admin.blog.naver.com/{BLOG_ID}/config/bloginfo"); time.sleep(4)
    fr = page.frame(name="papermain")
    print("NAME_NOW", fr.input_value("#papername"), "| INTRO_NOW", fr.input_value("#frmIntroduce").replace("\n", " / "), flush=True)

    # 2) 스킨
    page.goto(f"https://admin.blog.naver.com/{BLOG_ID}/skin/list"); time.sleep(4)
    fr = page.frame(name="papermain")
    fr.get_by_text(SKIN, exact=True).first.click(); time.sleep(1)
    fr.get_by_text("스킨 적용", exact=True).first.click(); time.sleep(4)
    page.screenshot(path=str(D / "after_skin.png"), full_page=True)

    # 3) 결과 확인
    page.goto(f"https://blog.naver.com/{BLOG_ID}"); time.sleep(6)
    page.screenshot(path=str(D / "blog_home.png"))
    print("DONE", flush=True)
    ctx.close()
