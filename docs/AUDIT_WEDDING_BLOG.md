# 결혼·신혼부부 네이버 블로그 자동화 — 감사 보고서

- 대상: `naver_autopost` (GitHub `kjy40223510-svg/naver-autopost`, 공개 저장소)
- 블로그: 두리살림 연구소 (blog.naver.com/two-of-us-wedding, 닉네임 웨딩마스타)
- 작성일: 2026-12-07 · 기준 커밋: 태그 `backup-before-quality-loop`

## 1. 구성 요소 지도

| 영역 | 파일 | 역할 |
|---|---|---|
| 프롬프트 | `daily_prompt.md` | 1회분 글 작성 지침 (주제·조사·양식·스티커·발행·기록) |
| | `refresh_prompt.md` | 기존 글 최신화 지침 (1일·15일) |
| 템플릿·브랜드 | `twoofus.json` | 운영 서비스(투오브어스) 소개 정보·운영자 표시 문구 |
| | `templates/cta_modules.json` (신규) | 모듈형 CTA (save/neighbor/twoofus/affiliate/guidebook) |
| | `make_cards.py`, `brand_logo.py`, `make_brand.py` | 카드 이미지(썸네일·비교·체크리스트·단계), 로고·배너 |
| 생성 보조 | `keywords.py` | 네이버 자동완성 검색어 |
| | `count_chars.py` | 공백 제외 글자 수 |
| | `scripts/review_post.py` (신규) | 규칙 기반 원고 검사(lint) + 구조 점수 |
| | `scripts/analyze_blog_bench.py` (신규) | 상위 노출 글 구조 벤치마크 |
| 발행 | `post.py` | SmartEditor 자동 입력·발행·수정(`--update`), 스티커·이미지·CTA 확장·심사 게이트 |
| | `common.py`, `login.py` | 브라우저 실행·쿠키 로그인 (**변경 없음**) |
| | `make_hub.py`, `posts/hub.txt` | 모음글(공지) 자동 갱신 |
| 실행·스케줄 | `.github/workflows/post.yml` | 하루 5회 발행 (08·11·14·17·20시 KST) (**변경 없음**) |
| | `.github/workflows/maintenance.yml` | 통계(매일)·주간 리포트(월)·최신화(1·15일) (**변경 없음**) |
| | `run_ci.py` | 한도·간격 확인 → `claude -p` 실행 |
| | `run_daily.ps1` | 로컬(Windows) 실행기 — 예약 작업은 비활성 |
| 로그·지표 | `posts/log.csv` | 발행 기록 (한도·간격·모음글·연관 글의 원천) |
| | `stats/history.csv`, `report.py`, `stats.py` | 방문자·이웃·글 수, 주간 리포트 |
| | `posts/reviews/*.json` (신규) | 4축 심사·A/B 후보 기록 |
| 인증 | GitHub Secrets `NAVER_AUTH_STATE`, `CLAUDE_CODE_OAUTH_TOKEN` | 저장소에 평문 없음 (**변경 없음**) |

## 2. 흐름
```
cron → run_ci.py (한도 5/일, 간격 60분) → claude -p daily_prompt.md
  → keywords.py → WebSearch(공식 출처 2+) → 원고 html → make_cards.py
  → [신규] review_post.py + 4축 심사 루프(85점) → posts/reviews/<slug>.json
  → post.py --publish ([신규] CI에서 심사 게이트) → log.csv → make_hub.py → 모음글 갱신 → git push
```

## 3. 발견 사항

### 3-1. 운영 안정성
| # | 발견 | 근거 | 조치 |
|---|---|---|---|
| A1 | **권한 거부로 발행 실패했는데 "성공"으로 끝남** | 2026-12-07 11시 회차: Claude가 `This command requires approval`로 스크립트 실행을 못 하고 종료, 워크플로 success, 알림 없음 | `run_ci.py`: 실행 규칙 명시(`python <script>` 형식만) + python3 변형 허용 + **새 PUBLISHED 행이 없으면 exit 3 → GitHub 실패 메일** |
| A2 | 품질 기준이 프롬프트 자체 점검뿐, 강제 장치 없음 | 기존 daily_prompt 5단계 | 4축 심사 루프 + `post.py` 심사 게이트(CI에서 85점·lint 통과 필수) |
| A3 | 투오브어스 소개가 프롬프트 안 하드코딩 → 운영자 표시 누락 위험 | 기존 daily_prompt '투오브어스 블록' | `<!--CTA: twoofus-->` 모듈로 이동, 운영자 표시·UTM 자동 |
| A4 | log.csv를 로컬·CI가 함께 수정 → push 충돌 가능 | 2026-12-06 수동 push 거절 1회 | 워크플로는 `pull --rebase` 후 push (기존). 로컬 작업 전 `git pull` 원칙 유지 |
| A5 | 네이버 쿠키 만료 시 전 회차 실패 | `common.py` CI 분기 `NEED_LOGIN` | 기존대로 실패 메일 → PC에서 `login.py` 후 Secret 갱신 (변경 없음) |

