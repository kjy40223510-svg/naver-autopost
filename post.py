"""새 글 발행: posts/*.html (TITLE/TAGS/CATEGORY/IMG 마커) → 네이버 블로그.
사용: python post.py posts/파일.html            (입력 후 임시저장만)
      python post.py posts/파일.html --publish  (발행)
      python post.py posts/파일.html --update 글번호 --publish  (기존 글 내용 통째 교체 후 재발행)
      python post.py posts/파일.html --publish --schedule "2026-12-15 19:00"  (네이버 예약 발행: PC가 꺼져 있어도 그 시간에 네이버가 발행)
결과: 마지막 줄에 PUBLISHED <url> 또는 SAVED 출력. 실패 시 exit code != 0."""
import os, re, sys, time, random
from pathlib import Path
from playwright.sync_api import sync_playwright
from common import launch, ensure_login, BLOG_ID, BASE

src = Path(sys.argv[1])
PUBLISH = "--publish" in sys.argv
UPDATE = sys.argv[sys.argv.index("--update") + 1] if "--update" in sys.argv else None
SCHED = sys.argv[sys.argv.index("--schedule") + 1] if "--schedule" in sys.argv else None
if SCHED:
    from datetime import datetime as _dt, timedelta as _td
    SCHED_DT = _dt.strptime(SCHED, "%Y-%m-%d %H:%M")
    if SCHED_DT < _dt.now() + _td(minutes=15):
        raise SystemExit(f"SCHEDULE_TOO_SOON {SCHED}")
raw = src.read_text(encoding="utf-8")
meta = lambda k: (re.search(rf"<!--{k}:\s*(.*?)-->", raw) or [None, ""])[1].strip()
title, category = meta("TITLE"), meta("CATEGORY")
NOTICE = meta("NOTICE") == "1"  # <!--NOTICE: 1--> 이면 공지사항으로 등록
tags = [t.strip() for t in meta("TAGS").split(",") if t.strip()][:10]
if not title:
    raise SystemExit("NO_TITLE")
body = re.sub(r"<!--(TITLE|TAGS|CATEGORY|NOTICE|KW_MONTHLY|FORMAT):.*?-->", "", raw)
body = re.sub(r"<p>\[사진 추천:[^<]*\]</p>\s*", "", body)


def add_spacing(text):
    """연속된 문단 사이에 빈 줄을 넣어 가독성 확보 (소제목 바로 아래·이미 빈 줄인 곳은 제외)."""
    out, prev = [], ""
    for line in text.split("\n"):
        cur = line.strip()
        if (cur.startswith("<p>") and prev.startswith("<p>") and "<p><br></p>" not in (cur, prev)
                and "font-size:19px" not in prev):
            out.append("<p><br></p>")
        out.append(line)
        if cur:
            prev = cur
    return "\n".join(out)


def expand_cta(text):
    """<!--CTA: 이름--> → templates/cta_modules.json 의 HTML (비활성 모듈은 제거)."""
    import json
    cfg_p = BASE / "templates" / "cta_modules.json"
    cfg = json.loads(cfg_p.read_text(encoding="utf-8")) if cfg_p.exists() else {}

    def one(m):
        name = m.group(1).strip(); mod = cfg.get(name) or {}
        if not mod.get("enabled"):
            return ""
        if mod.get("source") == "twoofus.json":
            t = json.loads((BASE / "twoofus.json").read_text(encoding="utf-8"))
            return "\n".join([
                "<hr>",
                '<p><span style="font-size:19px"><b>💌 모바일 청첩장, 무료로 만들어 보세요</b></span></p>',
                f"<p>제가 <b>직접 만들어 운영하는</b> 무료 모바일 청첩장 <b>{t['name']}</b>예요.</p>",
                "<p>" + "<br>".join("✔ " + f for f in t["features"]) + "</p>",
                f'<p>👉 <a href="{t["url"]}?utm_source=naver_blog&utm_medium=post&utm_campaign={src.stem}">{t["name"]}에서 무료로 만들기</a></p>',
                f'<p><span style="color:#888888">{t["disclosure"]}</span></p>'])
        return mod.get("html", "").replace("{campaign}", src.stem)
    return re.sub(r"<!--CTA:\s*(.*?)-->", one, text)


