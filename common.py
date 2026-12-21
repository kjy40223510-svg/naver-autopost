"""공통: 브라우저 실행 + 로그인 보장. 비밀번호는 다루지 않고, 사용자가 창에서 직접 로그인한다."""
import json, os, re, time
from pathlib import Path

BASE = Path(__file__).parent
BLOG_ID = os.environ.get("NAVER_BLOG_ID") or "two-of-us-wedding"  # 새 블로그(money_blog)는 env로 바꿔 씀
STATE = BASE / "auth_state.json"   # 쿠키 저장 파일 (외부 공유 금지)
# 한국 서버(셀프 호스티드 러너): 작업 폴더가 매번 지워지므로 브라우저 프로필을 밖(NAVER_PROFILE)에 둔다.
# 이 경우 로그인은 그 서버에서 직접 한 것만 쓰고, 다른 곳의 쿠키 파일은 섞지 않는다.
PROFILE = Path(os.environ.get("NAVER_PROFILE") or BASE / "profile")


def launch(p):
    ctx = p.chromium.launch_persistent_context(str(PROFILE), headless=False, locale="ko-KR",
                                               viewport={"width": 1280, "height": 900})
    if STATE.exists() and not os.environ.get("NAVER_PROFILE"):
        ctx.add_cookies(json.loads(STATE.read_text(encoding="utf-8"))["cookies"])
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    return ctx, page


def logged_in(ctx):
    names = {c["name"] for c in ctx.cookies("https://naver.com")}
    return "NID_AUT" in names and "NID_SES" in names


def my_blog(page):
    """지금 로그인된 계정의 블로그 ID (모르면 None)."""
    page.goto("https://blog.naver.com/MyBlog.naver"); time.sleep(3)
    m = re.search(r"blog\.naver\.com/([A-Za-z0-9_-]+)/?(?:\?.*)?$", page.url)
    return m.group(1) if m else None


def ensure_login(ctx, page, wait_sec=600):
    page.goto("https://www.naver.com")
    time.sleep(2)
    if not logged_in(ctx) and os.environ.get("CI"):
        raise SystemExit("NEED_LOGIN: 네이버 쿠키 만료 - PC에서 login.py로 다시 로그인 후 NAVER_AUTH_STATE 시크릿 갱신 필요")
    if not logged_in(ctx):
        page.goto("https://nid.naver.com/nidlogin.login")
        print("NEED_LOGIN: 브라우저 창에서 직접 로그인해 주세요 ('로그인 상태 유지' 체크 권장)", flush=True)
        for _ in range(wait_sec):
            if logged_in(ctx):
                break
            time.sleep(1)
        else:
            raise SystemExit("LOGIN_TIMEOUT")
        time.sleep(2)
    blog = my_blog(page)
    if blog != BLOG_ID:
        raise SystemExit(f"WRONG_ACCOUNT: {blog} 로 로그인돼 있음 ({BLOG_ID} 필요)")
    if not os.environ.get("NAVER_PROFILE"):  # 별도 프로필(새 블로그)의 쿠키로 옛 블로그 저장 파일을 덮어쓰지 않는다
        STATE.write_text(json.dumps(ctx.storage_state(), ensure_ascii=False), encoding="utf-8")
    print("LOGIN_OK", flush=True)
