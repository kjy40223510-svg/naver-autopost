"""예약 발행(SCHEDULED) 글이 실제로 발행됐는지 블로그 RSS로 확인 → log.csv를 PUBLISHED + URL로 바꾼다.
로그인 불필요 (서버에서 매일 밤 실행). 사용: python resolve_scheduled.py"""
import re, html, urllib.request
from datetime import datetime
from pathlib import Path
BASE = Path(__file__).parent; LOG = BASE / "posts/log.csv"
rss = urllib.request.urlopen(urllib.request.Request("https://rss.blog.naver.com/two-of-us-wedding.xml",
      headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read().decode("utf-8", "ignore")
items = {html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", t)).strip(): re.search(r"/(\d{9,})", l).group(1)
         for t, l in re.findall(r"<item>.*?<title>(.*?)</title>.*?<link>(.*?)</link>", rss, re.S) if re.search(r"/(\d{9,})", l)}
b = LOG.read_bytes(); nl = b"\r\n" if b"\r\n" in b else b"\n"; lines = b.split(nl); now = datetime.now(); n = 0
for i, l in enumerate(lines):
    s = l.decode("utf-8-sig" if i == 0 else "utf-8")
    m = re.match(r'^(\d{4}-\d\d-\d\d),(\d\d:\d\d),([^,]*),"(.*?)",,SCHEDULED,', s)
    if not m or datetime.strptime(f"{m[1]} {m[2]}", "%Y-%m-%d %H:%M") > now: continue
    no = items.get(m[4].strip())
    if no:
        s = s.replace(f'"{m[4]}",,SCHEDULED,', f'"{m[4]}",https://blog.naver.com/two-of-us-wedding/{no},PUBLISHED,', 1)
        lines[i] = s.encode("utf-8"); n += 1; print("RESOLVED", m[1], no, m[4][:40])
    else:
        print("NOT_YET", m[1], m[4][:40])
if n: LOG.write_bytes(nl.join(lines))
print("resolved", n)
