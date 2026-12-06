"""GitHub Actions용 1회 실행 (run_daily.ps1의 리눅스판).
하루 한도·60분 간격 확인 → claude -p 로 daily_prompt.md 실행. 사용: python run_ci.py [--dry]"""
import csv, os, subprocess, sys
from datetime import datetime, timedelta
from pathlib import Path

BASE = Path(__file__).parent
DRY = "--dry" in sys.argv
REFRESH = "--refresh" in sys.argv  # 기존 글 최신화 모드 (refresh_prompt.md)
now = datetime.now()  # 워크플로에서 TZ=Asia/Seoul
today = now.strftime("%Y-%m-%d")
limit = 5  # 하루 최대 발행 수
ov = BASE / "posts" / "limit_override.txt"
if ov.exists():
    for l in ov.read_text(encoding="utf-8").splitlines():
        if l.startswith(today + "="):
            limit = int(l.split("=")[1])
rows = []
log = BASE / "posts" / "log.csv"
if log.exists():
    rows = [r for r in csv.DictReader(log.open(encoding="utf-8-sig")) if r["status"] == "PUBLISHED"]
if not DRY and not REFRESH:
    n = sum(r["date"] == today for r in rows)
    if n >= limit:
        print(f"DAILY_LIMIT {n}/{limit}, skip"); sys.exit(0)
    if rows:
        last = max(datetime.strptime(f'{r["date"]} {r["time"]}', "%Y-%m-%d %H:%M") for r in rows)
        if now - last < timedelta(minutes=60):
            print(f"GAP: last publish {last:%H:%M}, skip"); sys.exit(0)
mode = "DRY_RUN=1 (test mode: run post.py WITHOUT --publish, temp-save only)" if DRY else "DRY_RUN=0 (publish with --publish)"
prompt = (f"Read refresh_prompt.md in the current folder and follow it exactly. Mode: {mode}. Write your final summary in Korean.") if REFRESH else (f"Read daily_prompt.md in the current folder and follow it exactly to write and post one blog post. "
          f"Mode: {mode}. Daily limit today: {limit} posts. Ignore any DRY_RUN environment variable; use this mode. "
          f"Write your final summary in Korean.")
allowed = ("WebSearch,WebFetch,Read,Write,Edit,Glob,Grep,Bash(python make_cards.py:*),"
           "Bash(python post.py:*),Bash(python count_chars.py:*),Bash(python keywords.py:*)")
print("start claude:", mode, flush=True)
r = subprocess.run(["claude", "-p", prompt, "--allowedTools", allowed], cwd=BASE)
sys.exit(r.returncode)
