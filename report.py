"""주간 리포트 (마크다운) → stdout. GitHub 이슈로 올려 메일 알림."""
import csv
from datetime import datetime, timedelta, date
from pathlib import Path

BASE = Path(__file__).parent
H = list(csv.DictReader((BASE / "stats" / "history.csv").open(encoding="utf-8")))
L = list(csv.DictReader((BASE / "posts" / "log.csv").open(encoding="utf-8-sig")))
today = date.today(); wk = today - timedelta(days=7)
iv = lambda v: int(v) if v not in (None, "", "None") else None
# 날짜별 마지막 기록의 '오늘' = 그날 방문자
daily = {}
for r in H:
    daily[r["date"]] = r
days = sorted(d for d in daily if wk <= date.fromisoformat(d) < today)
visits = [iv(daily[d]["today"]) or 0 for d in days]
last = daily[max(daily)] if daily else {}
first_wk = daily[days[0]] if days else last
pub = [r for r in L if r["status"] == "PUBLISHED" and wk <= date.fromisoformat(r["date"]) < today]
cats = {}
for r in pub:
    cats[r["category"]] = cats.get(r["category"], 0) + 1
posts = iv(last.get("posts")) or 0; nb = iv(last.get("neighbors")) or 0
avg = sum(visits) / len(visits) if visits else 0
OPEN = date(2026, 8, 17)  # 첫 글 날짜 (블로그 개설일 추정)
age = (today - OPEN).days
bar = lambda cur, goal: "🟩" * min(10, int(cur / goal * 10)) + "⬜" * (10 - min(10, int(cur / goal * 10))) + f" {cur:,}/{goal:,}"
out = [f"## 📊 두리살림 연구소 주간 리포트 ({wk:%m/%d}~{today - timedelta(days=1):%m/%d})", "",
       "| 항목 | 이번 주 |", "|---|---|",
       f"| 방문자 합계 | **{sum(visits):,}명** (하루 평균 {avg:.0f}명) |",
       f"| 이웃 | **{nb:,}명** (주간 {nb - (iv(first_wk.get('neighbors')) or nb):+d}) |",
       f"| 전체 글 | {posts}개 (이번 주 발행 {len(pub)}편) |",
       f"| 카테고리별 | {', '.join(f'{k} {v}' for k, v in cats.items()) or '-'} |", "",
       "### 🎯 목표", f"- 이웃 1,000명: {bar(nb, 1000)}",
       "### 💰 애드포스트 신청 조건 (흔히 알려진 기준, 공식 수치 비공개)",
       f"- 글 50개: {bar(posts, 50)}", f"- 하루 방문자 100명: {bar(int(avg), 100)}",
       f"- 개설 90일: {bar(min(age, 90), 90)}",
       ("\n> ✅ **세 조건 모두 충족! 애드포스트 신청해 보세요** → https://adpost.naver.com" if posts >= 50 and avg >= 100 and age >= 90 else ""),
       "", "### 📝 이번 주 발행 글"] + [f"- [{r['title']}]({r['url']})" for r in pub] + \
      ["", "_자동 생성 · 방문자 수는 매일 23:50 기준 네이버 '오늘' 수치_"]
print("\n".join(out))