body = expand_cta(body)
body = add_spacing(body)
parts = []
for chunk in re.split(r"(<!--(?:IMG|STICKER):.*?-->)", body):
    ms = re.match(r"<!--STICKER:\s*(.*?)-->", chunk)
    m = re.match(r"<!--IMG:\s*(.*?)-->", chunk)
    if ms:
        parts.append(("sticker", ms.group(1).strip()))
    elif m:
        p_ = Path(m.group(1).strip())
        if not p_.is_absolute():  # 이 저장소 기준, 없으면 초안 폴더의 상위(money_blog) 기준
            p_ = next((b / p_ for b in (BASE, src.resolve().parent.parent) if (b / p_).exists()), BASE / p_)
        if not p_.exists():
            raise SystemExit(f"IMAGE_NOT_FOUND {p_}")
        parts.append(("img", str(p_.resolve())))
    elif chunk.strip():
        parts.append(("html", chunk.strip()))
D = BASE / "debug"; D.mkdir(exist_ok=True)
if PUBLISH and not UPDATE and os.environ.get("CI") and not src.name.startswith("_") and os.environ.get("SKIP_REVIEW_GATE") != "1":
    import json as _json
    sys.path.insert(0, str(BASE / "scripts"))
    from review_post import review as _review
    rv_p = BASE / "posts" / "reviews" / f"{src.stem}.json"
    if not rv_p.exists():
        raise SystemExit(f"REVIEW_GATE: {rv_p.name} 없음 — daily_prompt 5단계 심사 루프를 먼저 완료하세요")
    rv = _json.loads(rv_p.read_text(encoding="utf-8"))
    lint = _review(src)
    if (rv.get("final_total") or 0) < 85 or not lint["lint_pass"]:
        raise SystemExit(f"REVIEW_GATE: 심사 {rv.get('final_total')}점 / lint {lint['lint_score']} {lint['errors'][:3]} — 85점·lint 통과 필요")
    print(f"REVIEW_GATE_OK total={rv.get('final_total')} lint={lint['lint_score']}", flush=True)
BODY = ".se-components-wrap > .se-component:not(.se-documentTitle)"


def pause(a=0.6, b=1.3): time.sleep(random.uniform(a, b))


def body_count(fr, probe):
    """본문에 probe 문자열이 몇 번 나오는지 (붙여넣기 성공 판정용)."""
    return fr.evaluate("""(p) => { const t = Array.from(document.querySelectorAll('.se-components-wrap > .se-component:not(.se-documentTitle)')).map(e => e.innerText || '').join(' '); return t.split(p).length - 1; }""", probe)


def make_probe(html):
    import html as H
    inline = re.sub(r"</?(?:b|u|i|s|em|strong|span|a|font)(?=[\s>])[^>]*>", "", html)  # 글자 서식 태그는 공백 없이 제거
    txt = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", inline))).strip()
    words = [w for w in txt.split(" ") if w]
    return " ".join(words[:3])[:20] or txt[:10]


SYNTH_JS = """(html) => {
    const dt = new DataTransfer();
    dt.setData('text/html', html);
    dt.setData('text/plain', html.replace(/<[^>]+>/g, ''));
    const t = document.activeElement || document.body;
    return t.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
}"""


