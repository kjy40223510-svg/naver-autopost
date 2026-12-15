"""GitHub Actions용 1회 실행 (run_daily.ps1의 리눅스판).
하루 한도·60분 간격 확인 → claude -p 로 daily_prompt.md 실행.
사용: python run_ci.py              # 발행
      python run_ci.py --dry        # 네이버 임시저장까지만 (발행 안 함)
      python run_ci.py --dry-run    # 오프라인: 원고·카드·심사까지만 (네이버 접속·post.py 실행 안 함, log.csv 안 건드림)
      python run_ci.py --refresh    # 기존 글 최신화 (refresh_prompt.md)
      python run_ci.py --ahead 4    # (PC용) 오늘~4일 뒤까지 비어 있는 날을 네이버 '예약 발행'으로 채움 → PC가 꺼져 있어도 매일 19:00 발행"""
import csv, shutil, subprocess, sys, time
from datetime import datetime, timedelta
from pathlib import Path

BASE = Path(__file__).parent
OFFLINE = "--dry-run" in sys.argv
DRY = "--dry" in sys.argv
REFRESH = "--refresh" in sys.argv
now = datetime.now()  # 워크플로에서 TZ=Asia/Seoul
today = now.strftime("%Y-%m-%d")
limit = 1  # 하루 최대 발행 수 (2026-12-09: 5→3, 2026-12-11: 3→1 — 12/7 이후 글 21개 전부 검색 미노출, 양산형 판정 대응)
ov = BASE / "posts" / "limit_override.txt"
if ov.exists():
    for l in ov.read_text(encoding="utf-8").splitlines():
        if l.startswith(today + "="):
            limit = int(l.split("=")[1])
log = BASE / "posts" / "log.csv"


def published():
    if not log.exists():
        return []
    return [r for r in csv.DictReader(log.open(encoding="utf-8-sig")) if r["status"] in ("PUBLISHED", "SCHEDULED")]


SCRIPTS = ["make_cards.py", "stock_photo.py", "post.py", "count_chars.py", "keywords.py", "keyword_score.py", "scripts/review_post.py", "scripts/analyze_blog_bench.py"]
ALLOWED = ",".join(["WebSearch", "WebFetch", "Read", "Write", "Edit", "Glob", "Grep"] +
                   [f"Bash({py} {s}:*)" for s in SCRIPTS for py in ("python", "python3")] +
                   ["Bash(agent-reach youtube:*)", "Bash(agent-reach web:*)"])
RULES = ("Run every script exactly as `python <script> <args>` from the current folder "
         "(no cd, no env-var prefix, no python3, no pipes or &&). ")

CODEX_NOTE = (" (You are Codex running as a fallback because Claude failed or hit its usage limit. "
              "Tool names in the instructions may differ: read/write files and run `python <script>` commands directly. "
              "First check posts/log.csv and the newest posts/*.html: if a draft from the last 2 hours already exists, reuse it instead of writing a new one.)")


def agent(prompt, n0, need_row=True):
    """Claude로 실행 → 실패(한도 소진 등)하거나 새 글 기록이 없으면 Codex(ChatGPT 로그인)로 1회 대체."""
    r = subprocess.run(["claude", "-p", prompt, "--allowedTools", ALLOWED], cwd=BASE)
    if r.returncode == 0 and (not need_row or len(published()) > n0):
        return 0
    cx = shutil.which("codex")
    if not cx:
        return r.returncode or 3
    # shortcut: Claude가 예약까지 하고 log 기록 전에 죽으면 Codex가 같은 날 한 편 더 걸 수 있음 — 중복 보이면 log/draft 확인 로직 추가
    print("FALLBACK_CODEX", flush=True)
    return subprocess.run([cx, "exec", "--skip-git-repo-check", "-s", "workspace-write",
                           "-c", "sandbox_workspace_write.network_access=true", prompt + CODEX_NOTE], cwd=BASE).returncode


if "--ahead" in sys.argv:
    days = int(sys.argv[sys.argv.index("--ahead") + 1]); HOUR = "19:00"
    made = 0
    for i in range(0, days + 1):
        d = (now + timedelta(days=i)).strftime("%Y-%m-%d")
        if any(r["date"] == d for r in published()):
            continue
        when = datetime.strptime(f"{d} {HOUR}", "%Y-%m-%d %H:%M")
        if when < now + timedelta(minutes=30):
            continue   # 오늘 19시가 이미 지났거나 임박 → 내일부터
        if made >= 3:
            print("AHEAD_PAUSE: 한 번에 최대 3편만 예약 (나머지는 다음 실행 때)"); break
        mode = f"SCHEDULE={d} {HOUR} (publish with --publish --schedule \"{d} {HOUR}\"; log as SCHEDULED)"
        prompt = (f"Read daily_prompt.md in the current folder and follow it exactly to write and schedule one blog post. "
                  f"Mode: {mode}. Daily limit for {d}: 1 post. Ignore any DRY_RUN environment variable; use this mode. "
                  f"{RULES}Write your final summary in Korean.")
        print("schedule claude:", d, HOUR, flush=True)
        n0 = len(published())
        agent(prompt, n0)
        if len(published()) <= n0:
            print(f"NO_NEW_SCHEDULE {d}: 예약 실패, 중단", flush=True); sys.exit(3)
        made += 1
        time.sleep(300)  # 에디터 세션 사이 간격
    print(f"AHEAD_DONE made={made}"); sys.exit(0)


rows = published()
if not (DRY or OFFLINE or REFRESH):
    n = sum(r["date"] == today for r in rows)
    if n >= limit:
        print(f"DAILY_LIMIT {n}/{limit}, skip"); sys.exit(0)
    done = [r for r in rows if r["status"] == "PUBLISHED"]   # 간격 계산은 이미 발행된 글만
    if done:
        last = max(datetime.strptime(f'{r["date"]} {r["time"]}', "%Y-%m-%d %H:%M") for r in done)
        if now - last < timedelta(minutes=60):
            print(f"GAP: last publish {last:%H:%M}, skip"); sys.exit(0)

if OFFLINE:
    mode = ("OFFLINE_DRY_RUN (do steps 0-5 including cards and the review loop, but NEVER run post.py, "
            "do NOT touch posts/log.csv; save the draft as posts/YYYYMMDD_HHMM_<slug>.html and the review JSON as usual)")
elif DRY:
    mode = "DRY_RUN=1 (test mode: run post.py WITHOUT --publish, temp-save only)"
else:
    mode = "DRY_RUN=0 (publish with --publish)"
if REFRESH:
    prompt = f"Read refresh_prompt.md in the current folder and follow it exactly. Mode: {mode}. {RULES}Write your final summary in Korean."
else:
    prompt = (f"Read daily_prompt.md in the current folder and follow it exactly to write and post one blog post. "
              f"Mode: {mode}. Daily limit today: {limit} posts. Ignore any DRY_RUN environment variable; use this mode. "
              f"{RULES}Write your final summary in Korean.")
allowed = ALLOWED
print("start claude:", mode, flush=True)
rc = agent(prompt, len(rows), need_row=not (DRY or OFFLINE or REFRESH))
if rc != 0:
    sys.exit(rc)
# 발행 모드인데 새 글이 안 올라갔으면 실패 처리 → GitHub 실패 알림 메일
if not (DRY or OFFLINE or REFRESH) and len(published()) <= len(rows):
    print("NO_NEW_POST: 이번 회차에 발행된 글이 없습니다 (권한 거부·품질 미달·오류). 위 로그 확인.", flush=True)
    sys.exit(3)
