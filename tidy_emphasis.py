"""강조 서식 정리 (사용자 피드백 2026-12-11: 형광펜 덕지덕지 금지, 중요 문구는 밑줄+2pt 크게).
- 형광펜: '정리하면' 결론 문장 1곳만 남김 (없으면 첫 형광펜 1곳)
- 나머지 형광펜: 소제목 구간마다 최대 1곳, 글 전체 최대 3곳까지 '중요 문구'(밑줄+굵게+17px)로 바꾸고, 그 외는 굵게만
- 기존 <u> 밑줄은 그대로 둠
사용: python tidy_emphasis.py posts/파일.html [--dry]"""
import re, sys
from pathlib import Path

HL = re.compile(r'<span style="background-color:#[0-9a-fA-F]{6}">(.*?)</span>', re.S)
KEY = '<span style="font-size:17px"><u>{}</u></span>'
SUB = 'font-size:19px'


def tidy(html):
    lines = html.split("\n")
    hits = [(i, m) for i, l in enumerate(lines) for m in HL.finditer(l)]
    if not hits:
        return html, 0, 0
    keep = next(((i, m) for i, m in hits if "정리하면" in lines[i]), hits[0])
    section = lambda i: sum(SUB in l for l in lines[:i + 1])
    used, n_key = set(), 0
    plan = {}
    for i, m in hits:
        if (i, m.start()) == (keep[0], keep[1].start()):
            plan[(i, m.start())] = m.group(0)
        elif n_key < 3 and section(i) not in used and len(re.sub(r"<[^>]+>", "", m.group(1))) <= 40:
            used.add(section(i)); n_key += 1
            plan[(i, m.start())] = KEY.format(m.group(1))
        else:
            plan[(i, m.start())] = m.group(1)
    for i in sorted({i for i, _ in hits}):
        l = lines[i]; out, pos = [], 0
        for m in HL.finditer(l):
            out.append(l[pos:m.start()]); out.append(plan[(i, m.start())]); pos = m.end()
        out.append(l[pos:]); lines[i] = "".join(out)
    return "\n".join(lines), 1, n_key


if __name__ == "__main__":
    p = Path(sys.argv[1]); raw = p.read_text(encoding="utf-8")
    new, hl, key = tidy(raw)
    print(f"{p.name}: 형광펜 {len(HL.findall(raw))}→{hl}, 중요 문구 {key}곳")
    if "--dry" not in sys.argv and new != raw:
        p.write_text(new, encoding="utf-8")
