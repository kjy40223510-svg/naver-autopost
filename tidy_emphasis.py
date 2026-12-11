"""강조 서식 정리 (사용자 피드백 2026-12-11: 형광펜 덕지덕지 금지, 중요 문구는 밑줄+2pt 크게).
- 형광펜: '정리하면' 결론 문장 1곳만 남김 (없으면 첫 형광펜 1곳)
- 나머지 형광펜: 소제목 구간마다 최대 1곳, 글 전체 최대 3곳까지 '중요 문구'(밑줄+굵게+24px)로 바꾸고, 그 외는 굵게만
  (블로그 본문 기본 글씨가 19라서 네이버 크기 단계상 한 단계 위인 24를 쓴다. 22자 넘는 구절은 크기 없이 밑줄+굵게만)
- 예전 규칙의 17px 중요 문구(네이버에서 16으로 바뀌어 본문보다 작아짐)도 같은 기준으로 고친다
- 기존 <u> 밑줄은 그대로 둠
사용: python tidy_emphasis.py posts/파일.html [--dry]"""
import re, sys
from pathlib import Path

HL = re.compile(r'<span style="background-color:#[0-9a-fA-F]{6}">(.*?)</span>', re.S)
KEY = '<span style="font-size:24px"><u>{}</u></span>'
MAXLEN = 22
OLD_KEY = re.compile(r'<span style="font-size:17px"><u>(.*?)</u></span>', re.S)
plain = lambda h: re.sub(r"<[^>]+>", "", h)
SUB = 'font-size:19px'


def tidy(html):
    html = OLD_KEY.sub(lambda m: KEY.format(m.group(1)) if len(plain(m.group(1))) <= MAXLEN else f"<u>{m.group(1)}</u>", html)
    lines = html.split("\n")
    hits = [(i, m) for i, l in enumerate(lines) for m in HL.finditer(l)]
    if not hits:
        return html, 0, html.count("font-size:24px")
    keep = next(((i, m) for i, m in hits if "정리하면" in lines[i]), hits[0])
    section = lambda i: sum(SUB in l for l in lines[:i + 1])
    used, n_key = set(), 0
    plan = {}
    for i, m in hits:
        if (i, m.start()) == (keep[0], keep[1].start()):
            plan[(i, m.start())] = m.group(0)
        elif n_key < 3 and section(i) not in used and len(plain(m.group(1))) <= MAXLEN:
            used.add(section(i)); n_key += 1
            plan[(i, m.start())] = KEY.format(m.group(1))
        else:
            plan[(i, m.start())] = m.group(1)
    for i in sorted({i for i, _ in hits}):
        l = lines[i]; out, pos = [], 0
        for m in HL.finditer(l):
            out.append(l[pos:m.start()]); out.append(plan[(i, m.start())]); pos = m.end()
        out.append(l[pos:]); lines[i] = "".join(out)
    out = "\n".join(lines)
    return out, 1, out.count("font-size:24px")


if __name__ == "__main__":
    p = Path(sys.argv[1]); raw = p.read_text(encoding="utf-8")
    new, hl, key = tidy(raw)
    print(f"{p.name}: 형광펜 {len(HL.findall(raw))}→{hl}, 중요 문구 {key}곳")
    if "--dry" not in sys.argv and new != raw:
        p.write_text(new, encoding="utf-8")
