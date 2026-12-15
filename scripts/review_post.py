"""원고 자동 검사 (규칙 기반 lint + 구조 점수). 4축 심사(LLM) 전에 반드시 통과해야 함.
사용: python scripts/review_post.py posts/X.html [--kw "메인 키워드"]
출력: JSON {lint_score, lint_pass, errors[], warnings[], metrics{}}  · lint_pass = 오류 0개 & 점수 80 이상"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from analyze_blog_bench import metrics_from_draft  # noqa: E402

# 과장·단정 (표시광고 리스크) / 지어낸 경험 / 깨지는 이모지 / 깨지는 태그
HYPE = ["무조건", "역대급", "완벽", "보장", "최저가", "1위", "유일한", "절대 손해", "대박", "꿀템", "강력 추천", "놓치면 후회"]
FAKE = ["저희 부부", "써보니", "써봤", "다녀왔", "직접 사용해", "제가 받아", "우리 집은 이번에", "실제로 신청해 보니"]
BAD_EMOJI = "🥲🫶🥹🫠🫡🫣🫢🫤🥸🧌🪄🫰🫱🫲🫳🫴"
BAD_TAGS = ["<table", "<h1", "<h2", "<h3", "<h4", "<mark", "<script", "<iframe"]


def review(path, kw=""):
    raw = Path(path).read_text(encoding="utf-8")
    meta = lambda k: (re.search(rf"<!--{k}:\s*(.*?)-->", raw) or [None, ""])[1].strip()
    title, cat = meta("TITLE"), meta("CATEGORY")
    tags = [t.strip() for t in meta("TAGS").split(",") if t.strip()]
    kw = kw or (tags[0] if tags else "")
    m = metrics_from_draft(path, kw)
    body = re.sub(r"<!--.*?-->", " ", raw, flags=re.S)
    plain = re.sub(r"<[^>]+>", " ", body)
    E, W = [], []
    # --- 오류 (발행 차단)
    if not title: E.append("제목 없음")
    if not cat: E.append("카테고리 없음")
    for w in HYPE:
        if w in plain: E.append(f"과장 표현: '{w}'")
    # '100%'는 정책 수치(평균소득 100%)는 허용, 홍보성 결합만 차단
    for mm in re.finditer(r"100\s*%\s*(무료|보장|당첨|성공|확실|만족|환급)", plain):
        E.append(f"과장 표현: '{mm.group(0)}'")
    for w in FAKE:
        if w in plain: E.append(f"지어낸 경험 의심: '{w}'")
    for ch in BAD_EMOJI:
        if ch in raw: E.append(f"네이버에서 깨지는 이모지: {ch}")
    for t in BAD_TAGS:
        if t in raw.lower(): E.append(f"서식 깨지는 태그: {t}")
    if "기준" not in plain[-400:]: E.append("마지막에 기준일 표기 없음")
    # 검색량: 메인 키워드 월 검색수 300 미만이면 발행 차단 (keyword_score.py 결과를 <!--KW_MONTHLY: N--> 로 기록)
    import os as _os
    kwm = meta("KW_MONTHLY")
    if kwm.isdigit():
        if int(kwm) < 300: E.append(f"메인 키워드 월 검색수 {kwm} (300 미만 — 주제를 바꿀 것)")
    elif _os.environ.get("NAVER_AD_SECRET"):
        E.append("KW_MONTHLY 기록 없음 — keyword_score.py 월 검색수를 <!--KW_MONTHLY: N--> 로 남길 것")
    if "투오브어스" in plain and "운영" not in plain and "<!--CTA: twoofus-->" not in raw:
        E.append("투오브어스 언급에 운영자 표시 없음")
    for p in re.findall(r"<!--IMG:\s*(.*?)-->", raw):
        q = Path(p.strip()); q = q if q.is_absolute() else ROOT / q
        if not q.exists(): E.append(f"이미지 파일 없음: {p.strip()}")
    # --- 점수 (100점, 항목별 감점)
    score = 100
    def need(ok, pts, msg):
        nonlocal score
        if not ok: score -= pts; W.append(f"-{pts} {msg}")
    need(28 <= m["title_len"] <= 42, 6, f"제목 {m['title_len']}자 (권장 28~42)")
    need(m["kw_pos"] == 0 if kw else True, 6, f"제목이 메인 키워드 '{kw}'로 시작하지 않음")
    need(bool(m["kw_in_first5"]), 6, "첫 5줄에 메인 키워드 없음")
    need(1000 <= m["chars_no_space"] <= 2600, 10, f"본문 {m['chars_no_space']}자 (권장 1,000~2,600)")
    need(m["avg_para_len"] <= 60, 6, f"문단 평균 {m['avg_para_len']}자 (권장 60자 이하)")
    need(2 <= m["images"] <= 5, 6, f"이미지 {m['images']}장 (권장 2~5장 — 카드 4장 고정 틀 금지)")
    need(m["quotes"] <= 2, 3, f"인용구 {m['quotes']}개 (2개 이하)")
    need(2 <= m["heads"] <= 6, 6, f"소제목 {m['heads']}개 (권장 2~6)")
    need(m["bold"] >= 4, 3, f"굵게 {m['bold']}곳 (권장 4곳 이상)")
    need(m["highlight"] <= 2, 4, f"형광펜 {m['highlight']}곳 (글 전체 2곳 이하 — 덕지덕지 금지)")
    keys = re.findall(r'font-size:\s*24px[^>]*>\s*<u>(.*?)</u>', raw, re.S)
    need(len(keys) <= 3, 4, f"중요 문구(밑줄+24px) {len(keys)}곳 (3곳 이하)")
    long_keys = [k for k in keys if len(re.sub(r"<[^>]+>", "", k)) > 22]
    need(not long_keys, 4, f"중요 문구가 너무 김 {len(long_keys)}곳 (20자 안팎 짧은 구절만)")
    need("font-size:17px" not in raw, 4, "17px 사용 (네이버에서 16으로 바뀌어 본문 19보다 작아짐 → 24px)")
    need(m["bold"] <= 30, 3, f"굵게 {m['bold']}곳 (30곳 이하 — 강조 과다)")
    need(m["stickers"] <= 2, 4, f"스티커 {m['stickers']}개 (최대 2)")
    need(m["links"] >= 1, 4, "함께 보면 좋은 글 링크 없음")
    need("<!--CTA: neighbor-->" in raw or "이웃 추가" in plain, 6, "이웃 추가 유도 없음")
    # 양산형 틀 반복 감점 (2026-12-11: 12/7 이후 글 전부 검색 미노출)
    fmt = meta("FORMAT")
    need(bool(fmt), 6, "<!--FORMAT: QA|CHECK|VS|CASE|NEWS--> 없음 (daily_prompt 3-0절)")
    prev = sorted(q for q in (ROOT / "posts").glob("2026*.html") if q.resolve() != Path(path).resolve())[-3:]
    prev_raw = [q.read_text(encoding="utf-8") for q in prev]
    if fmt:
        need(all(f"<!--FORMAT: {fmt}-->" not in r for r in prev_raw[-2:]), 6, f"형식 {fmt}가 직전 2개 글과 같음 — 다른 형식으로")
    first = re.sub(r"<[^>]+>", "", next((l for l in body.splitlines() if l.strip().startswith("<p>")), "")).strip()[:15]
    same_open = sum(bool(first) and first in re.sub(r"<[^>]+>", "", r) for r in prev_raw)
    need(same_open == 0, 5, f"첫 문장 '{first}'이 최근 글과 같음 — 도입을 다르게")
    need("결론부터 말씀드리면" not in plain or not any("결론부터 말씀드리면" in r for r in prev_raw[-2:]), 4, "'결론부터 말씀드리면' 연속 사용")
    # 제목 패턴 반복(유사문서 판정 위험): 최근 5개 발행 글에 '총정리/한눈에 정리'가 2번 이상이면 감점
    try:
        import csv as _csv
        recent = [r["title"] for r in _csv.DictReader((ROOT / "posts" / "log.csv").open(encoding="utf-8-sig")) if r["status"] == "PUBLISHED"][-5:]
        pat = re.compile(r"총정리|한눈에 정리")
        need(not (pat.search(title) and sum(bool(pat.search(t)) for t in recent) >= 2), 8,
             "제목 '총정리/한눈에 정리' 반복 (최근 5개 중 2개 이상) — 질문형·숫자형·비교형으로 바꾸기")
        # 중복 주제 차단(publish-gate): 이미 발행·예약한 제목과 60% 이상 비슷하면 큰 감점
        import difflib as _dl
        allt = [r["title"] for r in _csv.DictReader((ROOT / "posts" / "log.csv").open(encoding="utf-8-sig"))
                if r["status"] in ("PUBLISHED", "SCHEDULED") and r["title"] != title]
        sim = max(((_dl.SequenceMatcher(None, title, t).ratio(), t) for t in allt), default=(0, ""))
        need(sim[0] < 0.6, 30, f"기존 글과 제목 {sim[0]:.0%} 유사 — 중복 주제: {sim[1][:30]}")
    except FileNotFoundError:
        pass
    # 보이지 않는 문자(제로폭·워터마크) — 복붙·AI 출력 흔적
    need(not re.search("[\u200b-\u200f\u2060-\u2064\ufeff\u00ad]", raw), 10, "보이지 않는 유니코드 문자(제로폭 등) 포함 — 지울 것")
    # 네이버 검색: 키워드 과다 반복(어뷰징 판정)·부족 모두 감점. 최근 글 0~9회 분포 기준
    if kw:
        kc = re.sub(r"\s", "", plain).count(kw.replace(" ", ""))
        need(kc <= 12, 6, f"메인 키워드 본문 {kc}회 반복 (12회 이하 권장 — 네이버 어뷰징 판정 위험)")
        need(kc >= 2, 4, f"메인 키워드 본문 {kc}회 (2회 이상 권장)")
    # 사진(stock_photo.py, CC0만): 1장 이상 권장
    photos = re.findall(r"<!--IMG:[^>]*(?:photo|row)_\d+\.jpg\s*-->", raw)
    need(len(photos) >= 1 or "notes/" in raw, 4, f"내용 맞춤 사진 {len(photos)}장 (stock_photo.py로 2장 권장)")
    if cat == "웨딩 준비":
        need("<!--CTA: twoofus-->" in raw, 6, "웨딩 준비 글에 투오브어스 CTA 슬롯 없음")
    score = max(0, score)
    return {"file": str(path), "title": title, "keyword": kw, "lint_score": score,
            "lint_pass": not E and score >= 80, "errors": E, "warnings": W, "metrics": m}


if __name__ == "__main__":
    args = sys.argv[1:]
    kw = args[args.index("--kw") + 1] if "--kw" in args else ""
    r = review(args[0], kw)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r["lint_pass"] else 1)