### 3-2. 콘텐츠 품질 (기준선)
새 lint(`scripts/review_post.py`)로 2026-12-07 발행 4편 측정:

| 글 | lint 점수 | 주요 감점 |
|---|---|---|
| 아이맞이지원금 소급 적용 | 70 | 제목 25자, 본문 1,339자, 이미지 3, 인용구 1, 스티커 4 |
| 모바일 청첩장 보내는 시기 | 58 | 제목 23자, 첫 5줄 키워드 없음, 본문 1,314자, 투오브어스 CTA 슬롯 없음 |
| 신혼부부 전세대출 조건 | 76 | 제목 25자, 본문 1,332자, 인용구 1, 스티커 4 |
| 맞벌이 연말정산 몰아주기 | 70 | 제목 22자, 첫 5줄 키워드 없음, 본문 1,319자 |

치명 오류(과장·지어낸 경험·깨지는 이모지)는 0건. 문제는 **분량·제목·리듬**.

### 3-3. 벤치마크 대비 (상위 40개 글 중앙값, `benchmark/wedding_blog/bench_summary.md`)
| 지표 | 상위글 | 우리(개선 전) | 새 기준 |
|---|---|---|---|
| 제목 길이 | 38자, 키워드 맨 앞 | 22~25자 | 28~40자, 검색어로 시작 |
| 본문 | 1,883자 | ~1,320자 | 1,700~2,300자 |
| 문단 평균 | 23자 | 2~3문장 | 1~2문장, 60자 안팎 |
| 이미지 | 6 | 3~4 | 4~5 (단계/상황 가이드 카드 추가) |
| 인용구 | 4 | 1 | 2~4 (요약 + ⚠️ 주의) |
| 굵게 | 22 | ~10 | 12+ |
| 스티커 | 0 | 4 | 2~3 (운영자 선호 유지) |
| 초반 요약 훅 | 22% | 있음 | 유지 (차별점) |
| 마무리 행동 유도 | 32% | 일부 | CTA 모듈로 100% |

### 3-4. 수익화 준비도
- 수익 슬롯 없음 → `affiliate`, `guidebook` 비활성 슬롯 신설 (설정 한 곳에서 켜면 이후 모든 글에 적용).
- 비교형 글 흐름(기준→장단점→상황별 가이드→체크리스트)을 지침에 명시, 상황별 가이드 뒤에 제휴 슬롯 고정.
- 제휴 활성화 시 공정위 표시 문구 필수 (`cta_modules.json` 주석).

## 4. 손대지 않은 것 (요구사항 5)
- `common.py`(로그인·쿠키), `login.py`, GitHub Secrets, `.github/workflows/*.yml`(스케줄), 로컬 예약 작업 설정 — **변경 없음**.
- `post.py` 기존 동작(새 글·`--update`·임시저장)은 유지, 추가만: CTA 확장(마커 없으면 영향 없음), CI 새 글 발행 시 심사 게이트(`SKIP_REVIEW_GATE=1`로 우회 가능, `_`로 시작하는 파일·`--update` 제외).

## 5. 남은 위험·후속 과제
1. 하루 5편 + 긴 글 → Claude 실행 시간 증가(회차당 약 8~12분 예상). 실패율·시간을 1주 관찰.
2. 4축 점수는 같은 모델의 자기 채점 → lint(규칙)로 하한선 보강. 주간 리포트에 평균 점수 추가 검토.
3. 벤치마크는 월 1회 재측정 권장 (`python scripts/analyze_blog_bench.py`).
4. 투오브어스 유입 측정 불가(GA 없음) → Firebase Analytics 연결 시 UTM 성과 확인 가능.
