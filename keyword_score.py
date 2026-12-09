"""키워드 점수: 네이버 월 검색수(검색광고 API) ÷ 블로그 문서 수(검색 API) → 경쟁이 덜한 '황금 키워드' 찾기.
사용: python keyword_score.py "신혼부부 전세대출" "청첩장 시기" [--related 15]
  - 입력 키워드마다: 월 검색수(PC+모바일), 블로그 문서 수, 점수
  - --related N: 검색광고 API가 주는 연관 키워드 중 점수 상위 N개도 출력 (기본 10)
필요한 환경변수 (없으면 'KEYWORD_API_MISSING' 출력 후 종료 → keywords.py 자동완성만 사용):
  NAVER_AD_CUSTOMER_ID, NAVER_AD_ACCESS_LICENSE, NAVER_AD_SECRET   (searchad.naver.com → 도구 → API 사용 관리)
  NAVER_CLIENT_ID, NAVER_CLIENT_SECRET                              (developers.naver.com → 애플리케이션 → 검색 API)
점수 = 월 검색수 / (블로그 문서 수 + 1) × 1000. 월 검색수 100 미만은 찾는 사람이 너무 적어 '낮음' 표시."""
import base64, hashlib, hmac, json, os, sys, time, urllib.parse, urllib.request

E = os.environ.get
NEED = ["NAVER_AD_CUSTOMER_ID", "NAVER_AD_ACCESS_LICENSE", "NAVER_AD_SECRET", "NAVER_CLIENT_ID", "NAVER_CLIENT_SECRET"]


def get(url, headers):
    req = urllib.request.Request(url, headers=headers)
    return json.loads(urllib.request.urlopen(req, timeout=20).read())


def volumes(hints):
    """검색광고 키워드도구: 힌트(공백 제거, 최대 5개) → {키워드: 월검색수}"""
    ts = str(int(time.time() * 1000))
    sig = base64.b64encode(hmac.new(E("NAVER_AD_SECRET").encode(), f"{ts}.GET./keywordstool".encode(), hashlib.sha256).digest()).decode()
    q = urllib.parse.urlencode({"hintKeywords": ",".join(h.replace(" ", "") for h in hints[:5]), "showDetail": "1"})
    js = get(f"https://api.searchad.naver.com/keywordstool?{q}", {
        "X-Timestamp": ts, "X-API-KEY": E("NAVER_AD_ACCESS_LICENSE"), "X-Customer": E("NAVER_AD_CUSTOMER_ID"), "X-Signature": sig})
    n = lambda v: 5 if isinstance(v, str) else int(v)   # "< 10" → 5
    return {k["relKeyword"]: n(k["monthlyPcQcCnt"]) + n(k["monthlyMobileQcCnt"]) for k in js.get("keywordList", [])}


def docs(q):
    js = get("https://openapi.naver.com/v1/search/blog.json?display=1&query=" + urllib.parse.quote(q),
             {"X-Naver-Client-Id": E("NAVER_CLIENT_ID"), "X-Naver-Client-Secret": E("NAVER_CLIENT_SECRET")})
    return int(js.get("total", 0))


def row(k, vol):
    d = docs(k); time.sleep(0.15)
    score = round(vol / (d + 1) * 1000, 1)
    tag = "낮음(검색 적음)" if vol < 100 else ("황금" if score >= 50 else ("양호" if score >= 10 else "경쟁 심함"))
    return {"keyword": k, "monthly": vol, "blog_docs": d, "score": score, "grade": tag}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    n_rel = int(sys.argv[sys.argv.index("--related") + 1]) if "--related" in sys.argv else 10
    if "--related" in sys.argv:
        args = [a for a in args if a != str(n_rel)]
    if not args:
        raise SystemExit(__doc__)
    if not all(E(k) for k in NEED):
        print("KEYWORD_API_MISSING: 키워드 API 키가 없어 점수를 낼 수 없습니다. keywords.py 자동완성 결과만 사용하세요."); return
    vol = {}
    for i in range(0, len(args), 5):
        vol.update(volumes(args[i:i + 5]))
    norm = {k.replace(" ", ""): v for k, v in vol.items()}
    out = [row(a, norm.get(a.replace(" ", ""), 0)) for a in args]
    rel = sorted(((k, v) for k, v in vol.items() if k not in {a.replace(" ", "") for a in args} and v >= 100),
                 key=lambda kv: -kv[1])[:40]
    rel_rows = sorted((row(k, v) for k, v in rel), key=lambda r: -r["score"])[:n_rel]
    print(json.dumps({"input": out, "related_top": rel_rows}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
