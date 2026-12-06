"""모음글(전체 글 목차) 생성: posts/log.csv의 PUBLISHED 글을 카테고리별로 묶어 posts/_hub.html 작성.
python make_hub.py"""
import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent
rows = [r for r in csv.DictReader((BASE / "posts" / "log.csv").open(encoding="utf-8-sig"))
        if r["status"] == "PUBLISHED" and r["url"]]
seen, uniq = set(), []
for r in reversed(rows):  # 최신순, 같은 글(재발행) 중복 제거
    if r["url"] not in seen:
        seen.add(r["url"]); uniq.append(r)
CATS = [("지원금 정책", "💰 지원금·세금 혜택", "#7FA28B"), ("신혼집 청약", "🏠 신혼집·청약", "#2E3A59"),
        ("혼수 가전 비교", "🧺 혼수 가전 고르는 법", "#E8A0A8"), ("맞벌이 시간 절약", "⏰ 맞벌이 꿀팁", "#E3B04B"),
        ("출산·육아 지원금", "👶 출산·육아 지원금", "#6FA8C7"), ("신혼부부 대출", "🏦 신혼부부 대출", "#8E7CB8"),
        ("웨딩 준비", "💍 웨딩 준비", "#E8A0A8")]
by = defaultdict(list)
for r in uniq:
    by[r["category"]].append(r)
now = datetime.now()
L = ["<!--TITLE: 신혼부부 돈 정보 총정리 (지원금·청약·혼수·맞벌이 모음)-->",
     "<!--TAGS: 신혼부부지원금,신혼부부혜택,신혼부부청약,혼수가전,신혼부부정보-->",
     "<!--CATEGORY: 웨딩 준비-->", "<!--NOTICE: 1-->",
     "<!--IMG: assets/hub_banner.png-->",
     "<p>안녕하세요~ <b>웨딩마스타</b>입니다 😊</p>",
     "<!--STICKER: cafe_004-1-->",
     "<p>결혼 준비하면서 <b>\"이거 신청해야 하나? 언제까지지?\"</b> 하고 찾아다니느라 지치셨죠?</p>",
     "<p>그래서 <span style=\"background-color:#fff59d\"><b>지금까지 정리한 신혼부부 정보를 한곳에 모아</b></span> 뒀어요. 새 글이 올라오면 이 목록도 계속 업데이트돼요 👇</p>",
     "<blockquote><p>📌 이 글을 <b>즐겨찾기</b> 해 두시면 필요할 때 바로 찾아보실 수 있어요!</p></blockquote>"]
for cat, label, color in CATS:
    items = by.get(cat, [])
    if not items:
        continue
    L.append("<hr>")
    L.append(f'<p><span style="font-size:19px"><b><span style="color:{color}">{label}</span></b></span></p>')
    L.append("<p>" + "<br>".join(f'✔ <a href="{r["url"]}">{r["title"]}</a>' for r in items) + "</p>")
import json
T = json.loads((BASE / "twoofus.json").read_text(encoding="utf-8"))
L += ["<hr>",
      '<p><span style="font-size:19px"><b>💌 모바일 청첩장, 무료로 만들어 보세요</b></span></p>',
      f"<p>제가 <b>직접 만들어 운영하는</b> 무료 모바일 청첩장 <b>{T['name']}</b>예요.</p>",
      "<p>" + "<br>".join("✔ " + f for f in T["features"]) + "</p>",
      f'<p>👉 <a href="{T["url"]}?utm_source=naver_blog&utm_medium=hub&utm_campaign=hub">{T["name"]}에서 무료로 만들기</a></p>',
      f'<p><span style="color:#888888">{T["disclosure"]}</span></p>']
L += ["<hr>",
      "<!--STICKER: cafe_005-4-->",
      "<p>궁금한 주제가 있으면 <b>댓글로 남겨 주세요 💌</b> 다음 글로 정리해 드릴게요!</p>",
      "<p>이웃 추가해 두시면 새 정보 올라올 때 바로 받아보실 수 있어요 🙌</p>",
      f'<p><span style="color:#888888">※ {now.year}년 {now.month}월 {now.day}일 업데이트</span></p>']
(BASE / "posts" / "_hub.html").write_text("\n".join(L) + "\n", encoding="utf-8")
print("HUB", sum(len(v) for v in by.values()), "posts")
