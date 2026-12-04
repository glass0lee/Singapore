# 싱가포르 가족 여행수첩 (2027. 2. 26.~3. 1.) · 1A 폴라로이드 산책

빌드 단계가 없는 정적 웹앱(PWA)이에요. 이 폴더가 곧 소스이자 배포물이에요.

## 실행

```
python3 -m http.server 8765 --bind 127.0.0.1     # 이 폴더에서
# 브라우저: http://localhost:8765/index.html
```

안드로이드에 설치하려면 이 폴더를 **https 주소**(예: 상하이 앱과 같은 정적 호스팅의 `/Singapore/` 경로)에 그대로 올리고 `INSTALL-KO.md`를 따라요. 경로는 상대 주소라 어느 폴더에 올려도 돼요.

## 구조

| 파일 | 역할 |
| --- | --- |
| `data/singapore-plan.json` | **일정·이동의 유일한 원본**(stops 41 · legs 37). 제공 ZIP 그대로 |
| `data/book-cards.json` `family-photo-links.json` `web-photo-sources.json` | 장소 카드 43 · 가족 사진 연결 78 · 웹 사진 출처 19. ID·캡션 그대로 |
| `data/places.json` `stop-copy.json` `food.json` | 지도 검색어·주소·별칭 / 행사별 화면 문구 / 메뉴·영어 주문문 |
| `tools/build-data.py` | 위 JSON을 검사해 `js/data.js`로 묶음(값은 바꾸지 않음) |
| `tools/build-precache.py` | 오프라인 파일 목록 `offline-files.js`(SHA-256) 생성 |
| `js/time.js` | 실제 시각 → 다음 일정(시간대 고정 차이 계산) |
| `js/core.js` | 저장·택1 반영·가족 사진·바우처·지도 주소·검색 |
| `js/app.js` `css/app.css` | 화면(홈·1A 수첩·장소·식당·바우처·설정) |
| `js/pen.js` | 즉석사진 아래 손글씨(획으로 그림, 글꼴 파일 없음) |
| `sw.js` `js/offline.js` | 설치·오프라인(파일 해시 검증) |

데이터를 고친 뒤에는 `python3 tools/build-data.py && python3 tools/build-precache.py`.

## 상하이 v2.9.1에서 옮긴 것

`sw.js`·`js/offline.js`(해시 검증 캐시, 캐시 이름 `sg-trip-`), `js/search.js`의 searchNorm·matchAt·matchRank, `js/app.js`의 바우처 IndexedDB 구조, `js/route-map.js`의 ‘일정 사이 이동 버튼’ 방식. 상하이의 지도·중국어 주문·디즈니 콘텐츠와 저장 키(`shTrip*`, `ShanghaiTripLayout_v1`)는 가져오지 않았어요. 원본 상하이 앱 파일은 건드리지 않았어요.

## 기기 저장 이름(싱가포르 전용)

`localStorage: sgTrip2027.*` · `IndexedDB: SingaporeTrip2027_v1(바우처)` · `Cache: sg-trip-<버전>` · 매니페스트 `id: singapore-family-2027-02-26`

## 사진과 스티커 (v1.2, 2026-12-03)

- 가족이 준 보완 ZIP의 `apply.py`를 그대로 실행해 적용했어요. **위키미디어 공용 사진 24장**(책 사진 22컷 교체, 리버크루즈 대표 1컷 교체, 앨버트 센터 1컷 추가)과 **일정 13곳의 스티커**가 들어갔어요. 스티커와 사진 덧입히기 코드는 `js/app.js`·`css/app.css` 끝의 `Singapore journal photos + stickers v2` 구간이에요.
- 새 사진의 촬영자·라이선스는 `data/family-photo-links.json`의 `attribution`과 `data/web-photo-sources.json`에 있고, 앱에서는 사진 옆과 설정 → 사진 출처에 보여요.
- 그 밖에 웹 사진 18장(`photos/web`)과 여행책 사진 56장(`photos/book`)이 그대로 들어 있어요. 이 가운데 라이선스가 적힌 것은 센트럴 소방서·플라워 돔 2장뿐이고, 나머지는 이용 허락을 확인하지 않은 채 공개 저장소에 올라가 있어요.
- 대표 사진 순서: 웹 사진 → 책 사진 자리의 사진 → 없으면 선 아이콘. 일정 목록에서는 보완 ZIP의 `stops.json`이 정한 사진이 우선해요.
- 예약번호·예약서는 이 폴더에 없어요. 각 휴대폰의 바우처 탭에만 저장돼요.

## v2.0 일정 개편 (2026-12-04 최종 수정지시서)

- 일정: 1일차·귀국편은 항공 카드 한 장에 부산팀·인천팀 두 줄(`type: "flights"`, 공항별 현지 시각). 2일차 머라이언 파크 가족사진 → 주빌리 브리지 경유 수변 → 오전 선택(마리나 스퀘어 기본 추천·도서관·소방서·선텍) → 엠부, 휴식 16:00까지, 갤러리 16:30. 3일차 숙소 → 아침 식당(기본 아난다 바반 95번 지점) → 무스타파 → 술탄 모스크 → 하지 레인 → 블랑코.
- 시각이 정해지지 않은 경유지는 `time` 없이 `when`(‘아침 식사 후’)만 가져요. 실시간 카드는 이런 경유지를 ‘지금 구간’에 순서대로 보여 줘요.
- 고르는 자리: `@dome`·`@park`·`@meal`(기존) + `@morning`·`@breakfast`·`@cruise`(새로). 저장 키는 기존 `sgTrip2027.choice` 안에 함께 들어가요.
- 조사표 보강본의 표 2·3은 `data/research.json`, 패치 ZIP의 역사·선물 카드는 `data/field-notes.json`이에요.

## v3.0 최종 수정 (2026-12-05 최종 수정지시서)

- 하단 메뉴 장소 · 식당 · 홈 · 기초회화 · 설정. 메뉴 요소 하나(`#nav`)를 상세 화면(`dialog#sheet`) 안으로 옮겼다가 닫으면 되돌려요.
- 새 데이터: `data/phrasebook.json`·`inflight.json`(회화·기내 카드), `place-stories.json`(이야기 31편), `massage-prices.json`, `guide.json`(싱가포르 소개·푸난몰 안내), `route-data.json`(동선지도 5장), `family-photos.json`(업로드 50장·공개 자료 사진).
- 새 화면 코드: `js/guide.js`. 동선지도는 `js/vendor/leaflet.js`·`css/leaflet.css`·`js/map-base.js`(OSM 바탕, `maps/NOTICE.txt`)를 지도를 처음 열 때 읽고, 오프라인 목록에 들어 있어요.
- 후속 01: `data/little-india.json`(리틀인디아 세 곳), `data/mustafa-shopping.json`(무스타파 선물·층별 안내), 사진 `photos/little-india/`.
- 검수: `python3 tools/e2e-v3.py <캡처 폴더>` + 기존 `tools/e2e-test.py`, `tools/test-time.js`.

## 시험

```
node tools/test-time.js                                   # 다음 일정 계산(시간대 3종)
python3 tools/e2e-test.py "" <캡처 폴더>                  # 확인 장면 89개(Playwright + 크롬)
```

시험용 시각(`?now=2027-02-27T08:45:00+08:00`)은 localhost에서만 먹혀요. 배포 주소에서는 항상 휴대폰의 실제 시각을 써요.
