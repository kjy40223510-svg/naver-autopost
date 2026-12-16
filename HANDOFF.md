# HANDOFF — 네이버 블로그 "두리살림 연구소" (blog.naver.com/two-of-us-wedding)

## 지금 상태 (2026-12-15 23:15 KST)
- 문제: 12/7 이후 글 대부분이 네이버 **검색 누락**(본문 문장 검색 등록 3/23). 원인 추정 = 12/7 전후 하루 5편+재발행+삭제 시도 → 양산 판정. 회복 대기 중.
- 발행: **PC에서만** 네이버 로그인. PC가 `run_ci.py --ahead 6`로 7일 치를 네이버 **예약 발행(매일 19:00)** → PC 꺼져도 발행됨. 12/19까지 예약(12/19 작성 중).
- 서버(GitHub Actions, 로그인 없음) 매일 23:50: resolve_scheduled(RSS로 SCHEDULED→PUBLISHED) → index_check(검색 노출·등록) → insights.md → 인스타 카드(ig_post.py, 12/15 정상 게시 확인).
- 월요일: 서버 Claude가 weekly_review.md → stats/strategy.md (실험 1~2개/주, 실험표 누적).
- 대체 실행: run_ci.py의 agent() — Claude 실패/한도 소진 시 Codex(ChatGPT 로그인, `codex exec` workspace-write+network)로 1회 대체. Codex로 네이버 에디터 열기까지 검증(12/15). Gemini CLI는 설정이 API키 방식이라 미사용.
- 스킬(12/16): 전역 claude-seo·marketingskills 설치. 블로그엔 humanizer 한국어 규칙(daily_prompt 4-2), 중복 주제(제목 60%↑ 유사 -30)·제로폭 문자 검사(review_post) 반영. 피드백 루프=insights.py+weekly_review(별도 스킬 불필요).
- 조회수 비교(12/7~14): 많이 읽힌 글은 전세대출(32)·증여공제(17), 안 읽힌 글은 검색등록 0%·'총정리' 제목 36%.
- 마지막 커밋: 이 파일 커밋 (git log -1).

## 다음 할 일
0. 사용자는 매일 `stats/engage_list.md`(이웃 소통 10명, 서버 23:50 생성)를 보고 직접 댓글·서로이웃. 자동 댓글/신청 금지.
1. 매일: `git pull` 후 `stats/insights.md` 확인 — 검색 등록률(index_body)이 3/23에서 오르는지가 핵심 지표.
2. 12/20~21: 등록률 변화 판단. 그대로면 사용자에게 '고객센터 검색 누락 문의' 재권유 + 글쓰기 방식 추가 변경 제안.
3. 예약 버퍼 확인: `grep SCHEDULED posts/log.csv` — 3일 미만이면 PC에서 `powershell -File run_daily.ps1`.
4. PC 통계 로그 `logs/*_stats.txt`에 NEED_LOGIN이면 사용자에게 `.\relogin.ps1`(PC, '로그인 상태 유지' 체크) 요청.
5. 인스타 실패 시 `posts/IG_PAUSED.txt` 생기는지 확인.

## 절대 깨면 안 되는 것
- **네이버 쿠키를 서버로 보내지 말 것** (12/13: 서버에서 쓰자 PC 세션까지 끊김). maintenance.yml의 로그인 단계는 `if: false`.
- auth_state.json·profile/ 커밋 금지(저장소 공개). 비밀번호 입력·캡차 풀기 금지. 글 삭제 자동화 금지(보안 로그아웃 유발).
- 발행 후 글 수정·재발행 금지(검색 누락 회복 중). 하루 1편. 서로이웃 자동화 금지.
- 지어낸 경험·출처 없는 수치 금지(1인칭은 notes/inbox 운영자 메모 사실만). Two of Us 운영자 고지 유지.
- 사진은 CC0/퍼블릭도메인만(stock_photo.py). 사용자가 오라클/클라우드 VM은 거절함 — 다시 권하지 말 것.

## 참고
- 예약 1편: `python post.py posts/X.html --publish --schedule "YYYY-MM-DD 19:00"` (주제 자동 육아·결혼)
- 글쓰기 지침 daily_prompt.md (4-2 AI티 제거 = docs/humanize_ko.md, 2절 agent-reach youtube 검색)
- 수동 점검: `python index_check.py`, `python insights.py`, `python stats.py`(PC, 7일 조회수 백필)
- PC 예약 작업: NaverBlogAutoPost_1900(19:00+로그온), _1300(21:30), NaverBlogStats_2320
- 변경 기록: CHANGELOG_WEDDING_BLOG.md
