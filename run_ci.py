"""GitHub Actions용 1회 실행 (run_daily.ps1의 리눅스판).
하루 한도·60분 간격 확인 → claude -p 로 daily_prompt.md 실행.
사용: python run_ci.py              # 발행
      python run_ci.py --dry        # 네이버 임시저장까지만 (발행 안 함)
      python run_ci.py --dry-run    # 오프라인: 원고·카드·심사까지만 (네이버 접속·post.py 실행 안 함, log.csv 안 건드림)
      python run_ci.py --refresh    # 기존 글 최신화 (refresh_prompt.md)"""
import csv, subprocess, sys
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
    return [r for r in csv.DictReader(log.open(encoding="utf-8-sig")) if r["status"] == "PUBLISHED"]


rows = published()
if not (DRY or OFFLINE or REFRESH):
    n = sum(r["date"] == today for r in rows)
    if n >= limit:
        print(f"DAILY_LIMIT {n}/{limit}, skip"); sys.exit(0)
    if rows:
        last = max(datetime.strptime(f'{r["date"]} {r["time"]}', "%Y-%m-%d %H:%M") for r in rows)
        if now - last < timedelta(minutes=60):
            print(f"GAP: last publish {last:%H:%M}, skip"); sys.exit(0)

if OFFLINE:
    mode = ("OFFLINE_DRY_RUN (do steps 0-5 including cards and the review loop, but NEVER run post.py, "
            "do NOT touch posts/log.csv; save the draft as posts/YYYYMMDD_HHMM_<slug>.html and the review JSON as usual)")
elif DRY:
    mode = "DRY_RUN=1 (test mode: run post.py WITHOUT --publish, temp-save only)"
else:
    mode = "DRY_RUN=0 (publish with --publish)"
RULES = ("Run every script exactly as `python <script> <args>` from the current folder "
         "(no cd, no env-var prefix, no python3, no pipes or &&). ")
if REFRESH:
    prompt = f"Read refresh_prompt.md in the current folder and follow it exactly. Mode: {mode}. {RULES}Write your final summary in Korean."
else:
    prompt = (f"Read daily_prompt.md in the current folder and follow it exactly to write and post one blog post. "
              f"Mode: {mode}. Daily limit today: {limit} posts. Ignore any DRY_RUN environment variable; use this mode. "
              f"{RULES}Write your final summary in Korean.")
scripts = ["make_cards.py", "stock_photo.py", "post.py", "count_chars.py", "keywords.py", "keyword_score.py", "scripts/review_post.py", "scripts/analyze_blog_bench.py"]
allowed = ",".join(["WebSearch", "WebFetch", "Read", "Write", "Edit", "Glob", "Grep"] +
                   [f"Bash({py} {s}:*)" for s in scripts for py in ("python", "python3")])
print("start claude:", mode, flush=True)
r = subprocess.run(["claude", "-p", prompt, "--allowedTools", allowed], cwd=BASE)
if r.returncode != 0:
    sys.exit(r.returncode)
# 발행 모드인데 새 글이 안 올라갔으면 실패 처리 → GitHub 실패 알림 메일
if not (DRY or OFFLINE or REFRESH) and len(published()) <= len(rows):
    print("NO_NEW_POST: 이번 회차에 발행된 글이 없습니다 (권한 거부·품질 미달·오류). 위 로그 확인.", flush=True)
    sys.exit(3)
