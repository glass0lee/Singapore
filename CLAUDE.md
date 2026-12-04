# CLAUDE.md — 싱가포르 가족 여행수첩 작업 인수인계

7인 가족의 싱가포르 여행(2027-02-26 금 ~ 03-01 월, 귀국편 도착 03-02)을 위한 한국어 PWA예요. 빌드 단계가 없는 정적 웹앱이고, 이 폴더가 곧 소스이자 배포물이에요.

- 공개 주소: https://glass0lee.github.io/Singapore/ (GitHub Pages, `main` 브랜치 루트)
- 저장소: `glass0lee/Singapore`. 상하이 앱(`glass0lee/Shanghai`)과는 **완전히 별개**예요. 상하이 저장소는 건드리지 않아요.
- 확정 디자인: “1A 폴라로이드 산책”(코발트 #203db0 = 글자·버튼, 레몬 = 시간·다음 일정 강조).
- 사용자(요청자)는 한국어로 소통해요. 보고·커밋 메시지·화면 문구는 한국어로 써요.

## 꼭 지킬 규칙

1. **배포는 요청이 있을 때만.** 작업은 브랜치(예: `v3-final`, 새 작업은 새 브랜치)에서 하고, 가족 검수 뒤 사용자가 “올려줘/배포해줘”라고 할 때만 `main`에 fast-forward로 올려요. `main`에 push하면 곧바로 가족 휴대폰 앱이 바뀌어요.
2. **확인 안 된 정보를 확정하지 않아요.** 2027년 영업시간·가격·재고·라마단 특례·예약 상태·운영사·특별식 신청 여부·기내 제공 물품 등은 “확인 필요”로 둬요. 일정 시각을 임의로 바꾸지 않아요.
3. **가족 역할 문구 금지.** 누가 먹고·사고·기다리고·쉬고·관람할지 정하거나 개인 취향을 추측하는 문구를 쓰지 않아요(“부모님과 아이가 먹기 쉬운” → “메뉴와 주문 팁”). 부산팀·인천팀, 합류, 머라이언 가족사진, 엠부 환갑 점심 문구는 일정 자체라 유지해요.
4. **사진은 출처와 함께.** 공개 자료 사진은 작가·원제·라이선스·변환 내역을 기록해요. 가족 업로드 사진은 “가족이 올린 사진”으로만 표시하고 촬영자·라이선스를 추정하지 않아요. 개인 드라이브 링크·블로그 원본은 앱에 넣지 않아요.
5. **저장 이름을 바꾸지 않아요.** localStorage `sgTrip2027.*`, IndexedDB `SingaporeTrip2027_v1`(store `vouchers`), 서비스워커 캐시 `sg-trip-<버전>`, manifest id `singapore-family-2027-02-26`. 바꾸면 가족 휴대폰의 예약 파일·메모·선택값이 사라져요.
6. **보고는 실제로 확인한 범위만.** 헤드리스 크롬으로 확인한 것과 실제 기기에서 확인한 것을 구분해서 써요.

## 수정 순서 (데이터 → 번들 → 오프라인 목록 → 검수)

```
# 1) data/*.json 을 고쳐요. js/data.js 는 직접 고치지 않아요(생성 파일).
python3 tools/build-data.py        # data/*.json → js/data.js (연결 오류가 있으면 멈춰요)
python3 tools/build-precache.py    # offline-files.js(파일 목록·SHA-256·버전) + sw.js 첫 줄 버전 갱신 — 파일을 하나라도 바꾸면 꼭 다시

# 2) 검수 (앱 폴더에서 서버를 먼저 켜요)
python3 -m http.server 8765 --bind 127.0.0.1 &
TZ=Asia/Seoul node tools/test-time.js && TZ=Asia/Singapore node tools/test-time.js   # 다음 일정 계산 40개 기준점
python3 tools/e2e-test.py /tmp/shots /path/to/research.md   # 기존 장면 1~10 (96개). research.md 인자는 생략 가능
python3 tools/e2e-v3.py /tmp/shots-v3                        # 최종 수정·후속01 (87개)
git worktree add /tmp/sg-prev origin/main                    # 직전 배포본(갱신 시험용, 끝나면 git worktree remove /tmp/sg-prev)
python3 tools/e2e-v4.py /tmp/shots-v4 /tmp/sg-prev           # 후속02·03 + 직전 버전→이번 버전 갱신·비행기 모드 (70개, 포트 8766도 써요)
```

- 브라우저 검수는 Playwright + `/usr/bin/google-chrome`을 써요. 시각은 `page.clock.set_fixed_time`으로 넣어요. `?now=` 주소는 localhost에서만 동작해요(`TEST_HOST`).
- 검수 결과는 `VERIFY-KO.md` 맨 위에 새 버전 절로 추가해요(이전 기록은 아래에 남겨요).
- 설치된 앱은 `sw.js`의 바이트가 바뀌어야 새 버전을 받아요. `build-precache.py`가 첫 줄에 버전을 적으니 `sw.js`를 손으로 되돌리지 마세요.
- 커밋 메시지 끝에는 attribution 줄을 붙여요.

## 파일 지도

| 파일 | 내용 |
|---|---|
| `index.html` | 셸. 스크립트 순서: data → time → pen → core → offline → **guide** → app |
| `js/time.js` | 시간대 계산(고정 오프셋 Asia/Seoul +9, Asia/Singapore +8), `timeline()`·`status()`(before/next/rest/done, 1분 여유) |
| `js/core.js` | 상태·저장소(`store`, `state`), 장소 `place()`, 선택 `resolve()`, `PLAN`(고른 경우에만 넣는 행사 처리)·`EVENTS`·`LEGS`, 대표사진 `cover()`, 길찾기 URL, 검색 |
| `js/app.js` | 홈(숙소·다음 일정·하루 수첩)·장소/식당 목록·상세 시트·바우처·설정·하단 메뉴·이벤트(`ACT`). **파일 끝의 IIFE**(“Singapore journal photos + stickers v2”)가 일정별 사진·스티커를 덮어써요(`stops` 맵) |
| `js/guide.js` | 기초회화 탭·확대 문장, 기내 가이드, 싱가포르 소개·장소 이야기, 마사지 요금, 푸난몰 안내, **날짜별 동선지도**(Leaflet), 리틀인디아 세 곳·무스타파 쇼핑 |
| `js/offline.js`, `sw.js`, `offline-files.js` | 오프라인 저장(SHA-256 검증 프리캐시). 설정 → 오프라인 준비 |
| `js/vendor/leaflet.js`, `css/leaflet.css`, `js/map-base.js` | 지도를 처음 열 때만 읽어요(프리캐시에 포함). 바탕은 OSM(`maps/NOTICE.txt`) |
| `tools/build-precache.py` | 오프라인 목록(`offline-files.js`) + `sw.js` 첫 줄의 버전 표시 |
| `css/app.css` | 전체 스타일. rem 기준이라 `html.big`(큰 글씨 125%)·`html.kid`·`html.stack`(좁은 화면)이 따라가요 |
| `tools/build-data.py` | 묶기 + 연결 검사(장소·문구·사진·회화·이야기 출처·지도 좌표) |

### 데이터 (`data/`)

| 파일 | 내용 |
|---|---|
| `singapore-plan.json` | **일정의 유일한 원본.** 4일, stops·legs. `d1-air`/`d4-air`는 항공 카드(팀별 rows). 시각 없는 stop은 `when` 필수. `onlyIfChosen`(d2-03 오전 선택)·`skipWith`(고르지 않았을 때의 직행 이동) |
| `stop-copy.json` | 일정별 adult/kid/memo 문구, `restUntil`, `choice`(선택지별 문구) |
| `places.json` | 장소 사전(`places`). 앨범 순서는 `albums`에 `id=사진ID`를 적은 순서(대표 = `famCover`), `noPhoto`·`photoLink`는 무스타파 카페처럼 사진 칸을 접고 외부 사진 링크만 둘 때. 그 밖에 선택 자리(`choices`: `@dome @park @meal @morning @breakfast @cruise`), 일정 아래 선택 링크(`optional`), 펫샵·마사지 지점 목록 등. `famCover`·`coverTag`로 대표사진 지정, `searchOnly`는 검색만(목록 제외) |
| `book-cards.json` | 여행책 카드 43개(장소 카드가 있으면 title/adult가 places보다 우선) |
| `research.json` | 장소별 조사표(points·tip·Q/A·출처 R/O/L 번호) |
| `food.json` | 식당 메뉴·주문 팁·전용 주문문(영어 원문 → `phrasebook.json`의 ID로 연결) |
| `phrasebook.json`, `inflight.json` | 기초회화 5분류, 지상 회화·주문문·쇼핑, 기내 18카드/21문장(같은 ID를 기내 가이드와 공유) |
| `place-stories.json` | 장소 이야기 31편(`placements`로 상세에 연결, `guide:singapore`는 싱가포르 소개) |
| `guide.json` | 싱가포르 소개(국기·연표·출처), 푸난몰 안내 |
| `massage-prices.json` | 마사지 네 지점·코스·시간별 1인 요금(2026-12-04 기준) |
| `route-data.json` | 동선지도 5구간(d1pm d2am d2pm d3am d3pm)·좌표 64곳·숙소 기준점. 3월 1일은 지도 없음 |
| `little-india.json`, `mustafa-shopping.json` | 후속01: 리틀인디아 선택 관광지 세 곳, 무스타파 선물·층별 안내(2026년 방문 후기 기준) |
| `family-photo-links.json` | 책 사진 53장(`photos/book`, 후속02·03에서 옛 사진 25장 정리) |
| `family-photos.json` | 업로드 50장(`photos/family`, 13·34번은 `hide`), 공개 자료(`photos/extra`), 리틀인디아(`photos/little-india`), 후속02 사용자 제공 6장(`photos/updates-02`, `sourceLabel` = ‘사용자 제공 자료’) |
| `web-photo-sources.json` | 웹 사진(`photos/web`) 출처. 앱에서는 `web:키` 행으로 크게 보기에도 들어가요(`id=web:flower`처럼 앨범에 적을 때만) |
| `catalog-groups.json` | 후속02·03: 장소·식당 목록의 날짜·시간대 묶음(행사 → 묶음, 일정에 없는 후보의 기본 자리). 실제 방문은 `PLAN`·`resolve()`가 정해요 |

## 화면 구조에서 알아 둘 점

- **하단 메뉴**(장소 · 식당 · 홈 · 기초회화 · 설정)는 `#nav` 하나예요. 상세 시트(`dialog#sheet`)를 열면 그 안으로 옮기고, 닫으면 `afterClose()`가 제자리로 돌려요. 메뉴 ID를 복제하지 마세요.
- 상세는 `openSheet(kind, html, tag)` 스택이에요. `tag`(예: `place:id`, `slot:id`, `dayMap:d3am`)가 있으면 뒤로 갈 때 `reopenTop()`이 최신 상태로 다시 그려요. 새 상세 종류를 만들면 `reopenTop`의 표에 등록해요.
- 브라우저/안드로이드 뒤로 가기는 `history` 한 칸(`sgSheet`)으로 처리해요(`popstate`).
- 바우처는 설정 맨 위 → `openWallet()`. 예전 `tab('wallet')` 호출도 여기로 와요. 예약 상태(근거 있음·예약 예정·현장 선택)와 파일 개수는 별개예요.
- 상세의 대표를 누르면 `photoKey(p, cover)`(대표를 맨 앞에 둔 앨범)로 그 사진부터 열고, ‘사진 더 보기’에는 대표를 빼고 보여 줘요. 작은 사진의 번호는 전체 목록 기준이에요.
- 장소·식당 목록은 `listGroupsHTML()`이 날짜 → 시간대 → 방문 순서로 묶어요. 목록을 열어 보기만 해서는 선택값이 바뀌지 않아요.
- 선택값은 `state.choice` 하나를 홈·수첩·상세·지도·설정이 같이 읽어요. 상세나 지도 핀을 열어 보기만 해서는 선택·다음 일정·다녀왔어요가 바뀌면 안 돼요.

## 남은 항목 (2026-12-05 후속02·03 뒤)

- 실제 휴대폰·태블릿·설치본(홈 화면 앱)에서의 확인(후속02·03의 비행기 모드 6장·선물 도감·큰 글씨 숙소 버튼 포함), 아이폰 사파리 뒤로 가기.
- 그린 컬렉티브·푸난 루프 가든 잔디정원 사진은 재게시 허가 미확인이라 원문 링크로만.
- 머라이언 → 더 숍스 → 엠부 이동 시간, 매장 개점 시각, 두 힌두 사원의 2/28 개방 시간은 미정.
- 자세한 검수 항목과 이전 버전 기록은 `VERIFY-KO.md`, 설치 안내는 `INSTALL-KO.md`.
