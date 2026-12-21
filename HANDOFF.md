# HANDOFF — 네이버 블로그 "두리살림 연구소" (blog.naver.com/two-of-us-wedding)

## ⛔ 운영 중단 (2026-12-21, 사용자 지시: "새블로그에 집중하고 옛블로그는 그냥 냅둬 올리지마 더")
- **이 블로그에 새 글을 쓰거나 예약하지 말 것.** run_daily.ps1·run_ci.py 실행 금지. 사용자가 다시 하자고 할 때만 재개.
- 끈 것: PC 작업 NaverBlogAutoPost_1900·_1300·NaverBlogStats_2320, GitHub blog-maintenance(통계·인스타 카드·주간 AI 점검). 재개는 Enable-ScheduledTask / `gh workflow enable blog-maintenance`.
- 예약돼 있던 3편(12/22·23·24 19:00)은 사용자 승인으로 12/21 취소함. 네이버 예약 0건 확인, 원고는 posts/에 있음.
- post.py·common.py·make_cards.py·stock_photo.py·daily_prompt.md는 새 블로그 ../money_blog가 계속 쓰므로 지우지 말 것.
- 아래 내용은 중단 전 기록.

## 지금 상태 (2026-12-15 23:15 KST)
- (2026-12-21 밤) 12/24 예약 재시도 2회 → 둘 다 브라우저 시작 단계에서 실패: "기존 브라우저 세션에서 여는 중" = `profile/`을 다른 크롬 창(아마 relogin 창)이 쓰고 있음. 원고는 lint 100 그대로. common.py/login.py에 계정 확인(WRONG_ACCOUNT) 추가됨(미커밋 상태로 발견).
- (2026-12-21 23:15) **계정 섞임의 원인**: 새 블로그(money_blog) 실행 때 common.ensure_login이 새 계정 쿠키를 auth_state.json에 덮어씀. 수정함: NAVER_PROFILE이 있으면 저장 안 함, 계정이 BLOG_ID와 다르면 WRONG_ACCOUNT로 중단, login.py는 틀린 계정이면 쿠키를 비우고 다시 로그인받음. 23:17 재로그인 완료('로그인 상태 유지' 확인, login.py가 미리 켜 줌), **12/24 19:00 예약 성공**. 12/25부터는 run_daily가 채움. 아래 12/18~12/21의 계정 불일치·12/24 실패 기록은 해결됨.
- (2026-12-21 fallback 실행) 요청된 12/24 19:00 예약은 수행하지 않음: 기존 예약 원고 `posts/20261224_1900_beotimmok_move_news.html` 재사용 확인, 1,027자, 리뷰 90/lint 100. `posts/log.csv`에 같은 날짜 FAILED가 이미 2건이며 HANDOFF의 계정 불일치 경고가 해소되지 않음. `keyword_score.py`는 API_MISSING, `keywords.py` 자동완성에서 “버팀목 전세대출 이사갈때” 확인.
- (2026-12-21 23시) 같은 12/24 원고로 예약 재시도 1회 → 똑같이 실패(post.py:218, #personalNoticeLayer). 아직 재로그인 안 된 상태로 판단하고 중단. **12/24 예약이 비어 있음. 재로그인 전에는 run_daily 예약도 모두 실패함.**
- (2026-12-20 세션2) **원인 확정: PC 브라우저 profile/이 다른 네이버 계정(블로그 `wedding_master93`, 별명 "돈꿀팁")으로 로그인돼 있음.** `?Redirect=Write`가 그 블로그 홈으로 떨어지고(블로그씨 공지 = #personalNoticeLayer), `PostWriteForm.naver?blogId=two-of-us-wedding`도 `blog.naver.com/wedding_master93`로 튕김. 잘못된 블로그 발행 위험 때문에 중단, post.py 임시 수정은 모두 되돌림. 12/24 줄은 여전히 FAILED.
- (2026-12-20) 12/24 예약용 새 원고 `posts/20261224_1900_beotimmok_move_news.html` 작성, 키워드 자동완성 확인, 공식 출처 2개, 심사 90/100·lint 100. 예약 명령 2회 모두 `#personalNoticeLayer`가 제목 입력을 가로막아 실패. 새 행은 `posts/log.csv`에 `FAILED`로 기록.
- (2026-12-18 13:31 KST) 12/24 원고 예약 재시도 2회 추가 실패. 모두 `LOGIN_OK` 뒤 `post.py:213`에서 `fr=None` (에디터 iframe 미로딩); `posts/log.csv`의 12/24 줄은 `FAILED`. 자동 심사 88/lint 100, 본문 1,160자. 키워드 API 키 없음, 자동완성 확인. agent-reach도 browser-lock 권한 오류.
- 문제: 12/7 이후 글 대부분이 네이버 **검색 누락**(본문 문장 검색 등록 3/23). 원인 추정 = 12/7 전후 하루 5편+재발행+삭제 시도 → 양산 판정. 회복 대기 중.
- 발행: **PC에서만** 네이버 로그인. PC가 `run_ci.py --ahead 6`로 7일 치를 네이버 **예약 발행(매일 19:00)** → PC 꺼져도 발행됨. 12/23까지 예약 완료(12/23 전세자금대출 연말정산 vs 월세 세액공제 VS·세금·연말정산, 12/17 PC 예약 · 심사 87/lint 96). 다음 예약은 12/24부터(우선 카테고리 신혼부부 대출·혼수 가전, 형식은 CHECK·CASE·VS 외).
- 서버(GitHub Actions, 로그인 없음) 매일 23:50: resolve_scheduled(RSS로 SCHEDULED→PUBLISHED) → index_check(검색 노출·등록) → insights.md → 인스타 카드(ig_post.py, 12/15 정상 게시 확인).
- 월요일: 서버 Claude가 weekly_review.md → stats/strategy.md (실험 1~2개/주, 실험표 누적).
- 대체 실행: run_ci.py의 agent() — Claude 실패/한도 소진 시 Codex(ChatGPT 로그인, `codex exec` workspace-write+network)로 1회 대체. Codex로 네이버 에디터 열기까지 검증(12/15). Gemini CLI는 설정이 API키 방식이라 미사용.
- 스킬(12/16): 전역 claude-seo·marketingskills 설치. 블로그엔 humanizer 한국어 규칙(daily_prompt 4-2), 중복 주제(제목 60%↑ 유사 -30)·제로폭 문자 검사(review_post) 반영. 피드백 루프=insights.py+weekly_review(별도 스킬 불필요).
- 조회수 비교(12/7~14): 많이 읽힌 글은 전세대출(32)·증여공제(17), 안 읽힌 글은 검색등록 0%·'총정리' 제목 36%.
- 마지막 커밋: 이 파일 커밋 (git log -1).

## 다음 할 일
01. 기존 `fr=None` 문제는 iframe 이름 부착 전 조회가 원인. `content_frame()` 수정으로 해결 확인.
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
