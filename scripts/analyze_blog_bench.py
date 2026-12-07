"""네이버 블로그 상위 노출 글 '구조' 벤치마크.
키워드별 네이버 블로그 검색 상위 N개 글을 가져와 구조 지표만 추출한다 (본문 텍스트는 저장하지 않음 — 저작권).
사용:
  python scripts/analyze_blog_bench.py                      # 기본 키워드 세트, 키워드당 5개
  python scripts/analyze_blog_bench.py -k "청첩장 문구" -n 3
  python scripts/analyze_blog_bench.py --html posts/X.html  # 내 원고(html) 구조를 같은 지표로 측정
결과: benchmark/wedding_blog/data/bench_YYYYMMDD.json, benchmark/wedding_blog/bench_summary.md"""
import argparse, html as H, json, re, statistics, sys, time, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "benchmark" / "wedding_blog"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
      "Accept-Language": "ko-KR"}
DEFAULT_KW = ["신혼부부 전세대출 조건", "결혼 준비 순서", "청첩장 문구", "혼인신고 서류",
              "신혼부부 특별공급", "혼수 가전 비교", "부모급여 신청", "결혼 예산"]
CTA_RE = re.compile(r"이웃\s*추가|서이추|서로이웃|공감|댓글|구독|저장해")
HOOK_RE = re.compile(r"결론|요약|정리|핵심|한눈에|👇|체크")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15).read().decode("utf-8", "ignore")


def search(q, n):
    h = get("https://search.naver.com/search.naver?ssc=tab.blog.all&sm=tab_jum&query=" + urllib.parse.quote(q))
    return list(dict.fromkeys(re.findall(r"https://blog\.naver\.com/([A-Za-z0-9_-]+)/(\d{9,})", h)))[:n]


