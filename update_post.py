"""기존 글 수정: 본문을 새 HTML(이미지 포함)로 교체. --publish 없으면 화면 확인만 하고 저장하지 않음.
사용: python update_post.py posts/파일.html LOGNO [--publish]"""
import re, sys, time, random
from pathlib import Path
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE

src, log_no = Path(sys.argv[1]), sys.argv[2]
PUBLISH = "--publish" in sys.argv
raw = src.read_text(encoding="utf-8")
meta = lambda k: (re.search(rf"<!--{k}:\s*(.*?)-->", raw) or [None, ""])[1].strip()
title, category = meta("TITLE"), meta("CATEGORY")
tags = [t.strip() for t in meta("TAGS").split(",") if t.strip()]
body = re.sub(r"<!--(TITLE|TAGS|CATEGORY):.*?-->", "", raw)
# [('img', path) | ('html', str)] 순서 리스트
parts = []
for chunk in re.split(r"(<!--IMG:.*?-->)", body):
    m = re.match(r"<!--IMG:\s*(.*?)-->", chunk)
    if m: parts.append(("img", str((BASE / m.group(1).strip()).resolve())))
    elif chunk.strip(): parts.append(("html", chunk.strip()))
D = BASE / "debug"


def pause(a=0.6, b=1.3): time.sleep(random.uniform(a, b))


def paste_html(page, fr, html):
    fr.evaluate("""async (html) => { await navigator.clipboard.write([new ClipboardItem({
        'text/html': new Blob([html], {type: 'text/html'}),
        'text/plain': new Blob([html.replace(/<[^>]+>/g, '')], {type: 'text/plain'})})]); }""", html)
    pause(); page.keyboard.press("Control+V"); pause(2, 3)


def goto_end(page, fr):
    # 문서 마지막 텍스트 문단 끝으로 커서 이동
    last = fr.locator(".se-components-wrap > .se-component:not(.se-documentTitle).se-text .se-text-paragraph").last
    last.click(); page.keyboard.press("Control+End"); pause(0.3, 0.6)


with sync_playwright() as p:
    ctx, page = launch(p)
    ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin="https://blog.naver.com")
    ensure_login(ctx, page)
    page.on("dialog", lambda d: (print("DIALOG:", repr(d.message), flush=True), d.accept()))
    page.goto(f"https://blog.naver.com/PostUpdateForm.naver?blogId={BLOG_ID}&logNo={log_no}")
    fr = page.frame(name="mainFrame") or page.main_frame
    for _ in range(30):
        fr = page.frame(name="mainFrame") or page.main_frame
        if fr.locator(".se-documentTitle").count(): break
        time.sleep(1)
    pause(2, 3)
    for sel in (".se-popup-button-cancel", ".se-help-panel-close-button"):
        if fr.locator(sel).count() and fr.locator(sel).first.is_visible(): fr.locator(sel).first.click(); pause()

    # 제목 교체
    fr.locator(".se-documentTitle .se-text-paragraph").first.click(); pause()
    page.keyboard.press("Control+A"); page.keyboard.press("Delete"); pause(0.3, 0.6)
    page.keyboard.insert_text(title); pause()
    got = fr.locator(".se-documentTitle").first.inner_text().strip()
    print("TITLE_NOW", got, flush=True)
    if got != title: raise SystemExit("TITLE_MISMATCH")

    # 본문 전체 삭제
    fr.locator(".se-components-wrap > .se-component:not(.se-documentTitle)").first.click(); pause()
    page.keyboard.press("Control+A"); pause(0.3, 0.6); page.keyboard.press("Delete"); pause(1, 2)
    page.keyboard.press("Control+A"); page.keyboard.press("Delete"); pause(1, 2)
    print("COMPONENTS_AFTER_CLEAR", fr.locator(".se-components-wrap > .se-component:not(.se-documentTitle)").count(), flush=True)

    # 순서대로 입력
    for kind, val in parts:
        if kind == "html":
            goto_end(page, fr); paste_html(page, fr, val)
        else:
            goto_end(page, fr)
            if fr.locator(".se-components-wrap > .se-component:not(.se-documentTitle) .se-text-paragraph").last.inner_text().strip():
                page.keyboard.press("Enter"); pause(0.3, 0.6)
            with page.expect_file_chooser() as fc:
                fr.locator("button.se-image-toolbar-button").first.click()
            fc.value.set_files(val); pause(4, 6)
            # 이미지 뒤에 빈 문단 확보
            n = fr.locator(".se-components-wrap > .se-component:not(.se-documentTitle)").count()
            print("IMG_INSERTED components=", n, flush=True)
    n_img = fr.locator(".se-components-wrap > .se-component:not(.se-documentTitle).se-image").count()
    print(f"IMAGES={n_img}", flush=True)
    seq = fr.evaluate("""() => Array.from(document.querySelectorAll('.se-components-wrap > .se-component')).map(e => (e.classList.contains('se-image') ? '[IMG]' : (e.innerText||'').trim().replace(/\s+/g,' ').slice(0,30)))""")
    (D / "upd_seq.txt").write_text(chr(10).join(seq), encoding="utf-8")
    # 확인용 전체 캡처 (스크롤하며)
    for i in range(8):
        page.screenshot(path=str(D / f"upd_{i}.png"))
        page.mouse.wheel(0, 850); time.sleep(0.8)

    if PUBLISH:
        fr.locator("button[class*=publish_btn__]").first.click(); pause(2, 3)
        if category:
            try:
                fr.locator("button[class*=selectbox_button]").first.click(); pause()
                fr.get_by_text(category, exact=True).last.click(); pause()
            except Exception as e:
                print("CATEGORY_SKIP", e.__class__.__name__, flush=True)
        tag_in = fr.locator("input[class*=tag_input], input[placeholder*='태그']")
        if tag_in.count():
            existing = fr.eval_on_selector_all("[class*=tag_item], [class*=tag_text]", "els => els.map(e => e.innerText.replace('#','').trim())")
            tag_in.first.click()
            for t in tags:
                if t not in existing:
                    page.keyboard.type(t, delay=60); page.keyboard.press("Enter"); pause(0.3, 0.6)
        page.screenshot(path=str(D / "upd_publish_layer.png"))
        fr.locator("button[class*=confirm_btn]").first.click(); pause(5, 6)
        page.screenshot(path=str(D / "upd_after_publish.png"))
        print("PUBLISHED", page.url, flush=True)
    else:
        print("DRY_RUN (변경사항 저장 안 함)", flush=True)
    ctx.close()
