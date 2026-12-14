"""성과 피드백 요약 → stats/insights.md (매일 통계 수집 직후 실행, 다음 글 쓰기 전에 Claude가 읽음).
- 읽히는 글 / 안 읽히는 글 (게시물별 누적 조회수)
- 검색에 잡히는 글 / 안 잡히는 글 (index_check 최신 결과, 연속 미노출 일수)
- 카테고리·형식별 노출률·조회수 → 다음 글 방향 (규칙 기반 추천)
- 실제 유입 검색어
"""
import csv, re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

BASE = Path(__file__).parent; S = BASE / "stats"
rd = lambda p, enc="utf-8": list(csv.DictReader(p.open(encoding=enc))) if p.exists() else []
today = date.today()

log = [r for r in rd(BASE / "posts/log.csv", "utf-8-sig") if r["status"] == "PUBLISHED" and r["url"]]
posts, seen = [], set()
for r in log:
    no = r["url"].rstrip("/").split("/")[-1]
    if no in seen: continue
    seen.add(no); posts.append({**r, "logno": no})

# 원고에서 형식(FORMAT) 메타 읽기 (같은 제목이면 최신 파일)
fmt = {}
for f in sorted((BASE / "posts").glob("*.html")):
    t = f.read_text(encoding="utf-8", errors="ignore")
    m, ft = re.search(r"<!--TITLE:\s*(.*?)\s*-->", t), re.search(r"<!--FORMAT:\s*(\w+)", t)
    if m: fmt[m.group(1)] = ft.group(1) if ft else "-"

# 조회수: 날짜별 '오늘 조회수'를 제목 기준으로 누적
views = defaultdict(int)
for r in rd(S / "post_views.csv"):
    try: views[r["title"].strip()] += int(r["views"])
    except ValueError: pass

# 검색 노출: 최신 점검일 결과 + 글별 마지막 노출일
idx = rd(S / "index_check.csv"); last_chk = max((r["checked"] for r in idx), default=None)
cur = {r["logno"]: int(r["rank"]) for r in idx if r["checked"] == last_chk}
ever = defaultdict(lambda: None)
for r in idx:
    if int(r["rank"]): ever[r["logno"]] = max(ever[r["logno"]] or "", r["checked"])

for p in posts:
    p["views"] = views.get(p["title"].strip(), 0)
    p["rank"] = cur.get(p["logno"])
    p["format"] = fmt.get(p["title"], "-")
    p["age"] = (today - date.fromisoformat(p["date"])).days

def rate(key):
    g = defaultdict(lambda: [0, 0, 0])   # 점검된 글 수, 노출 수, 조회수
    for p in posts:
        k = p[key]
        if p["rank"] is not None: g[k][0] += 1; g[k][1] += p["rank"] > 0
        g[k][2] += p["views"]
    return sorted(g.items(), key=lambda kv: (-(kv[1][1] / kv[1][0] if kv[1][0] else 0), -kv[1][2]))

H = {r["date"]: r for r in rd(S / "history.csv")}
days = [today - timedelta(days=i) for i in range(14, 0, -1)]
trend = [(d, H.get(d.isoformat(), {}).get("today")) for d in days]
kw = defaultdict(float)
for r in rd(S / "search_keywords.csv"):
    if date.fromisoformat(r["date"]) >= today - timedelta(days=30):
        try: kw[r["keyword"]] += float(r["share_pct"])
        except ValueError: pass

out = [f"# 성과 피드백 ({today}) — 자동 생성, 주제·형식 고르기 전에 읽을 것", ""]
last = H[max(H)] if H else {}
out += [f"- 최근 통계: {max(H) if H else '-'} 방문 {last.get('today', '-')} / 누적 {last.get('total', '-')} / 이웃 {last.get('neighbors', '-')}",
        "- 최근 14일 하루 방문자: " + " ".join(f"{d:%m/%d}:{v if v not in (None, '', 'None') else '?'}" for d, v in trend)]
if last_chk:
    n = sum(1 for p in posts if (p["rank"] or 0) > 0); m = sum(1 for p in posts if p["rank"] is not None)
    out.append(f"- 검색 노출(제목 그대로 검색, {last_chk} 점검): **{n}/{m}**")
else:
    out.append("- 검색 노출: 아직 점검 기록 없음")

ib = rd(S / "index_body.csv"); lb = max((r["checked"] for r in ib), default=None)
if lb:
    rows_b = [r for r in ib if r["checked"] == lb]; miss = [r for r in rows_b if r["indexed"] == "0"]
    out.append(f"- 검색 등록(본문 문장 검색, {lb}): **{len(rows_b) - len(miss)}/{len(rows_b)}** — 누락된 글은 순위 문제가 아니라 네이버가 검색에 안 넣은 것")
    new_miss = [r for r in miss if (today - date.fromisoformat(r["post_date"])).days >= 3]
    if len(new_miss) >= len(rows_b) * 0.7:
        out.append("- ⚠️ 대부분 누락 상태: 글 수정·재발행·삭제 금지, 하루 1편 유지, 제목·본문에 과한 키워드 반복 금지, 외부 링크 최소화. 콘텐츠 실험보다 '정상 블로그 신호'가 우선")
