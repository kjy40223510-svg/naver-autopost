# CHANGELOG — 두리살림 연구소 자동화

## 2026-12-07 — 품질 루프·수익화 슬롯 도입 (백업 태그: `backup-before-quality-loop`)

### 요약
상위 노출 글 40개를 구조 벤치마크해 작성 기준을 다시 잡고, 발행 전 **규칙 검사(lint) + 4축 심사(85점)** 를 강제하는 루프를 넣었다. 조용히 실패하던 회차는 이제 실패 메일이 간다.

### 추가
- `docs/AUDIT_WEDDING_BLOG.md`: 구성 요소 지도, 흐름, 발견 사항 A1~A5, 기준선 점수
- `scripts/analyze_blog_bench.py`: 네이버 상위 글 구조 지표 수집 (본문 저장 없음) → `benchmark/wedding_blog/data/`, `bench_summary.md`
- `benchmark/wedding_blog/playbook_nav_blog.md`: 제목·첫 화면·리듬·비교형 흐름·마무리·신뢰·4축 채점표
- `scripts/review_post.py`: 과장어·지어낸 경험·깨지는 이모지·금지 태그·기준일·운영자 표시·이미지 누락 검사 + 구조 점수
- `templates/cta_modules.json`: save / neighbor / twoofus(운영자 표시·UTM 자동) / affiliate·guidebook(비활성 슬롯)
- `posts/reviews/*.json`: 제목·도입 A/B/C 후보, 라운드별 4축 점수 기록

### 변경
- `daily_prompt.md`: 벤치마크 기반 양식 (제목 28~40자·검색어 시작, 본문 1,700~2,300자, 짧은 문단, 인용구 2~4, 이미지 4~5, 스티커 최대 3), 4축 심사 루프(최대 3회 재작성), CTA 마커
- `post.py`: `<!--CTA: name-->` 확장, CI 새 글 발행 시 **심사 게이트**(심사 기록 85점 + lint 통과 필수)
- `run_ci.py`: 스크립트 실행 규칙·허용 목록 수정(11시 회차 권한 거부 원인), 발행 모드에서 새 글이 없으면 exit 3 → 실패 메일, `--dry-run`(오프라인) 추가

### 변경 없음
`common.py`, `login.py`, GitHub Secrets, `.github/workflows/*.yml`, 발행 시각(08·11·14·17·20시)

### 검증
- 기준선 (12/7 발행 4편 lint): 70 / 58 / 76 / 70
- 오프라인 샘플 `posts/20261207_2150_newlywed_income.html`: 1라운드 80점 → 재작성 → **87점 통과**, lint 100, 제목 32자, 본문 1,710자, 이미지 4, log.csv 미변경
- 게이트 테스트: 심사 기록 없음 → 차단, 80점 → 차단

### 다음 개선 과제
1. 주간 리포트에 평균 심사 점수·재작성 횟수·실패율 추가
2. 회차당 실행 시간·NO_NEW_POST 빈도 1주 관찰 → 필요하면 분량 기준 조정
3. 벤치마크 월 1회 재측정 (`python scripts/analyze_blog_bench.py`)
4. 쿠팡 파트너스 가입 후 `affiliate` 슬롯 활성화 (공정위 표시 문구 필수)
5. 투오브어스 Firebase/GA 연결 → UTM 유입 측정
6. 조회수 상위 글 패턴을 플레이북에 역반영 (stats 누적 후)

## 2026-12-07 (밤)
- 22:00 KST 보충 회차 추가 (`post.yml`): 앞 회차가 실패해 하루 5편이 안 됐을 때만 발행, 다 채웠으면 DAILY_LIMIT로 skip
- 첫 실전(23:32): 혼인 증여재산공제 글, 4축 86점·lint 100, 게이트 통과·발행 성공

## 2026-12-07 (밤 2)
- 네이버 검색 대응: lint에 메인 키워드 반복 검사 추가(12회 초과 -6, 2회 미만 -4), daily_prompt에 본문 3~8회 지침
- 투오브어스 사이트: 푸터 BLOG 링크, robots.txt·sitemap.xml·canonical·OG, 개인 청첩장 noindex (사이트 CHANGELOG.md 참고)

## 2026-12-08 — 인스타그램 연동
- `ig_post.py`: 블로그 새 글 → @duri_salim_lab 카드 캐러셀 (공식 API, 하루 2개·3시간 간격, 최근 2일 글만). 캡션은 글 제목·요약 인용구·기준일·태그로만 구성. 이미지는 posts/ig/<글>/N.jpg로 커밋 후 raw 주소 사용. 권한·토큰 오류 시 posts/IG_PAUSED.txt로 정지
- post.yml에 Instagram 단계 추가 (실패해도 블로그 발행 영향 없음). 시크릿 IG_ACCESS_TOKEN·IG_USER_ID 필요

## 2026-12-08 — 블로그 디자인
- PC 타이틀 배너를 사용자 제공 이미지(손글씨 로고+커플 거실)로 교체 (assets/title_966x300.png, 이전 것은 title_966x300_backup_20261208.png)
- 레이아웃을 1단(상단 카테고리 줄)→ 2단(글 영역 + 오른쪽 사이드바: 프로필·카테고리·최근댓글…)으로 변경 — 배너 밑 빈 공간 제거
- 배너 v4(사용자 제공 2차 이미지), 프로필 사진 라인아트 집+하트, 모바일 커버(배너 상단+흐린 배경), 소개글 사람 말투로 교체

## 2026-12-09 — 조회수 0 대응
- 진단: 12/7 이후 발행 16편 중 14편이 제목 그대로 검색해도 네이버 블로그 검색에 안 잡힘(검색 누락). 하루 방문 0~9, 글별 조회수 최대 3. 실제 유입 검색어: 신혼부부 대출 종류, 2027 혼인신고 지원금, 청첩장 뿌리는 시기
- 발행 5편→3편/일 (08·13·20시 + 22시 보충), run_ci limit 3
- stats.py: 글별 조회수(stats/post_views.csv)·유입 검색어(stats/search_keywords.csv) 매일 수집 (admin stat/today)
- daily_prompt 0-1 성과 피드백(조회수 난 주제의 후속 글 우선, 유입 검색어 그대로 사용), 0-2 롱테일 검색어·제목 패턴 다양화
- lint: 최근 5개 중 총정리/한눈에 정리 2회 이상이면 -8
- keyword_score.py: 검색광고 API 월 검색수 ÷ 검색 API 블로그 문서 수로 황금 키워드 선별 + 연관 키워드 상위 (참고: 사용자가 준 노션 가이드의 키워드 선정 방식). 시크릿 5개 필요, 없으면 자동완성만
