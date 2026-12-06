"""네이버 자동완성 검색어 확인: python keywords.py "키워드1" "키워드2" ...
사람들이 실제로 검색하는 표현을 제목·소제목·태그에 쓰기 위한 도구."""
import json, sys, urllib.parse, urllib.request
for q in sys.argv[1:]:
    url = ("https://ac.search.naver.com/nx/ac?q=" + urllib.parse.quote(q) +
           "&con=1&frm=nv&ans=2&r_format=json&r_enc=UTF-8&r_unicode=0&t_koreng=1&run=2&rev=4&q_enc=UTF-8&st=100")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.naver.com/"})
        data = json.loads(urllib.request.urlopen(req, timeout=10).read().decode("utf-8"))
        items = [i[0] for grp in data.get("items", []) for i in grp][:10]
        print(f"[{q}]", " | ".join(items) if items else "(없음)")
    except Exception as e:
        print(f"[{q}] 확인 불가: {str(e)[:60]}")
