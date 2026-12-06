"""브라우저를 띄워 사용자가 직접 네이버에 로그인하고, 로그인 상태를 profile/ 폴더에 저장한다.
비밀번호는 스크립트가 다루지 않는다."""
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

PROFILE = Path(__file__).parent / "profile"

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(str(PROFILE), headless=False, locale="ko-KR",
                                               viewport={"width": 1280, "height": 900})
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://nid.naver.com/nidlogin.login")
    print("브라우저 창에서 직접 로그인해 주세요 (최대 10분 대기)...", flush=True)
    for _ in range(600):
        if any(c["name"] == "NID_AUT" for c in ctx.cookies("https://naver.com")):
            print("LOGIN_OK", flush=True)
            break
        time.sleep(1)
    else:
        print("LOGIN_TIMEOUT", flush=True)
    time.sleep(2)
    ctx.close()
