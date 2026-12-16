"""이웃 소통 목록: 결혼 준비·신혼 블로거의 '최근 글' 10개 → stats/engage_list.md
운영자가 직접 방문해 읽고 댓글·서로이웃 신청 (자동 댓글·자동 이웃신청은 하지 않음 — 스팸 판정).
네이버 검색 공개 페이지만 읽음(로그인 없음). 이미 안내한 블로그는 stats/engaged.csv로 제외."""
import csv, random, re, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

BASE = Path(__file__).parent; S = BASE / "stats"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36"}
QUERIES = ["결혼준비 후기", "웨딩홀 투어", "스드메 후기", "신혼집 구하기", "혼수 준비", "상견례 후기",
           "청첩장 모임", "신혼여행 준비", "예비신부 일상", "신혼부부 대출 후기"]
ME = "two-of-us-wedding"
REL = re.compile(r"웨딩|결혼|신혼|스드메|예식|상견례|청첩|신부|신랑|혼수|프로포즈|본식|예비|드레스|웨딩홀|혼인")
NOT = re.compile(r"열애|옥순|영숙|연예|MC|아이돌|배우|가수|결별|이혼|기자|[0-9]+기 ")
done_f = S / "engaged.csv"
done = {r[0] for r in csv.reader(done_f.open(encoding="utf-8"))} if done_f.exists() else set()

picks, seen = [], set()
for q in random.sample(QUERIES, len(QUERIES)):
    url = "https://search.naver.com/search.naver?ssc=tab.blog.all&nso=so%3Add&query=" + urllib.parse.quote(q)
    try:
        h = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read().decode("utf-8", "ignore")
    except Exception as e:
        print("SEARCH_ERR", q, str(e)[:80]); continue
    for u, bid, _, t in re.findall(r'href="(https://blog\.naver\.com/([A-Za-z0-9_-]+)/(\d+))"[^>]*>(.*?)</a>', h, re.S):
        t = re.sub(r"<[^>]+>", "", t).replace("새 창 열림", "").strip()
        if bid == ME or bid in done or bid in seen or not 8 <= len(t) <= 60 or not REL.search(t) or NOT.search(t):  # 60자 넘으면 제목이 아니라 본문 요약
            continue
        seen.add(bid); picks.append((q, bid, u, t))
        if sum(1 for p in picks if p[0] == q) >= 2:
            break
picks = picks[:10]
out = [f"# 오늘의 이웃 소통 목록 ({date.today()}) — 하루 10분",
       "", "글을 끝까지 읽고, 내용에 맞는 댓글 한 줄 + 서로이웃 신청. 복붙 댓글·홍보 링크는 금지(스팸 신고 대상).", ""]
out += [f"{i}. [{t[:45]}]({u}) — `{q}`" for i, (q, bid, u, t) in enumerate(picks, 1)]
(S / "engage_list.md").write_text("\n".join(out) + "\n", encoding="utf-8")
with done_f.open("a", encoding="utf-8", newline="") as fp:
    csv.writer(fp).writerows([[bid, date.today().isoformat()] for _, bid, _, _ in picks])
print("ENGAGE_LIST", len(picks))