out += ["", "## 읽히는 글 (누적 조회수 상위) → 이 주제의 후속·연관 글 우선"]
top = sorted([p for p in posts if p["views"]], key=lambda p: -p["views"])[:8]
out += [f"- {p['views']}회 · {p['category']} · {p['format']} · {p['title']}" for p in top] or ["- (아직 없음)"]

out += ["", "## 검색에 잡히는 글 → 제목 방식·형식 참고"]
ok = [p for p in posts if (p["rank"] or 0) > 0]
out += [f"- {p['rank']}위 · {p['category']} · {p['format']} · {p['title']}" for p in ok] or ["- (없음)"]

out += ["", "## 안 읽히고 검색에도 안 잡히는 글 (발행 3일 이상) → 같은 주제·제목 방식 반복 금지"]
bad = [p for p in posts if p["age"] >= 3 and not p["views"] and p["rank"] == 0]
out += [f"- {p['date']} · {p['category']} · {p['format']} · {p['title']}" for p in bad[-15:]] or ["- (없음)"]

# 많이 읽힌 글 vs 안 읽힌 글 — 제목·형식 특징 비교 (발행 3일 이상만)
ib_last = {}
for r in rd(S / "index_body.csv"):
    ib_last[r["logno"]] = r["indexed"]
old_ = [p for p in posts if p["age"] >= 3]
hi = [p for p in old_ if p["views"] >= 3]; lo = [p for p in old_ if p["views"] == 0]
def feat(g):
    if not g: return "-"
    n = len(g); pct = lambda f: f"{100 * sum(1 for p in g if f(p)) // n}%"
    return (f"{n}편 | 제목 평균 {sum(len(p['title']) for p in g) // n}자 | 숫자 포함 {pct(lambda p: re.search(r'[0-9]', p['title']))}"
            f" | 질문형 {pct(lambda p: '?' in p['title'])} | '총정리' {pct(lambda p: '총정리' in p['title'])}"
            f" | 검색등록 {pct(lambda p: ib_last.get(p['logno']) == '1')} | 카테고리 {', '.join(sorted({p['category'] for p in g}))}")
out += ["", "## 많이 읽힌 글(조회 3+) vs 안 읽힌 글(0) 비교 — 차이가 큰 특징을 다음 글에 반영",
        f"- 많이 읽힌 글: {feat(hi)}", f"- 안 읽힌 글: {feat(lo)}"]
out += ["", "## 카테고리별 (노출/점검, 조회수)"]
out += [f"- {k}: 노출 {v[1]}/{v[0]}, 조회 {v[2]}" for k, v in rate("category")]
out += ["", "## 형식별 (노출/점검, 조회수) — '-'는 형식 로테이션 이전 글"]
out += [f"- {k}: 노출 {v[1]}/{v[0]}, 조회 {v[2]}" for k, v in rate("format")]

out += ["", "## 실제 유입 검색어 (최근 30일, 비중 합) → 이 표현 그대로 제목·소제목 후보"]
out += [f"- {k} ({v:.0f})" for k, v in sorted(kw.items(), key=lambda kv: -kv[1])[:15]] or ["- (없음)"]

# 규칙 기반 추천
rec = []
cats = rate("category")
good_c = [k for k, v in cats if v[1] or v[2] >= 3]
dead_c = [k for k, v in cats if v[0] >= 3 and not v[1] and v[2] == 0]
if good_c: rec.append(f"반응 있는 카테고리 우선: {', '.join(good_c[:3])}")
if dead_c: rec.append(f"3편 이상 썼는데 노출·조회 0인 카테고리는 이번 주 쉬기: {', '.join(dead_c)}")
fm = [(k, v) for k, v in rate("format") if k != "-" and v[0] >= 2]
if fm and fm[0][1][1]: rec.append(f"노출이 된 형식: {fm[0][0]} — 비중을 늘리되 직전 2편과는 다르게")
if last_chk and posts and sum(1 for p in posts if (p["rank"] or 0) > 0) / max(1, len(cur)) < 0.2:
    rec.append("노출률 20% 미만: 템플릿 느낌을 더 줄일 것 (도입·소제목·마무리 문장 새로, 카드 1장 이하, 짧고 구체적인 롱테일 제목)")
out += ["", "## 이번 글에 적용할 것 (자동 추천)"] + [f"- {x}" for x in rec or ["데이터가 아직 적음: 기존 지침대로"]]

strategy = S / "strategy.md"
if strategy.exists():
    out += ["", "## 주간 전략 메모 (stats/strategy.md)", strategy.read_text(encoding="utf-8").strip()]

(S / "insights.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
