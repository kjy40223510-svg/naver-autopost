---
name: blog-photo
description: 두리살림 연구소 네이버 블로그 글(posts/*.html)에 내용과 딱 맞는 무료 사진(CC0)을 찾아 넣는다. 3개 항목 목록엔 1x3 배열. "사진 넣어줘", "그림 추가", "이미지 찾아서 넣어", "글이 밋밋해" 같은 요청이나 새 원고를 쓸 때 사용.
---

# 블로그 사진 넣기

도구: `stock_photo.py` (Openverse → StockSnap·rawpixel·Flickr·Wikimedia, **CC0·공개 도메인만** = 출처 표기 의무 없음 → 본문에 출처 줄 쓰지 않음)

## 원칙
- 사진은 **그 문단이 말하는 구체적인 물건·장소·행동**일 때만 넣는다. 분위기만 비슷한 사진(아기 글에 아기 발) X. 안 맞으면 뺀다.
- 사용자 피드백(2026-12-11): "연관 없어 보이는 사진 막 넣지 마라", "3개 항목이면 1x3으로 배열하는 센스", "무료 사이트 사진에 출처 줄 쓰지 마라".

## 절차
1. 글에서 **항목 3개짜리 목록**을 찾는다 (사용처, 준비물, 종류 등).
2. 항목마다 영어 검색어 1개 (물건 자체: "pills medicine", "shopping cart", "baby clothes", "passport", "suitcase").
3. `python stock_photo.py <슬러그> "검색어"` → `posts/img_<슬러그>/cand/sheet.jpg`를 Read로 보고 번호 확인 → `python stock_photo.py <슬러그> --pick N`.
   - 기준: 물건이 화면 중심에 크게, 밝고 자연스러운 톤, 글자·로고·스티커·일러스트·흑백·옛날 사진 X, 얼굴 클로즈업 X.
   - 맞는 게 없으면 검색어를 바꿔 다시 (예: "supermarket" → "shopping cart").
4. 3장 확정 → `python stock_photo.py <슬러그> --row 1 2 3 --labels "항목1|항목2|항목3"` → `row_K.jpg`를 그 목록 바로 아래에 `<!--IMG: …-->`로 넣는다. 2개면 `--row 1 2`.
5. 목록이 없으면 딱 맞는 사진 1장만, 없으면 사진 없이.
6. `python scripts/review_post.py <파일>`로 lint 확인.
7. 이미 발행된 글이면 `python post.py <파일> --update <글번호> --publish`로 교체.

## 금지
- 출처 표기가 필요한 사진(CC BY 등), 아무 사이트 이미지 가져오기
- 사진을 내 경험처럼 쓰기, 사진 설명 문구
- 네이버 글 삭제 자동화 (보안 로그아웃 유발 — 사용자에게 직접 요청)
