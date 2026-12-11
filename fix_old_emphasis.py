"""이미 발행된 글의 형광펜 정리 (하루 N개씩 천천히 — 네이버 보안 로그아웃 방지).
log.csv의 PUBLISHED 글 중 원고에 형광펜이 2곳 이상 남았거나 예전 17px 중요 문구가 있는 글을 오래된 순으로 N개 골라
tidy_emphasis로 정리 → post.py --update 로 교체. 글 사이 간격 GAP_MIN분.
사용: python fix_old_emphasis.py [--n 2] [--gap 30] [--dry]"""
import csv, re, subprocess, sys, time
from pathlib import Path
from tidy_emphasis import tidy, HL

BASE = Path(__file__).parent
SKIP = {"224510376650", "224508842959", "224507684034"}   # 사용자가 직접 삭제하기로 한 글
a = sys.argv[1:]
N = int(a[a.index("--n") + 1]) if "--n" in a else 2
GAP = int(a[a.index("--gap") + 1]) if "--gap" in a else 30
DRY = "--dry" in a

files = {}
for f in sorted((BASE / "posts").glob("*.html")):          # 같은 제목이면 뒤쪽(_v3 등 최신본)이 이김
    m = re.search(r"<!--TITLE:\s*(.*?)-->", f.read_text(encoding="utf-8"))
    if m: files[m.group(1).strip()] = f

todo = []
for r in csv.DictReader((BASE / "posts" / "log.csv").open(encoding="utf-8-sig")):
    no = r["url"].rstrip("/").split("/")[-1]
    f = files.get(r["title"])
    if r["status"] != "PUBLISHED" or not no.isdigit() or no in SKIP or not f or f.name.startswith("_"):
        continue
    t = f.read_text(encoding="utf-8")
    if len(HL.findall(t)) >= 2 or "font-size:17px" in t:
        todo.append((no, f))
print(f"남은 글 {len(todo)}개, 이번에 {min(N, len(todo))}개", flush=True)

for k, (no, f) in enumerate(todo[:N]):
    raw = f.read_text(encoding="utf-8"); new, hl, key = tidy(raw)
    print(f"[{no}] {f.name}: 형광펜 {len(HL.findall(raw))}→{hl}, 중요 문구 {key}", flush=True)
    if DRY:
        continue
    f.write_text(new, encoding="utf-8")
    r = subprocess.run([sys.executable, "post.py", str(f.relative_to(BASE)), "--update", no, "--publish"],
                       cwd=BASE, capture_output=True, text=True, encoding="utf-8")
    ok = "PUBLISHED" in r.stdout
    print(f"[{no}] {'UPDATED' if ok else 'FAILED'} {r.stdout.strip().splitlines()[-1:] if r.stdout.strip() else ''} {r.stderr.strip()[-300:] if not ok else ''}", flush=True)
    if not ok:
        f.write_text(raw, encoding="utf-8")       # 실패하면 원고 되돌림 (다음에 다시 시도)
        if "NEED_LOGIN" in r.stdout + r.stderr or "rcaptcha" in r.stderr:
            raise SystemExit("NEED_LOGIN — 중단")
    if k + 1 < min(N, len(todo)):
        time.sleep(GAP * 60)