def txt(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def metrics_from_se(page, kw=""):
    """SmartEditor ONE 발행 페이지(모바일 PostView) HTML → 지표"""
    title = txt((re.search(r'<meta property="og:title" content="([^"]*)"', page) or [None, ""])[1])
    body = page[page.find("se-main-container"):] if "se-main-container" in page else page
    paras = [txt(p) for p in re.findall(r'<p class="se-text-paragraph[^"]*"[^>]*>(.*?)</p>', body, re.S)]
    paras = [p for p in paras if p and p != "\u200b"]
    heads = re.findall(r'se-fs-fs(1[9]|2[0-9]|3[0-9])', body)
    return build(title, paras, kw, images=body.count('class="se-component se-image') + body.count('se-imageStrip'),
                 stickers=body.count("se-component se-sticker"), quotes=body.count("se-component se-quotation"),
                 tables=body.count("se-component se-table"), hrs=body.count("se-component se-horizontalLine"),
                 links=body.count("se-component se-oglink") + len(re.findall(r'<a [^>]*href="http', body)),
                 bold=len(re.findall(r"<b>|se-bold|font-weight:\s*bold", body)),
                 highlight=len(re.findall(r"background-color", body)), underline=len(re.findall(r"<u>|se-underline", body)),
                 heads=len(heads))


def metrics_from_draft(path, kw=""):
    """내 원고 html(<!--TITLE--> 형식) → 같은 지표"""
    raw = Path(path).read_text(encoding="utf-8")
    title = (re.search(r"<!--TITLE:\s*(.*?)-->", raw) or [None, ""])[1].strip()
    body = re.sub(r"<!--(TITLE|TAGS|CATEGORY|NOTICE):.*?-->", "", raw)
    paras = [txt(x) for x in re.split(r"</p>|<br>", body) if txt(x)]
    paras = [p for p in paras if not p.startswith("<!--")]
    return build(title, paras, kw, images=raw.count("<!--IMG"), stickers=raw.count("<!--STICKER"),
                 quotes=raw.count("<blockquote"), tables=raw.count("<table"), hrs=raw.count("<hr"),
                 links=raw.count("<a href"), bold=raw.count("<b>"), highlight=raw.count("background-color"),
                 underline=raw.count("<u>"), heads=raw.count("font-size:19px"))


def build(title, paras, kw, **c):
    alltxt = " ".join(paras)
    first5 = " ".join(paras[:5]); last8 = " ".join(paras[-8:])
    toks = [t for t in kw.split() if t]
    ns = lambda x: re.sub(r"\s", "", x)
    tn, kn, fn = ns(title), ns(kw), ns(first5)
    kw_in_title = (kn in tn or all(t in title for t in toks)) if toks else None
    pos = tn.find(kn) if kn and kn in tn else (tn.find(ns(toks[0])) if toks and ns(toks[0]) in tn else -1)
    kw_in_first5 = (kn in fn or all(t in first5 for t in toks)) if toks else None
    lists = sum(1 for p in paras if re.match(r"^(-|•|✔|✅|☑|\d+[.)])\s*", p))
    return dict(title=title, title_len=len(title), kw_in_title=kw_in_title,
                kw_pos=pos, chars_no_space=len(re.sub(r"\s", "", alltxt)), paragraphs=len(paras),
                avg_para_len=round(len(alltxt) / max(1, len(paras)), 1), list_lines=lists,
                hook_in_first5=bool(HOOK_RE.search(first5)), kw_in_first5=kw_in_first5,
                cta_in_end=bool(CTA_RE.search(last8)), **c)


def summarize(rows):
    num = [k for k, v in rows[0].items() if isinstance(v, (int, float)) and not isinstance(v, bool)]
    boo = [k for k, v in rows[0].items() if isinstance(v, bool)]
    med = {k: statistics.median([r[k] for r in rows]) for k in num}
    rate = {k: round(100 * sum(1 for r in rows if r[k]) / len(rows)) for k in boo}
    return med, rate


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", "--keyword", action="append"); ap.add_argument("-n", type=int, default=5)
    ap.add_argument("--html"); a = ap.parse_args()
    if a.html:
        print(json.dumps(metrics_from_draft(a.html, (a.keyword or [""])[0]), ensure_ascii=False, indent=1)); sys.exit()
    rows = []
    for kw in a.keyword or DEFAULT_KW:
        try:
            hits = search(kw, a.n)
        except Exception as e:
            print("SEARCH_FAIL", kw, str(e)[:60]); continue
        for rank, (b, n) in enumerate(hits, 1):
            time.sleep(1.5)
            try:
                m = metrics_from_se(get(f"https://m.blog.naver.com/PostView.naver?blogId={b}&logNo={n}"), kw)
            except Exception as e:
                print("FETCH_FAIL", b, n, str(e)[:60]); continue
            rows.append(dict(keyword=kw, rank=rank, url=f"https://blog.naver.com/{b}/{n}", **m))
            print(f"[{kw}] #{rank} chars={m['chars_no_space']} img={m['images']} head={m['heads']} quote={m['quotes']} table={m['tables']} cta={m['cta_in_end']}", flush=True)
        time.sleep(2)
    if not rows:
        sys.exit("NO_DATA")
    stamp = datetime.now().strftime("%Y%m%d")
    (OUT / "data").mkdir(parents=True, exist_ok=True)
    (OUT / "data" / f"bench_{stamp}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    med, rate = summarize([{k: v for k, v in r.items() if k not in ("keyword", "rank", "url", "title")} for r in rows])
    md = [f"# 벤치마크 요약 ({stamp}, 글 {len(rows)}개, 키워드 {len(set(r['keyword'] for r in rows))}개)", "",
          "구조 지표만 수집 (본문 미저장). 중앙값 / 비율.", "", "| 지표 | 상위글 중앙값 |", "|---|---|"]
    md += [f"| {k} | {v} |" for k, v in med.items()]
    md += ["", "| 여부 지표 | 해당 비율(%) |", "|---|---|"] + [f"| {k} | {v} |" for k, v in rate.items()]
    (OUT / "bench_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
