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

`sw.js`·`js/offline.js`(해시 검증 캐시, 캐시 이름 `sg-trip-`), `js/search.js`의 searchNorm·matchAt·matchRank, `js/v28.js`의 famOpen·famLoad·famImportFile, `js/app.js`의 바우처 IndexedDB 구조, `js/route-map.js`의 ‘일정 사이 이동 버튼’ 방식. 상하이의 지도·중국어 주문·디즈니 콘텐츠와 저장 키(`shTrip*`, `ShanghaiTripLayout_v1`)는 가져오지 않았어요. 원본 상하이 앱 파일은 건드리지 않았어요.

## 기기 저장 이름(싱가포르 전용)

`localStorage: sgTrip2027.*` · `IndexedDB: SingaporeTrip2027_v1(바우처), sgTrip2027FamilyPhotos(가족 사진)` · `Cache: sg-trip-<버전>` · 매니페스트 `id: singapore-family-2027-02-26`

## 공개 파일과 가족 파일

- 이 폴더에는 예약번호·예약서·가족 책 사진이 **없어요**. 공개 호스팅에 올려도 되는 파일만 있어요.
- 가족 책 사진 78장은 `singapore-family-photos.json`(제공된 `tools/build_family_import.py`로 생성)으로 따로 전달해 각 휴대폰에서 가져와요.
- 웹 사진은 출처 파일에 라이선스가 적힌 2장(센트럴 소방서 CC BY-SA 3.0, 플라워 돔 CC BY 2.0)만 넣었어요. 나머지 17장은 이용 조건을 확인하지 못해 뺐고, 그 자리는 가족 책 사진이나 선 아이콘이 보여요. 허락을 확인하면 `tools/build-data.py`의 `WEB_OK`에 ID를 추가하고 `photos/web/`에 파일을 넣으세요.

## 시험

```
node tools/test-time.js                                   # 다음 일정 계산(시간대 3종)
python3 tools/e2e-test.py <가족사진.json> <캡처 폴더>      # 5절 확인 장면 73개(Playwright + 크롬)
```

시험용 시각(`?now=2027-02-27T08:45:00+08:00`)은 localhost에서만 먹혀요. 배포 주소에서는 항상 휴대폰의 실제 시각을 써요.
