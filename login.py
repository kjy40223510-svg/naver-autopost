"""브라우저를 띄워 사용자가 직접 네이버에 로그인하고, 로그인 상태를 profile/ 폴더와 auth_state.json에 저장한다.
비밀번호는 스크립트가 다루지 않는다.
'로그인 상태 유지'가 꺼져 있으면 쿠키가 세션 쿠키라 몇 시간 뒤 GitHub Actions에서 풀린다 → 경고하고 실패 코드로 끝낸다."""
import json, os, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from common import my_blog, BLOG_ID

PROFILE = Path(os.environ.get("NAVER_PROFILE") or Path(__file__).parent / "profile")
ok = False
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(str(PROFILE), headless=False, locale="ko-KR",
                                               viewport={"width": 1280, "height": 900})
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    # 이미 로그인된 세션이 '유지' 없이 저장돼 있으면 로그아웃부터 해서 새로 로그인하게 한다
    aut = [c for c in ctx.cookies("https://naver.com") if c["name"] == "NID_AUT"]
    if aut and aut[0].get("expires", -1) <= 0:
        page.goto("https://nid.naver.com/nidlogin.logout"); time.sleep(2)
    if aut and my_blog(page) != BLOG_ID:  # 다른 계정이면 이 프로필의 쿠키만 비운다(다른 프로필 세션은 그대로)
        print("WRONG_ACCOUNT: 다른 계정이라 다시 로그인합니다", flush=True)
        ctx.clear_cookies()
    page.goto("https://nid.naver.com/nidlogin.login")
    try:  # '로그인 상태 유지'를 미리 켜 둔다 (아이디·비밀번호는 사람이 입력)
        keep = page.locator("#keep, input[name=nvlong]").first
        if not keep.is_checked(timeout=5000):
            page.get_by_text("로그인 상태 유지", exact=True).first.click(timeout=5000)
        print("KEEP", keep.is_checked(), flush=True)
    except Exception as e:
        print("KEEP_ERR", str(e)[:200], [x for x in page.evaluate("() => Array.from(document.querySelectorAll('input[type=checkbox],[role=checkbox]')).map(e => e.outerHTML.slice(0,160))")], flush=True)
    print("=" * 60)
    print("브라우저 창에서 직접 로그인해 주세요 (최대 10분 대기)")
    print("★ 로그인 버튼 누르기 전에 [로그인 상태 유지]를 꼭 체크하세요 ★")
    print("=" * 60, flush=True)
    for _ in range(600):
        aut = [c for c in ctx.cookies("https://naver.com") if c["name"] == "NID_AUT"]
        if aut:
            time.sleep(3)
            if my_blog(page) != BLOG_ID:
                print(f"WRONG_ACCOUNT: {BLOG_ID} 아이디로 로그인해야 해요. 저장하지 않았어요.", flush=True)
                ctx.clear_cookies(); break
            (Path(__file__).parent / "auth_state.json").write_text(json.dumps(ctx.storage_state(), ensure_ascii=False), encoding="utf-8")
            if aut[0].get("expires", -1) > 0:
                ok = True
                print("LOGIN_OK (로그인 상태 유지 확인됨)", flush=True)
            else:
                print("LOGIN_NO_KEEP: '로그인 상태 유지'가 체크되지 않았어요. 이대로면 몇 시간 뒤 자동 발행이 또 풀립니다.\n"
                      "  → 다시 실행해서 체크하고 로그인해 주세요.", flush=True)
            break
        time.sleep(1)
    else:
        print("LOGIN_TIMEOUT", flush=True)
    time.sleep(2)
    ctx.close()
sys.exit(0 if ok else 1)