def paste_html(page, fr, html):
    """클립보드 붙여넣기 → 실패(잠금화면 등)하면 paste 이벤트를 직접 보내는 방식으로 대체."""
    probe = make_probe(html)
    before = body_count(fr, probe)
    if os.environ.get("FORCE_SYNTH_PASTE") != "1":
        try:
            fr.evaluate("""async (html) => { await navigator.clipboard.write([new ClipboardItem({
                'text/html': new Blob([html], {type: 'text/html'}),
                'text/plain': new Blob([html.replace(/<[^>]+>/g, '')], {type: 'text/plain'})})]); }""", html)
            pause(); page.keyboard.press("Control+V"); pause(2, 3)
            if body_count(fr, probe) > before:
                return "clipboard"
        except Exception as e:
            print("CLIPBOARD_FAIL", str(e)[:100], flush=True)
    # 대체: 입력 버퍼 프레임 → 에디터 프레임 순으로 paste 이벤트 전송
    for f in [x for x in page.frames if x.name.startswith("input_buffer")] + [fr]:
        try:
            f.evaluate(SYNTH_JS, html); pause(2, 3)
        except Exception as e:
            print("SYNTH_ERR", f.name, str(e)[:80], flush=True); continue
        if body_count(fr, probe) > before:
            return "synthetic:" + (f.name or "main")
    page.screenshot(path=str(D / "post_fail.png"))
    print("FRAMES", [x.name for x in page.frames], "PROBE", probe, "COUNT", body_count(fr, probe), flush=True)
    print("BODYTXT", fr.evaluate("() => Array.from(document.querySelectorAll('.se-components-wrap > .se-component')).map(e => e.className.slice(0,40)+':'+(e.innerText||'').slice(0,40))"), flush=True)
    raise SystemExit("PASTE_FAILED")


def goto_end(page, fr):
    last = fr.locator(f"{BODY}.se-text .se-text-paragraph").last
    box = last.bounding_box()
    # 마지막 줄 왼쪽 끝 클릭 + End → 문단 끝 (오른쪽은 스티커 패널이 가림) (가운데 클릭 시 줄 중간에 끼어드는 문제 방지)
    last.click(position={"x": 2, "y": max(1, box["height"] - 3)}, timeout=15000)
    page.keyboard.press("Control+End"); page.keyboard.press("End"); pause(0.3, 0.6)


def insert_sticker(page, fr, sid):
    """sid 예: motion2d_01-2 (묶음명-번호). 실패하면 건너뜀(글은 계속)."""
    pack = sid.rsplit("-", 1)[0]
    before = fr.locator(f"{BODY}.se-sticker").count()
    try:
        if not fr.locator("button.se-sidebar-element-sticker").first.is_visible():
            fr.locator("button.se-sticker-toolbar-button").first.click(); pause(1.5, 2)
        tab = fr.locator("button.se-tab-button", has_text=pack)
        if tab.count():
            tab.first.evaluate("e => { e.scrollIntoView(); e.click(); }"); pause(1.5, 2.5)  # 탭이 가려져 있어도 클릭
        ok = fr.evaluate("""(sid) => {
            const b = Array.from(document.querySelectorAll('button.se-sidebar-element-sticker')).find(e =>
                [e.getAttribute('aria-label'), e.title, e.innerText, e.getAttribute('data-id')].some(v => v && v.trim() === sid));
            if (!b) return false; b.click(); return true; }""", sid)
        pause(1.5, 2)
        if ok and fr.locator(f"{BODY}.se-sticker").count() > before:
            return True
    except Exception as e:
        print("STICKER_ERR", sid, str(e)[:80], flush=True)
    print("STICKER_SKIP", sid, flush=True)
    return False


def close_sidebar(fr):
    btn = fr.locator(".se-sidebar button[class*=close], .se-sidebar-close-button")
    if btn.count() and btn.first.is_visible():
        btn.first.click(); pause(0.5, 0.8)


def tag_list(fr):
    return [t.replace("#", "").strip() for t in fr.eval_on_selector_all("span[class*=tag__]", "els => els.map(e => e.innerText)")]


