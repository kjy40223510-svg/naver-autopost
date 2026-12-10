"""브라우저를 띄워 사용자가 직접 네이버에 로그인하고, 로그인 상태를 profile/ 폴더에 저장한다.
비밀번호는 스크립트가 다루지 않는다."""
import json, time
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
            time.sleep(3)
            (Path(__file__).parent / "auth_state.json").write_text(json.dumps(ctx.storage_state(), ensure_ascii=False), encoding="utf-8")
            print("LOGIN_OK (auth_state.json 갱신 — GitHub 시크릿 NAVER_AUTH_STATE도 이 파일로 갱신 필요)", flush=True)
            break
        time.sleep(1)
    else:
        print("LOGIN_TIMEOUT", flush=True)
    time.sleep(2)
    ctx.close()
