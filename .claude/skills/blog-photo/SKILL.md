---
name: blog-photo
description: 두리살림 연구소 네이버 블로그 글(posts/*.html)에 저작권 걱정 없는 무료 사진(CC0)을 찾아 2장 넣는다. "사진 넣어줘", "그림 추가", "이미지 찾아서 넣어", "글이 밋밋해" 같은 요청이나 새 원고를 쓸 때 사용.
---

# 블로그 분위기 사진 넣기

도구: `stock_photo.py` (Openverse → StockSnap·rawpixel, **CC0만** = 상업적 이용 가능, 출처 표기 의무 없음)

## 절차
1. 글 주제에 맞는 **영어** 검색어 2개를 정한다.
   - 대출·청약 → "apartment", "calculator" / 웨딩 → "wedding couple", "wedding rings"
   - 육아·출산 → "newborn baby", "mother baby" / 여행 → "travel suitcase", "passport travel"
   - 가전 → "washing machine", "kitchen" / 상견례·가족 → "family dinner"
2. `python stock_photo.py <슬러그> "검색어"` → 후보 6장이 `posts/img_<슬러그>/cand/`에 저장된다.
3. 후보를 **반드시 눈으로 본다** (6장을 한 장짜리 모아보기 이미지로 만들어 Read하면 빠르다).
   - 고르는 기준: 주제와 바로 연결, 밝고 깨끗한 톤, 글자·로고 없음, 큰 얼굴 클로즈업 피하기(손·뒷모습·사물 위주), 흑백·옛날 사진 X
   - **연관성 최우선**: 글의 큰 주제(아기·결혼)가 아니라 **그 문단이 말하는 구체적인 물건·행동**을 찍은 사진을 고른다. 예: 첫만남이용권(바우처 카드) → 카드 결제하는 손 / 사용처 → 아기 옷·용품, 대출 → 계산기·서류·집, 청약 → 아파트, 신혼여행 준비물 → 캐리어·여권. 주제와 '분위기만' 비슷한 사진(아기 발, 풍경 등)은 고르지 않는다. 검색어도 그 물건·행동으로 정한다 ("baby"보다 "credit card payment", "baby clothes").
   - 맞는 게 없으면 다른 검색어로 다시.
4. `python stock_photo.py <슬러그> --pick N` → `photo_1.jpg`, 두 번째는 `photo_2.jpg`.
5. 본문 배치: photo_1은 도입 요약 `<blockquote>` 바로 아래, photo_2는 중반 소제목 바로 아래.
6. `python stock_photo.py <슬러그> --credit` 출력 줄을 기준일 줄(`#888888`) 바로 위에 `<p><span style="color:#999999">…</span></p>`로 넣는다.
7. `python scripts/review_post.py <파일>`로 lint 통과 확인.
8. 이미 발행된 글이면 `python post.py <파일> --update <글번호> --publish`로 교체.

## 금지
- 사진을 내 경험처럼 쓰기 ("저희 신혼여행 사진" 등)
- CC0가 아닌 이미지, 검색해서 아무 사이트 이미지 가져오기
- 네이버 글 삭제 자동화 (보안 로그아웃 유발 — 사용자에게 직접 요청)