with sync_playwright() as p:
    ctx, page = launch(p)
    ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin="https://blog.naver.com")
    ensure_login(ctx, page, wait_sec=120)
    page.on("dialog", lambda d: d.accept())
    if UPDATE:
        page.goto(f"https://blog.naver.com/PostUpdateForm.naver?blogId={BLOG_ID}&logNo={UPDATE}")
        fr = page.main_frame
    else:
        page.goto(f"https://blog.naver.com/{BLOG_ID}?Redirect=Write&")
        try:
            page.wait_for_selector("iframe#mainFrame", timeout=30000)
        except Exception:
            (BASE / "debug").mkdir(exist_ok=True); page.screenshot(path=str(BASE / "debug/editor_fail.png"), full_page=True)
            print("EDITOR_FAIL url=", page.url, "| text=", page.locator("body").inner_text()[:600].replace(chr(10), " / "), flush=True)
            raise
        fr = page.frame(name="mainFrame")
    fr.wait_for_selector(".se-documentTitle", timeout=30000); pause(2, 3)
    for sel in (".se-popup-button-cancel", ".se-help-panel-close-button"):
        if fr.locator(sel).count() and fr.locator(sel).first.is_visible():
            fr.locator(sel).first.click(); pause()

    # 제목
    fr.locator(".se-documentTitle .se-text-paragraph").first.click(); pause()
    if UPDATE:
        page.keyboard.press("Control+A"); page.keyboard.press("Delete"); pause(0.3, 0.6)
    page.keyboard.insert_text(title); pause()
    if fr.locator(".se-documentTitle").first.inner_text().strip() != title:
        raise SystemExit("TITLE_MISMATCH")

    # (수정 모드) 기존 본문 전부 삭제
    if UPDATE:
        for _ in range(3):
            fr.locator(BODY).first.click(); pause()
            page.keyboard.press("Control+A"); pause(0.3, 0.6); page.keyboard.press("Delete"); pause(1, 1.5)
            if fr.locator(BODY).count() <= 1 and not fr.locator(f"{BODY} .se-text-paragraph").first.inner_text().strip():
                break
        print("CLEARED components=", fr.locator(BODY).count(), flush=True)
        if fr.locator(BODY).count() > 1:
            raise SystemExit("CLEAR_FAILED")

    # 본문 + 이미지
    for kind, val in parts:
        goto_end(page, fr)
        if kind == "html":
            close_sidebar(fr)
            print("PASTE", paste_html(page, fr, val), flush=True)
        elif kind == "sticker":
            if fr.locator(f"{BODY} .se-text-paragraph").last.inner_text().strip():
                page.keyboard.press("Enter"); pause(0.3, 0.6)
            print("STICKER", val, insert_sticker(page, fr, val), flush=True)
        else:
            close_sidebar(fr)
            if fr.locator(f"{BODY} .se-text-paragraph").last.inner_text().strip():
                page.keyboard.press("Enter"); pause(0.3, 0.6)
            with page.expect_file_chooser() as fc:
                fr.locator("button.se-image-toolbar-button").first.click()
            fc.value.set_files(val); pause(4, 6)
    n_img = fr.locator(f"{BODY}.se-image").count()
    want_img = sum(1 for k, _ in parts if k == "img")
    print(f"IMAGES={n_img}/{want_img}", flush=True)
    if n_img != want_img:
        page.screenshot(path=str(D / "post_fail.png")); raise SystemExit("IMAGE_COUNT_MISMATCH")

    if os.environ.get("DEBUG_SHOT") == "1":
        fr.locator(".se-documentTitle").first.scroll_into_view_if_needed(); pause()
        page.screenshot(path=str(D / "debug_body.png"), full_page=False)
        (D / "debug_body.html").write_text(fr.evaluate("() => document.querySelector('.se-components-wrap').outerHTML"), encoding="utf-8")
    if not PUBLISH and (UPDATE or os.environ.get("PREVIEW") == "1"):
        print("PREVIEW_ONLY (수정 모드는 --publish 없으면 저장 안 함)", flush=True)
    elif not PUBLISH:
        fr.locator("button[class*=save_btn__]").first.click(); pause(3, 4)
        print(f"SAVED {title}", flush=True)
    else:
        fr.locator("button[class*=publish_btn__]").first.click(); pause(2, 3)
        if category:
            fr.locator("button[class*=selectbox_button]").first.click(); pause()
            fr.locator("[class*=option_list_layer] label", has_text=category).first.click(); pause()
            now = fr.locator("button[class*=selectbox_button]").first.inner_text().strip()
            if now != category:
                raise SystemExit(f"CATEGORY_MISMATCH {now}")
        # 2026-12-13: 글 주제가 '취미'로 들어가던 것 → 육아·결혼으로 통일 (블로그 주제 일관성)
        try:
            lk = fr.locator("a[aria-label='주제 목록 버튼']").first
            TOPIC = os.environ.get("NAVER_TOPIC") or "육아·결혼"
            if lk.count() and TOPIC not in lk.inner_text():
                lk.click(); pause()
                lay = fr.locator("[class*=layer_publish]").first
                lay.get_by_text(TOPIC, exact=True).first.click(); pause()
                lay.get_by_role("button", name="확인").last.click(); pause()
            print("TOPIC", lk.inner_text().strip(), flush=True)
        except Exception as e:
            print("TOPIC_ERR", str(e)[:100], flush=True)
        inp = fr.locator("input[class*=tag_input]").first
        if tag_list(fr):
            inp.click()
            for _ in range(len(tag_list(fr)) + 2):
                page.keyboard.press("Backspace"); time.sleep(0.3)
        for t in tags:
            inp.click(); page.keyboard.insert_text(t); pause(0.4, 0.7)
            page.keyboard.press("Enter"); pause(0.6, 0.9)
        if tag_list(fr) != tags:
            page.screenshot(path=str(D / "post_fail.png")); raise SystemExit(f"TAG_MISMATCH {tag_list(fr)}")
        if NOTICE:
            lab = fr.locator("label", has_text="공지사항")
            print("NOTICE_LABELS", lab.count(), flush=True)
            if lab.count():
                box = fr.locator("input#" + (lab.first.get_attribute("for") or "x")) if lab.first.get_attribute("for") else None
                if not (box and box.count() and box.is_checked()):
                    lab.first.click(); pause()
                print("NOTICE_ON", box.is_checked() if box and box.count() else "?", flush=True)
        if os.environ.get("DEBUG_SHOT") == "1":
            page.screenshot(path=str(D / "publish_layer.png"))
        if SCHED and not UPDATE:
            d = SCHED_DT
            fr.locator("[class*=layer_publish]").first.get_by_text("예약", exact=True).first.click(); pause()
            fr.locator("input[class*=input_date]").first.click(); pause()
            cal = fr.locator(".ui-datepicker").first
            for _ in range(3):
                y = int(cal.locator(".ui-datepicker-year").inner_text().strip())
                mo = int(cal.locator(".ui-datepicker-month").inner_text().strip().rstrip("월"))
                if (y, mo) == (d.year, d.month): break
                cal.locator(".ui-datepicker-next").click(); pause()
            cal.locator("td:not(.ui-state-disabled) button").filter(has_text=re.compile(rf"^{d.day}$")).first.click(); pause()
            fr.locator("select[class*=hour_option]").first.select_option(f"{d.hour:02d}"); pause(0.5, 0.8)
            fr.locator("select[class*=minute_option]").first.select_option(f"{d.minute // 10 * 10:02d}"); pause(0.5, 0.8)
            got = (fr.locator("input[class*=input_date]").first.input_value(), fr.locator("select[class*=hour_option]").first.input_value(),
                   fr.locator("select[class*=minute_option]").first.input_value())
            want = (f"{d.year}. {d.month:02d}. {d.day:02d}", f"{d.hour:02d}", f"{d.minute // 10 * 10:02d}")
            if got != want:
                page.screenshot(path=str(D / "schedule_fail.png")); raise SystemExit(f"SCHEDULE_MISMATCH {got} != {want}")
            print("SCHEDULE_SET", got, flush=True)
        fr.locator("button[class*=confirm_btn]").first.click(); pause(5, 6)
        if SCHED and not UPDATE:
            print(f"SCHEDULED {SCHED_DT:%Y-%m-%d %H:%M}", flush=True)
            ctx.close(); sys.exit(0)
        # 발행된 글 번호: 글 목록에서 제목으로 찾기
        url = f"https://blog.naver.com/{BLOG_ID}/{UPDATE}" if UPDATE else None
        for _ in range(0 if url else 3):
            page.goto(f"https://blog.naver.com/PostList.naver?blogId={BLOG_ID}&categoryNo=0&from=postList"); pause(4, 5)
            for t_, h_ in page.evaluate("() => Array.from(document.querySelectorAll('a')).map(a => [a.innerText.trim(), a.href])"):
                m = re.search(r"logNo=(\d+)", h_)
                if m and t_ == title:
                    url = f"https://blog.naver.com/{BLOG_ID}/{m.group(1)}"; break
            if url: break
            time.sleep(5)
        url = url or f"https://blog.naver.com/{BLOG_ID}"
        print(f"PUBLISHED {url}", flush=True)
    pause(1, 2)
    ctx.close()
