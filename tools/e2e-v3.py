#!/usr/bin/env python3
"""브라우저 검수 — 2026-12-05 최종 수정지시서(하단 메뉴·기초회화·기내 가이드·싱가포르 소개·동선지도·푸난몰·마사지·사진·오프라인).
준비: 앱 폴더에서 `python3 -m http.server 8765 --bind 127.0.0.1`, Playwright + 크롬.
사용: python3 tools/e2e-v3.py [캡처 폴더]"""
import asyncio, datetime, json, pathlib, sys, urllib.parse
from playwright.async_api import async_playwright

BASE = "http://localhost:8765/index.html"
SHOTS = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "shots-v3"); SHOTS.mkdir(parents=True, exist_ok=True)
HERE = pathlib.Path(__file__).resolve().parent
results = []
def check(group, name, ok, detail=""):
    results.append((group, name, bool(ok), str(detail)[:700]))
    print(("PASS" if ok else "FAIL"), "|", group, "|", name, ("| " + str(detail)[:700]) if detail and not ok else "")
q = lambda url: dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
HOME_OK = "() => ({ open: document.querySelector('#sheet').open, hero: !!document.querySelector('#content #hero'), hotel: !!document.querySelector('#content .hotel'), y: Math.round(window.scrollY), tab: state.tab, navs: document.querySelectorAll('#nav').length, navParent: document.querySelector('#nav').parentElement.tagName, cur: (document.querySelector('#nav [aria-current]')||{}).dataset?.id })"
OVER = """() => { const w = document.documentElement.clientWidth, root = document.querySelector('#sheet').open ? document.querySelector('#sheetBody') : document.body;
  const clip = [...root.querySelectorAll('button, a, b, strong, h2, h3, p, span, small')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.right > w + 1 || r.left < -1); }).map(e => e.textContent.trim().slice(0, 18)).slice(0, 6);
  const nav = [...document.querySelectorAll('#nav button span')].filter(s => s.scrollWidth > s.clientWidth + 1 || s.getBoundingClientRect().right > w + 1).map(s => s.textContent);
  return { over: document.documentElement.scrollWidth - w, clip, nav, navH: Math.round(document.querySelector('#nav').getBoundingClientRect().height), navVisible: (() => { const r = document.querySelector('#nav').getBoundingClientRect(); return r.bottom <= innerHeight + 1 && r.top >= 0; })() }; }"""

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        errors = []
        async def page_at(iso="2027-02-27T08:45:00+08:00", tz="Asia/Seoul", vw=360, vh=780, ctx=None, offline_ok=False):
            ctx = ctx or await browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2, timezone_id=tz, locale="ko-KR")
            pg = await ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" and not (offline_ok and "ERR_INTERNET_DISCONNECTED" in m.text) else None)
            if iso: await pg.clock.set_fixed_time(datetime.datetime.fromisoformat(iso))
            await pg.goto(BASE); await pg.wait_for_selector("#hero"); await pg.wait_for_timeout(400)
            return ctx, pg
        async def tab(pg, t): await pg.click(f"#nav button[data-id='{t}']"); await pg.wait_for_timeout(250)
        async def home_btn(pg):
            await pg.click("#nav button[data-id='home']"); await pg.wait_for_timeout(350); return await pg.evaluate(HOME_OK)
        home_good = lambda h: not h["open"] and h["hero"] and h["hotel"] and h["y"] == 0 and h["tab"] == "home" and h["navs"] == 1 and h["navParent"] == "BODY" and h["cur"] == "home"

        # ═══ 1. 하단 메뉴 ═══
        ctx, pg = await page_at()
        nav = await pg.evaluate("[...document.querySelectorAll('#nav button')].map(b => b.dataset.id + ':' + b.innerText.trim())")
        check("하단 메뉴", "왼쪽부터 장소 · 식당 · 홈 · 기초회화 · 설정, 기초회화는 말풍선 아이콘", nav == ["places:장소", "food:식당", "home:홈", "phrases:기초회화", "settings:설정"] and await pg.evaluate("!!document.querySelector('#nav button[data-id=phrases] svg path')"), nav)
        deep = {}
        await pg.click(".daytabs button[data-id='1']"); await pg.click(".stop[data-id='d2-12']"); await pg.wait_for_timeout(200)
        await pg.click("#sheet .detail-photo"); await pg.wait_for_timeout(250)
        deep["사진 확대(일정→상세→사진)"] = await home_btn(pg)
        await pg.evaluate("window.scrollTo(0, 900)"); await pg.click(".daytabs button[data-id='2']"); await pg.click(".stop[data-id='d3-13']"); await pg.wait_for_timeout(200)
        await pg.click("#sheet .phrase[data-act=phrase]"); await pg.wait_for_timeout(200)
        deep["주문 확대(식당 상세→문장)"] = await home_btn(pg)
        await tab(pg, "settings"); await pg.click(".setwallet"); await pg.click("#sheet .slot[data-id='air-pus']"); await pg.wait_for_timeout(200)
        deep["바우처(설정→바우처→항공)"] = await home_btn(pg)
        await pg.evaluate("state.kid = true; render(); openColoring('express')"); await pg.wait_for_timeout(200)
        deep["색칠"] = await home_btn(pg); await pg.evaluate("state.kid = false; render()")
        await pg.click("button[data-act='funanGuide']"); await pg.click("#sheet button[data-act=place][data-id='oldHillStreetPolice']"); await pg.wait_for_timeout(200)
        deep["푸난몰→경찰서 상세"] = await home_btn(pg)
        for k, v in deep.items(): check("하단 메뉴", f"{k}: 하단 ‘홈’ 한 번으로 숙소·다음 일정이 있는 홈 맨 위", home_good(v), v)
        await pg.click(".daytabs button[data-id='1']"); await pg.click(".stop[data-id='d2-04']"); await pg.wait_for_timeout(150)
        await pg.click("#sheet .phrase[data-act=phrase]"); await pg.wait_for_timeout(150); k1 = await pg.inner_text("#sheetKind")
        await pg.click("#sheetBack"); await pg.wait_for_timeout(150); k2 = await pg.inner_text("#sheetKind")
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(250); esc_ok = not await pg.evaluate("document.querySelector('#sheet').open")
        check("하단 메뉴", "돌아가기는 한 단계 전(문장 → 엠부 상세), Escape는 상세 닫기", k1 == "직원에게 보여주기" and k2 == "장소 안내" and esc_ok, (k1, k2, esc_ok))
        await pg.evaluate("openEvent('d1-air')"); await pg.click("#sheet button[data-act=wallet]"); await pg.wait_for_timeout(150)
        w1 = await pg.evaluate("[document.querySelector('#sheetKind').textContent, document.querySelector('#nav [aria-current]').dataset.id]")
        await pg.click("#sheetBack"); await pg.wait_for_timeout(150); w2 = await pg.inner_text("#sheetKind"); await pg.click("#sheetClose")
        check("하단 메뉴", "항공편 안내의 ‘바우처에서 탑승권 보기’ → 설정 안 바우처(하단 ‘설정’ 켜짐), 돌아가기는 항공편 안내로", w1 == ["바우처", "settings"] and w2 == "항공편 안내", (w1, w2))
        await pg.click(".stop[data-id='d2-04']"); await pg.wait_for_timeout(150); await pg.go_back(); await pg.wait_for_timeout(300)
        check("하단 메뉴", "안드로이드·브라우저 뒤로 가기: 앱을 떠나지 않고 상세만 닫힘", not await pg.evaluate("document.querySelector('#sheet').open") and pg.url.startswith(BASE), pg.url)
        await ctx.close()

        # ═══ 2. 장소 탭: 싱가포르 소개 ═══
        ctx, pg = await page_at(); await tab(pg, "places")
        first = await pg.evaluate("document.querySelector('#content h1').nextElementSibling.className")
        n0 = await pg.evaluate("document.querySelectorAll('#list .card').length")
        await pg.fill("#q", "머라이언"); n1 = await pg.evaluate("[document.querySelectorAll('#list .card').length, !!document.querySelector('.introcard')]")
        check("장소 소개", "장소 제목 바로 아래 첫 항목이 ‘싱가포르 소개’, 검색·목록 개수에 들어가지 않음", first == "introcard" and n1[1] and n0 > 0 and not await pg.evaluate("[...document.querySelectorAll('#list .card')].some(c => c.textContent.includes('싱가포르 소개'))"), (first, n0, n1))
        await pg.fill("#q", ""); await pg.click(".introcard"); await pg.wait_for_timeout(300)
        g = await pg.evaluate("""() => { const f = document.querySelector('#sheet .flag img'); return { flag: f && f.naturalWidth > 0 && Math.abs(f.naturalWidth / f.naturalHeight - 1.5) < 0.01, alt: f && f.alt, tl: document.querySelectorAll('#sheet .timeline li').length,
          text: document.querySelector('#sheetBody').innerText, src: document.querySelectorAll('#sheet .sources a').length, revisit: [...document.querySelectorAll('#sheet button[data-act=place]')].map(b => b.dataset.id) }; }""")
        check("장소 소개", "국기(3:2 그대로·대체 텍스트)·시차·공용어·연표 6줄·독립기념일·출처", g["flag"] and g["alt"].startswith("위는 빨강, 아래는 흰색") and g["tl"] == 6 and "한 시간 느려요" in g["text"] and "1965년 8월 9일" in g["text"] and "싱가포르의 독립기념일은 왜 8월 9일일까요?" in g["text"] and g["src"] >= 6, {k: v for k, v in g.items() if k != "text"})
        check("장소 소개", "‘여행하며 다시 보기’에서 리버크루즈·마리나베이 수변·마리나 배리지·술탄 모스크 상세", g["revisit"] == ["cruise", "waterfront", "gallery", "arab"], g["revisit"])
        await pg.screenshot(path=str(SHOTS / "intro-360.png"))
        await pg.click("#sheet button[data-act=place][data-id='cruise']"); await pg.wait_for_timeout(200)
        story = await pg.inner_text("#sheetBody")
        check("장소 소개", "장소 상세 → ‘이곳 이야기’ 본문·현장에서 찾아보세요·출처", "이곳 이야기" in story and "관광선이 다니는 강은 한때 화물의 길이었어요" in story and "현장에서 찾아보세요" in story, story[:200])
        await ctx.close()

        # ═══ 3. 기초회화 ═══
        ctx, pg = await page_at(); await tab(pg, "phrases")
        cats = await pg.evaluate("[...document.querySelectorAll('.talk-cats button')].map(b => b.innerText.replace('✓ ', ''))")
        counts = {}
        for i, c in enumerate(cats):
            await pg.click(f".talk-cats button[data-id='{i}']"); await pg.wait_for_timeout(150)
            counts[c] = await pg.evaluate("""() => { const rows = [...document.querySelectorAll('#content .phrases > .phrase')];
              return { n: rows.length, sentences: rows.reduce((a, r) => a + (r.classList.contains('phrase-pick') ? r.querySelectorAll('.pick-variant').length : 1), 0),
                order: rows.filter(r => r.tagName === 'BUTTON').every(r => { const k = [...r.children].map(x => x.tagName + (x.lang ? ':' + x.lang : '')); return k.join() === 'B,SPAN:en,SMALL'; }) }; }""")
        check("기초회화", "인사·도움 / 아이·이동 / 식당·결제 / 쇼핑 / 기내를 첫 화면에서 바로 고름", cats == ["인사·도움", "아이·이동", "식당·결제", "쇼핑", "기내"], cats)
        check("기초회화", "지상 회화 12문장(4+5+식당·결제 중 3) · 식당 공통·주문 12 · 쇼핑 8(새 7+카드 결제) · 기내 18카드/21문장", [counts[c]["n"] for c in cats] == [4, 5, 15, 8, 18] and counts["기내"]["sentences"] == 21, counts)
        check("기초회화", "목록 한 줄 = 한국어 뜻 → 영어(lang=en) → 읽기", all(v["order"] for v in counts.values()), counts)
        big = {}
        for cat, sel, want in ((3, ".phrase[data-id='shop-patches']", "Where can I find iron-on patches?"), (4, ".phrase[data-id='sq-stroller']", "Where can we pick up our stroller after landing?"), (4, ".phrase-pick[data-card='sq-wipes-tissues'] button[data-id='sq-wipes-tissues:1']", "tissues")):
            await pg.click(f".talk-cats button[data-id='{cat}']"); await pg.wait_for_timeout(120); await pg.click(sel); await pg.wait_for_timeout(200)
            r = await pg.evaluate("() => { const e = document.querySelector('.say-en'), k = document.querySelector('.say-ko'), r = document.querySelector('.say-read'); const fs = x => parseFloat(getComputedStyle(x).fontSize); return { en: e.textContent, lang: e.lang, ko: k.textContent, read: r.textContent, bigger: fs(e) > fs(k) && fs(k) >= fs(r), first: e.previousElementSibling === null, kind: document.querySelector('#sheetKind').textContent }; }")
            big[want] = r
            if cat == 4 and "tissues" in want: await pg.screenshot(path=str(SHOTS / "phrase-air-360.png"))
            h = await home_btn(pg); r["home"] = home_good(h); await tab(pg, "phrases")
        check("기초회화", "쇼핑→와펜 / 기내→유모차 수령 / 기내→물티슈·휴지(휴지 선택): 영어가 맨 위에 가장 크게, 아래에 뜻·읽기, 하단 홈 한 번에 홈", all(v["bigger"] and v["first"] and v["lang"] == "en" and v["ko"] and v["read"].startswith("읽기") and v["home"] for v in big.values()) and big["tissues"]["en"] == "Could I get some tissues, please?", big)
        await pg.click(".talk-cats button[data-id='3']"); card = await pg.evaluate("[...document.querySelectorAll('.phrase')].filter(b => b.dataset.id === 'travel-card-payment').length")
        await pg.click(".talk-cats button[data-id='2']"); card2 = await pg.evaluate("[...document.querySelectorAll('.phrase')].filter(b => b.dataset.id === 'travel-card-payment').length")
        check("기초회화", "‘카드로 결제할 수 있나요?’는 식당·결제와 쇼핑에서 같은 문장(ID) 하나", card == 1 and card2 == 1)
        allen = await pg.evaluate("JSON.stringify(D)")
        check("기초회화", "‘여기에 땅콩이 들어 있나요?(Does this contain peanuts?)’ 삭제, ‘땅콩 소스는 따로’는 유지", "Does this contain peanuts" not in allen and "땅콩이 들어 있나요" not in allen and "Peanut sauce on the side, please." in allen)
        await ctx.close()

        # ═══ 4. 식당·매장 주문문 ═══
        ctx, pg = await page_at()
        want = {"jumbo": "local-fried-rice-first", "embu": "local-high-chair", "tarik": "local-teh-tarik", "pets": "local-rabbit-toys", "satay": "local-peanut-sauce-side"}
        got = {}
        for pid, ph in want.items():
            await pg.evaluate(f"openPlace('{pid}')"); got[pid] = await pg.evaluate("[...document.querySelectorAll('#sheet .phrase')].map(b => b.dataset.id)"); await pg.click("#sheetClose")
        check("주문문", "점보→볶음밥 먼저, 엠부→아기 의자, 타릭→덜 달게, 펫샵→토끼 장난감, 사테→땅콩 소스 따로", all(want[k] in got[k] for k in want), got)
        bf = {}
        for pid in ("ananda", "azmi", "komala", "bangalore", "tekka"):
            await pg.evaluate(f"openPlace('{pid}')"); ids = await pg.evaluate("[...document.querySelectorAll('#sheet .phrase')].map(b => b.dataset.id)")
            bf[pid] = ids; await pg.click("#sheetClose")
        check("주문문", "일요일 아침 다섯 후보: 공통 3문장 + ‘커리는 따로’, 같은 문장 중복 없음", all({"local-small-share", "local-no-chilli-coriander", "local-sauce-side", "local-curry-side"} <= set(v) and len(v) == len(set(v)) for v in bf.values()), bf)
        await tab(pg, "food"); await pg.fill("#q", "점보"); await pg.click(".card[data-id=jumbo]"); a = await pg.inner_text("#sheetBody"); await pg.click("#sheetClose")
        await tab(pg, "home"); await pg.evaluate("openPlace('jumbo')"); b = await pg.inner_text("#sheetBody"); await pg.click("#sheetClose")
        check("주문문", "식당 탭에서 연 점보와 홈에서 연 점보의 문장이 같음, 제목 ‘메뉴와 주문 팁’", a == b and "메뉴와 주문 팁" in a and "볶음밥을 먼저 주시겠어요?" in a and "부모님과 아이가" not in a)
        await ctx.close()

        # ═══ 5. 기내 가이드 ═══
        ctx, pg = await page_at("2027-02-26T08:00:00+09:00")
        await pg.click(".daytabs button[data-id='0']"); await pg.click(".flight-card button[data-act=event], #ev-d1-air button.stop, .flight-card .fc-head button"); await pg.wait_for_timeout(200)
        has = await pg.evaluate("!!document.querySelector('#sheet button[data-act=inflight]')")
        if not has:
            await pg.evaluate("openEvent('d1-air')"); has = await pg.evaluate("!!document.querySelector('#sheet button[data-act=inflight]')")
        await pg.click("#sheet button[data-act=inflight]"); await pg.wait_for_timeout(200)
        t = await pg.inner_text("#sheetBody"); n = await pg.evaluate("[document.querySelectorAll('#sheet .checks input').length, document.querySelectorAll('#sheet .phrases > .phrase').length]")
        check("기내 가이드", "1일차 항공편 안내 → ‘싱가포르항공 기내 가이드’: 출발 전 준비 3개·기내 서비스·기내 회화 18카드", has and n == [3, 18] and "출발 전 준비" in t and "기내 서비스" in t and "기내 회화" in t, n)
        await pg.click("#sheet .checks input[data-aircheck='sq-kf']"); await pg.reload(); await pg.wait_for_selector("#hero")
        await tab(pg, "settings"); await pg.click(".setwallet"); await pg.click("#sheet .slot[data-id='air-icn']"); await pg.click("#sheet button[data-act=inflight]"); await pg.wait_for_timeout(200)
        kept = await pg.evaluate("document.querySelector('#sheet .checks input[data-aircheck=sq-kf]').checked")
        check("기내 가이드", "설정→바우처→인천 항공편에서도 같은 가이드, 체크 표시는 기기에 보관(로그인 정보 저장 없음)", kept and "크리스플라이어" not in await pg.evaluate("Object.values(localStorage).join()"), kept)
        await pg.evaluate("openEvent('d4-air')"); ret = await pg.evaluate("[!!document.querySelector('#sheet button[data-act=inflight]'), document.querySelector('#sheetBody').innerText.includes('3/2(화) 00:10')]")
        check("기내 가이드", "4일차 귀국편 안내에도 기내 가이드, 귀국편 현지 날짜(3/2 00:10) 유지", ret == [True, True], ret)
        await ctx.close()

        # ═══ 6. 동선지도 ═══
        ctx, pg = await page_at("2027-02-27T08:45:00+08:00")
        btns = {}
        for d in range(4):
            await pg.click(f".daytabs button[data-id='{d}']"); btns[d] = await pg.evaluate("[!!document.querySelector('.dayhead button[data-act=mapDay]'), document.querySelector('.dayhead h3').textContent]")
        check("동선지도", "1~3일차 제목 옆 ‘동선지도 보기’, 4일차는 버튼 없이 일정표", [btns[d][0] for d in range(4)] == [True, True, True, False], btns)
        await pg.click(".daytabs button[data-id='3']"); d4 = await pg.evaluate("[...document.querySelectorAll('#day-4 .stop')].length")
        check("동선지도", "4일차는 공원·식사·공항·항공편 일정과 개별 길찾기를 그대로 봄", d4 >= 7, d4)
        info = {}
        for d, sid in ((0, "d1pm"), (1, "d2am"), (1, "d2pm"), (2, "d3am"), (2, "d3pm")):
            await pg.click(f".daytabs button[data-id='{d}']"); await pg.click(".dayhead button[data-act=mapDay]"); await pg.wait_for_selector("#sheet .leaflet-container")
            if (await pg.evaluate("document.querySelector('.daymap').dataset.sid")) != sid: await pg.click(f"#sheet button[data-act=mapSlot][data-id='{sid}']"); await pg.wait_for_selector("#sheet .leaflet-container")
            await pg.wait_for_timeout(400)
            info[sid] = await pg.evaluate("""() => ({ sid: document.querySelector('.daymap').dataset.sid, route: [...document.querySelectorAll('.maplist .maprow.route, .maplist .maprow.pending')].map(r => r.innerText.replace(/\\s+/g, ' ')),
              near: document.querySelectorAll('.maplist .maprow.near').length, pins: document.querySelectorAll('.leaflet-marker-icon .pin').length, hotel: document.querySelector('#dayMap').dataset.hotel,
              house: !!document.querySelector('.leaflet-marker-icon.hotel-marker'), credit: document.querySelector('.daymap .credits').innerText.includes('OpenStreetMap'), slots: [...document.querySelectorAll('.map-slots button')].map(b => b.innerText.replace('✓ ', '')) })""")
            await pg.screenshot(path=str(SHOTS / f"map-{sid}-360.png"))
            await pg.click("#sheetClose")
        ok = (info["d1pm"]["route"][:1] == ["1 점보 시푸드 · 리버사이드 포인트"] and "?" in info["d1pm"]["route"][1] and info["d2am"]["route"] == ["1 머라이언 파크", "2 마리나 베이 샌즈 쇼핑몰 · 더 숍스", "3 엠부 뷔페"]
              and info["d2pm"]["route"][0] == "1 지속가능 싱가포르 갤러리" and info["d3am"]["route"][:2] == ["1 아난다 바반", "2 무스타파 센터"] and info["d3pm"]["route"][0] == "1 비보시티")
        check("동선지도", "5개 구간(2/26 오후·저녁, 2/27 오전·점심/오후·저녁, 2/28 오전·점심/오후·저녁) 방문 순서", ok, {k: v["route"] for k, v in info.items()})
        check("동선지도", "2·3일차는 지도 안에서 오전·점심 / 오후·저녁 전환, 1일차는 한 장", info["d2am"]["slots"] == ["오전·점심", "오후·저녁"] and info["d3pm"]["slots"] == ["오전·점심", "오후·저녁"] and info["d1pm"]["slots"] == [], {k: v["slots"] for k, v in info.items()})
        check("동선지도", "숙소는 지도 화면 안에 있을 때만 집 모양(번호 없음), 지도 출처 표시", all((v["hotel"] == "1") == v["house"] and v["credit"] for v in info.values()) and any(v["house"] for v in info.values()), {k: (v["hotel"], v["house"]) for k, v in info.items()})
        total = await pg.evaluate("new Set(D.route.sections.flatMap(s => [...s.route.filter(k => k[0] !== '@'), ...s.near, ...s.extra])).size + ' / ' + Object.keys(D.route.places).length")
        check("동선지도", f"5개 지도에 방문·주변 장소 {total}곳(지시서 61곳 + 후속01 리틀인디아 3곳, 숙소 기준점 별도)", total == "64 / 64", total)
        # 선택 동작
        await pg.click(".daytabs button[data-id='2']"); await pg.click(".dayhead button[data-act=mapDay]"); await pg.wait_for_selector("#sheet .leaflet-container")
        if (await pg.evaluate("document.querySelector('.daymap').dataset.sid")) != "d3am": await pg.click("#sheet button[data-act=mapSlot][data-id='d3am']"); await pg.wait_for_selector("#sheet .leaflet-container")
        await pg.click("#sheet .map-choice button[data-act=choose]"); await pg.click("#sheet button[data-act=choose][data-id='breakfast:tekka']"); await pg.wait_for_timeout(300)
        await pg.click("#sheetBack"); await pg.wait_for_selector("#sheet .leaflet-container"); await pg.wait_for_timeout(300)
        tk = await pg.evaluate("[[...document.querySelectorAll('.maplist .maprow.route')].map(r => r.innerText.replace(/\\s+/g,' ')).slice(0, 2), [...document.querySelectorAll('.maplist .maprow.near')].some(r => r.dataset.id === 'tekka')]")
        await pg.click("#nav button[data-id=home]"); await pg.wait_for_timeout(300); h = await pg.evaluate("[document.querySelector('#ev-d3-13 .album-caption strong').textContent]")
        check("동선지도", "지도에서 테카센터 선택: 1번 테카센터·2번 무스타파, 테카 주변 핀은 따로 안 뜸, 수첩에도 한 번만 반영", tk[0] == ["1 테카센터 · 1층 호커센터", "2 무스타파 센터"] and not tk[1] and h == ["테카센터 · 1층 호커센터"], (tk, h))
        await pg.evaluate("openChoose('@breakfast')"); await pg.click("#sheet button[data-id='breakfast:ananda']"); await pg.click("#sheetClose")
        await pg.click(".daytabs button[data-id='1']"); await pg.click(".dayhead button[data-act=mapDay]"); await pg.wait_for_selector("#sheet .leaflet-container")
        if (await pg.evaluate("document.querySelector('.daymap').dataset.sid")) != "d2am": await pg.click("#sheet button[data-act=mapSlot][data-id='d2am']"); await pg.wait_for_selector("#sheet .leaflet-container")
        await pg.click("#sheet .maprow[data-id='library']"); await pg.click("#mapSel button[data-act=place]"); await pg.wait_for_timeout(200)
        viewed = await pg.evaluate("state.choice.morning || ''"); await pg.click("#sheetBack"); await pg.wait_for_selector("#sheet .leaflet-container")
        check("동선지도", "주변 핀(도서관)을 열어 보기만 해서는 일정이 바뀌지 않음, 돌아오면 같은 날짜·시간대 지도", viewed == "" and await pg.evaluate("document.querySelector('.daymap').dataset.sid") == "d2am")
        await pg.click("#sheet .map-choice button[data-act=choose]"); await pg.click("#sheet button[data-act=choose][data-id='morning:library']"); await pg.wait_for_timeout(200); await pg.click("#sheetBack"); await pg.wait_for_selector("#sheet .leaflet-container"); await pg.wait_for_timeout(200)
        lib = await pg.evaluate("[[...document.querySelectorAll('.maplist .maprow.route')].map(r => r.dataset.id), [...document.querySelectorAll('.maplist .maprow.near')].map(r => r.dataset.id)]")
        check("동선지도", "오전 장소를 명시적으로 고르면 더 숍스 → 도서관 → 엠부, 주변 핀에서 빠짐", lib[0] == ["merlion", "mbsShoppes", "library", "embu"] and "library" not in lib[1], lib)
        await pg.click("#sheet .map-choice button[data-act=choose]"); await pg.click("#sheet button[data-act=choose][data-id='morning:']"); await pg.wait_for_timeout(200); await pg.click("#sheetBack"); await pg.wait_for_selector("#sheet .leaflet-container")
        lib2 = await pg.evaluate("[[...document.querySelectorAll('.maplist .maprow.route')].map(r => r.dataset.id), [...document.querySelectorAll('.maplist .maprow.near')].map(r => r.dataset.id).includes('library')]")
        check("동선지도", "선택 취소하면 원래 핀으로 돌아감", lib2 == [["merlion", "mbsShoppes", "embu"], True], lib2)
        await pg.click("#sheet .maprow[data-id='mbsShoppes']"); sel = await pg.evaluate("[...document.querySelectorAll('#mapSel a')].map(a => a.href)")
        check("동선지도", "핀·목록 → 이름·설명·‘장소 보기’·‘길찾기’(구글 지도 목적지, 인터넷 필요 안내)", any("destination=The+Shoppes" in u or "destination=The%20Shoppes" in u for u in sel) and await pg.evaluate("document.querySelector('#mapSel').innerText.includes('인터넷')"), sel)
        hh = await home_btn(pg)
        check("동선지도", "지도 화면에서도 하단 홈 한 번으로 홈", home_good(hh), hh)
        await ctx.close()

        # ═══ 7. 숙소 → 푸난몰 안내 · 무지개 경찰서 ═══
        ctx, pg = await page_at()
        await pg.click(".hotel-guide"); await pg.wait_for_timeout(200)
        f = await pg.evaluate("""() => { const items = [...document.querySelectorAll('#sheet .funan-item')]; const m = id => { const li = items.find(x => x.querySelector(`button[data-id='${id}']`)); const a = li && [...li.querySelectorAll('a')].find(a => a.textContent.includes('지도')); return a ? a.href : ''; };
          return { yakun: m('yakun'), fair: m('fairFunan'), bakery: m('bakery'), lead: document.querySelector('#sheet .lead').textContent, walk: ([...document.querySelectorAll('#sheet a')].find(a => a.textContent.includes('숙소에서 걸어가기'))||{}).href || '',
            photos: [...document.querySelectorAll('#sheet .fi-head img')].map(i => [i.getAttribute('src'), i.naturalWidth > 0]), online: [...document.querySelectorAll('#sheet a')].filter(a => a.textContent.includes('인터넷 필요')).length }; }""")
        check("푸난몰", "숙소 카드 → 푸난몰 안내: 로비 4층·야쿤 B2·페어프라이스 B1 문구", f["lead"] == "숙소 로비는 4층이에요. 아침은 지하 2층 야쿤, 장보기는 지하 1층 페어프라이스가 편해요.", f["lead"])
        check("푸난몰", "지도 버튼: 야쿤 푸난·페어프라이스 푸난 B1-10·티옹바루는 래플스 시티", "Funan" in q(f["yakun"])["query"] and "FairPrice Finest, Funan" in q(f["fair"])["query"] and "#B1-10" in q(f["fair"])["query"] and "Raffles City" in q(f["bakery"])["query"], (f["yakun"], f["fair"], f["bakery"]))
        check("푸난몰", "어번 팜·옥상 전망 사진은 앱 파일(오프라인), 그린 컬렉티브·잔디정원 사진은 ‘인터넷 필요’ 링크", any("funan-urban-farm.webp" in p and ok for p, ok in f["photos"]) and any("funan-rooftop-view.webp" in p and ok for p, ok in f["photos"]) and f["online"] >= 2, f["photos"])
        wq = q(f["walk"])
        check("푸난몰", "숙소 근처 가볼 곳 → 무지개 경찰서: 숙소에서 걸어가기(출발 리프 푸난·도착 140 Hill Street)", wq.get("origin", "").startswith("lyf Funan") and "140 Hill Street" in wq.get("destination", "") and wq.get("travelmode") == "walking", wq)
        await pg.click("#sheet button[data-act=place][data-id='oldHillStreetPolice']"); a = await pg.inner_text("#sheetBody")
        await home_btn(pg); await tab(pg, "places"); await pg.fill("#q", "무지개"); await pg.click(".card[data-id='oldHillStreetPolice']"); b = await pg.inner_text("#sheetBody")
        ph = await pg.evaluate("[document.querySelector('#sheet .detail-photo img').getAttribute('src'), [...document.querySelectorAll('#sheet .album .thumb img')].map(i => i.getAttribute('src'))]")
        check("푸난몰", "장소 탭 검색 ‘무지개’와 숙소 안내가 같은 경찰서 상세(낮 대표·밤 추가 사진·이야기)", a == b and "140 Hill Street, Singapore 179369" in a and "927" in a and ph[0].endswith("old-hill-police-day.webp") and any(x.endswith("old-hill-police-night.webp") for x in ph[1]), ph)
        await ctx.close()

        # ═══ 8. 마사지 ═══
        ctx, pg = await page_at(); await pg.evaluate("openPlace('massage')")
        lead = await pg.inner_text("#sheetBody"); n = await pg.evaluate("document.querySelectorAll('#sheet .branch').length")
        foot = {}
        for sid in ("spaClarke", "spaChijmes", "spaMarina", "spaJewel"):
            await pg.click(f"#sheet .branch[data-id='{sid}']"); await pg.wait_for_timeout(150)
            foot[sid] = await pg.evaluate("""() => { const c = [...document.querySelectorAll('#sheet .course')].find(x => x.querySelector('summary b').textContent === '발 마사지'); const li = c && [...c.querySelectorAll('.prices li')].find(l => l.querySelector('b').textContent === '60분');
              return [li ? li.querySelector('span').textContent : '', !!document.querySelector('#sheet a[href^="tel:"]'), document.querySelector('#sheetBody').innerText.includes('공식 요금표')]; }""")
            await pg.click("#sheetBack"); await pg.wait_for_timeout(100)
        check("마사지", "첫 안내 ‘클락키·차임스·마리나 스퀘어·주얼 창이의 마사지 코스와 가격을 확인해 보세요.’, 지점 4곳", "클락키·차임스·마리나 스퀘어·주얼 창이의 마사지 코스와 가격을 확인해 보세요." in lead and n == 4 and "어머니" not in lead, n)
        check("마사지", "발 60분: 클락키·차임스 S$74.12, 켄코 S$98.00, 주얼 S$119.90 · 전화·공식 요금표", [foot[k][0] for k in ("spaClarke", "spaChijmes", "spaMarina", "spaJewel")] == ["S$74.12", "S$74.12", "S$98.00", "S$119.90"] and all(v[1] and v[2] for v in foot.values()), foot)
        await ctx.close()

        # ═══ 9. 리버크루즈 사진 ═══
        ctx, pg = await page_at("2027-02-26T18:00:00+08:00")
        async def cruise():
            h = await pg.evaluate("[(document.querySelector('#hero img.hero-img')||{}).getAttribute?.('src') || '', (document.querySelector('#hero .hero-tag')||{}).textContent || '']")
            await pg.evaluate("openEvent('d1-08')"); d = await pg.evaluate("[(document.querySelector('#sheet .detail-photo img')||{}).getAttribute?.('src') || '', [...document.querySelectorAll('#sheet .album .thumb img')].map(i => i.getAttribute('src').split('/').pop())]"); await pg.click("#sheetClose")
            return h, d
        r0 = await cruise()
        await pg.evaluate("openChoose('@cruise')"); await pg.click("#sheet button[data-id='cruise:cruiseWaterB']"); await pg.click("#sheetClose"); r1 = await cruise()
        await pg.evaluate("openChoose('@cruise')"); await pg.click("#sheet button[data-id='cruise:cruiseSRC']"); await pg.click("#sheetClose"); r2 = await cruise()
        await pg.evaluate("openChoose('@cruise')"); await pg.click("#sheet button[data-id='cruise:']"); await pg.click("#sheetClose"); r3 = await cruise()
        check("크루즈 사진", "미선택: 48번 사진에 ‘워터비 선박 예시’", r0[0][0].endswith("waterb-dusk.webp") and r0[0][1] == "워터비 선박 예시", r0)
        check("크루즈 사진", "워터비 선택: 48번이 일정·상세 대표, 49·50번 상세 추가 사진", r1[0][0].endswith("waterb-dusk.webp") and r1[0][1] == "" and r1[1][0].endswith("waterb-dusk.webp") and {"waterb-quay.webp", "waterb-merlion.webp"} <= set(r1[1][1]), r1)
        check("크루즈 사진", "SRC 선택: 워터비 사진 대신 강변 범보트 사진, 미선택으로 되돌리면 예시 표시 복귀", "waterb" not in r2[0][0] and r2[0][0].endswith("cruise.webp") and r3[0] == r0[0], (r2, r3))
        await ctx.close()

        # ═══ 10. 사진 50장 · 숨김 · 크레디트 ═══
        ctx, pg = await page_at()
        ph = await pg.evaluate("""() => { const up = D.fam.filter(r => r.origin === 'upload'); return { n: up.length, hidden: up.filter(r => r.hide).map(r => r.no), shown: up.filter(r => !r.hide).length,
          small: up.filter(r => r.small).length, credits: D.fam.filter(r => r.id.startsWith('px-')).every(r => r.attribution && r.attribution.license && r.attribution.title) }; }""")
        check("사진", "업로드 50장 연결(13번 코피 주문표·34번 트리하우스 미끄럼틀은 화면에 안 냄), 공개 자료 사진은 작가·원제·라이선스·변환 내역", ph["n"] == 50 and ph["hidden"] == [13, 34] and ph["credits"], ph)
        await pg.evaluate("openPlace('siloso')"); sil = await pg.evaluate("[...document.querySelectorAll('#sheet .album .thumb span')].map(s => s.textContent)")
        nxt = await pg.evaluate("document.querySelector('#hero').dataset.next"); await pg.click("#sheetClose")
        check("사진", "센토사 루지 사진은 실로소 상세 앨범에만(일정·다음 일정에 루지 없음)", any("루지" in s for s in sil) and "luge" not in json.dumps(await pg.evaluate("D.plan")) and nxt == "d2-12", sil)
        await pg.evaluate("openPlace('jacob_ballas')"); jb = await pg.evaluate("[document.querySelector('#sheet .detail-photo img').getAttribute('src'), document.querySelector('#sheetBody').innerText.includes('빨간 미끄럼틀')]"); await pg.click("#sheetClose")
        check("사진", "제이컵 발라스는 물놀이터가 대표, 빨간 미끄럼틀 사진은 노출 안 함", jb[0].endswith("jacob-waterplay.webp") and not jb[1], jb)
        await pg.evaluate("openPlace('yutopia')"); yu = await pg.evaluate("[document.querySelector('#sheet .detail-photo img').getAttribute('src'), document.querySelector('#sheet .credit').innerText]"); await pg.click("#sheetClose")
        check("사진", "업로드 사진 크레디트는 ‘가족이 올린 사진’(촬영자·라이선스 추정 없음)", yu[0].endswith("yutopia-front.webp") and "가족이 올린 사진" in yu[1], yu)
        loka = await pg.evaluate("[!!D.places.loka, JSON.stringify(D).includes('로카메이드') ? [...JSON.stringify(D).matchAll(/.{30}로카메이드.{20}/g)].map(m => m[0]).slice(0,3) : []]")
        check("사진", "로카메이드는 장소·일정·검색에서 빠짐(푸난 옛 매장 기록 외)", not loka[0] and not loka[1], loka)
        await ctx.close()

        # ═══ 11. 기기 크기·보기 모드 ═══
        sizes = [("휴대폰 360 세로", 360, 780), ("휴대폰 412 세로", 412, 915), ("태블릿 세로", 820, 1180), ("태블릿 가로", 1180, 820)]
        for label, w, h in sizes:
            for mode in ("basic", "big", "kid"):
                ctx, pg = await page_at(vw=w, vh=h)
                if mode == "big": await pg.click("#bigBtn")
                if mode == "kid": await pg.click("#kidBtn")
                res = {}
                res["홈"] = await pg.evaluate(OVER)
                await tab(pg, "phrases"); res["기초회화"] = await pg.evaluate(OVER)
                await tab(pg, "places"); res["장소"] = await pg.evaluate(OVER)
                await tab(pg, "settings"); res["설정"] = await pg.evaluate(OVER)
                await tab(pg, "home"); await pg.click(".daytabs button[data-id='1']"); await pg.click(".dayhead button[data-act=mapDay]"); await pg.wait_for_selector("#sheet .leaflet-container"); await pg.wait_for_timeout(300)
                res["지도"] = await pg.evaluate(OVER)
                if mode == "basic" or (w == 360 and mode == "big"): await pg.screenshot(path=str(SHOTS / f"map-{w}x{h}-{mode}.png"))
                hb = await home_btn(pg); res["지도→홈"] = home_good(hb)
                bad = {k: v for k, v in res.items() if k != "지도→홈" and (v["over"] > 0 or v["clip"] or v["nav"] or not v["navVisible"])}
                check("기기·보기", f"{label} {w}×{h} · {mode}: 가로 넘침·글자 잘림 없음, 하단 메뉴(기초회화 네 글자 포함) 보임, 지도 열고 홈 복귀", not bad and res["지도→홈"], bad or res["지도→홈"])
                if mode == "basic" and w in (360, 820): await pg.evaluate("scrollTo(0,0)"); await pg.screenshot(path=str(SHOTS / f"home-{w}x{h}.png"))
                await ctx.close()

        # ═══ 12. 비행기 모드 + 기존 바우처·선택값 보존 ═══
        ctx, pg = await page_at("2027-02-27T08:45:00+08:00", offline_ok=True)
        await pg.evaluate("""() => { localStorage.setItem('sgTrip2027.choice', JSON.stringify({dome: 'cloud', park: 'zoo', breakfast: 'komala', cruise: 'cruiseWaterB'})); localStorage.setItem('sgTrip2027.big', 'true');
          localStorage.setItem('sgTrip2027.voucherMemo', JSON.stringify({hotel: '예약번호 메모'})); }""")
        await tab(pg, "settings"); await pg.click(".setwallet"); await pg.click("#sheet .slot[data-id='hotel']")
        await pg.set_input_files("#voucherFile", [str(HERE / "fixtures" / "sample-qr.png")]); await pg.wait_for_function("document.querySelectorAll('#sheet .files li').length===1")
        await home_btn(pg); await tab(pg, "settings")
        await pg.wait_for_function("document.querySelector('#offlineState') && document.querySelector('#offlineState').dataset.state==='ready'", timeout=180000)
        cnt = await pg.inner_text("#offlineCount")
        await ctx.set_offline(True)
        pg2 = await ctx.new_page(); pg2.on("pageerror", lambda e: errors.append(str(e)))
        await pg2.goto(BASE); await pg2.wait_for_selector("#hero"); await pg2.wait_for_timeout(500)
        st = await pg2.evaluate("[document.documentElement.classList.contains('big'), state.choice.breakfast, state.choice.dome, state.choice.park, state.choice.cruise]")
        await pg2.click("#nav button[data-id='phrases']"); await pg2.click(".talk-cats button[data-id='4']"); await pg2.click(".phrase[data-id='sq-stroller']"); en = await pg2.inner_text(".say-en")
        hb = await pg2.evaluate("document.querySelector('#nav button[data-id=home]').click()"); await pg2.wait_for_timeout(300); h1 = await pg2.evaluate(HOME_OK)
        await pg2.click("#nav button[data-id='places']"); await pg2.click(".introcard"); await pg2.wait_for_timeout(400); fl = await pg2.evaluate("(document.querySelector('#sheet .flag img')||{}).naturalWidth || 0")
        await pg2.click("#sheet #nav button[data-id='home']"); await pg2.click(".daytabs button[data-id='2']"); await pg2.click(".dayhead button[data-act=mapDay]")
        await pg2.wait_for_selector("#sheet .leaflet-container", timeout=15000); await pg2.wait_for_timeout(500)
        mp = await pg2.evaluate("[document.querySelectorAll('.leaflet-overlay-pane canvas, .leaflet-overlay-pane svg path').length > 0, document.querySelectorAll('.leaflet-marker-icon .pin').length, document.querySelector('.maplist .maprow.route').innerText.replace(/\\s+/g,' ')]")
        await pg2.screenshot(path=str(SHOTS / "offline-map-d3.png"))
        await pg2.click("#sheet #nav button[data-id='settings']"); await pg2.click(".setwallet"); await pg2.click("#sheet .slot[data-id='hotel']")
        vf = await pg2.evaluate("[document.querySelectorAll('#sheet .files li').length, document.querySelector('#memo').value]")
        await pg2.click("#sheet .files li button[data-act='fileOpen']"); await pg2.wait_for_timeout(300); img = await pg2.evaluate("(document.querySelector('#sheet .viewer img')||{}).naturalWidth || 0")
        h2 = await pg2.evaluate("document.querySelector('#nav button[data-id=home]').click()"); await pg2.wait_for_timeout(300); h2 = await pg2.evaluate(HOME_OK)
        check("비행기 모드", f"온라인 첫 저장({cnt}) 뒤 네트워크 끄고 다시 열기: 큰 글씨·아침 식당·온실·공원·운영사 선택 그대로", st == [True, "komala", "cloud", "zoo", "cruiseWaterB"] and cnt.split(" / ")[0] == cnt.split(" / ")[1], (st, cnt))
        check("비행기 모드", "오프라인 기초회화→기내→유모차 수령 확대 후 하단 홈", en == "Where can we pick up our stroller after landing?" and home_good(h1), (en, h1))
        check("비행기 모드", "오프라인 싱가포르 소개 국기 이미지", fl > 0, fl)
        check("비행기 모드", "오프라인 3일차 동선지도: 바탕·핀·고른 아침 식당(코말라)이 1번", mp[0] and mp[1] >= 6 and mp[2] == "1 코말라 빌라스", mp)
        check("비행기 모드", "갱신 전부터 저장한 예약 파일·메모가 같은 내용으로 열리고, 미리보기에서 하단 홈", vf == [1, "예약번호 메모"] and img == 300 and home_good(h2), (vf, img, h2))
        lio = {}
        for k in ("sri_srinivasa_perumal", "sri_veeramakaliamman", "tan_teng_niah"):
            await pg2.evaluate(f"openPlace('{k}')"); await pg2.wait_for_timeout(400); lio[k] = await pg2.evaluate("(document.querySelector('#sheet .detail-photo img')||{}).naturalWidth || 0"); await pg2.click("#sheetClose")
        await pg2.evaluate("openPlace('mustafa')"); mo = await pg2.evaluate("!!document.querySelector('#sheet .mustafa-shop .floors')"); await pg2.click("#sheetClose")
        await pg2.click(".daytabs button[data-id='2']"); await pg2.click(".dayhead button[data-act=mapDay]"); await pg2.wait_for_selector("#sheet .leaflet-container")
        if (await pg2.evaluate("document.querySelector('.daymap').dataset.sid")) != "d3am": await pg2.click("#sheet button[data-act=mapSlot][data-id='d3am']"); await pg2.wait_for_selector("#sheet .leaflet-container")
        await pg2.wait_for_timeout(400); lipins = await pg2.evaluate("[...document.querySelectorAll('.leaflet-marker-icon')].filter(m => /페루말|비라마칼리암만|탄텡니아/.test(m.title || '')).length"); await pg2.click("#sheetClose")
        check("비행기 모드", "후속01: 오프라인에서 세 장소 실사진·3일차 오전 지도 핀 세 개·무스타파 층별 안내", all(v > 0 for v in lio.values()) and lipins == 3 and mo, (lio, lipins, mo))
        await ctx.close()


        # ═══ 13. 후속 01: 리틀인디아 선택 관광지 · 무스타파 ═══
        LI3 = ["sri_srinivasa_perumal", "sri_veeramakaliamman", "tan_teng_niah"]
        PH = {"sri_srinivasa_perumal": "sri-srinivasa-perumal.webp", "sri_veeramakaliamman": "sri-veeramakaliamman.webp", "tan_teng_niah": "tan-teng-niah.webp"}
        ctx, pg = await page_at("2027-02-28T07:40:00+08:00")
        await pg.click(".daytabs button[data-id='2']"); await pg.wait_for_timeout(200)
        opt = await pg.evaluate("[document.querySelector('#ev-d3-13 .optional small').textContent, [...document.querySelectorAll('#ev-d3-13 .optional button')].map(b => b.dataset.id)]")
        check("후속01 리틀인디아", "3일차 아침 아래 ‘리틀인디아의 다른 선택’에 세 곳이 한 번씩(테카센터는 식당 선택에만)", opt[0] == "리틀인디아의 다른 선택" and opt[1] == LI3, opt)
        before = await pg.evaluate("[document.querySelector('#hero').dataset.next, JSON.stringify(state.choice), JSON.stringify(state.visited), document.querySelector('.daytabs button[aria-pressed=true]').dataset.id]")
        det = {}
        for k in LI3:
            await pg.evaluate("document.querySelector('#ev-d3-13').scrollIntoView({block:'center'})"); y0 = await pg.evaluate("Math.round(scrollY)")
            await pg.click(f"#ev-d3-13 .optional button[data-id='{k}']"); await pg.wait_for_timeout(250)
            det[k] = await pg.evaluate("""() => { const i = document.querySelector('#sheet .detail-photo img'); const t = document.querySelector('#sheetBody').innerText;
              return { src: i.getAttribute('src'), ok: i.naturalWidth > 0, addr: (document.querySelector('#sheet .addr')||{}).textContent || '', dir: !!document.querySelector('#sheet a.btn.primary[href*="google.com/maps/dir"]'),
                order: ['역사', '눈여겨볼 점', '어느 동선에서 들를까요?', '방문할 때'].map(h => t.indexOf(h)), credit: (document.querySelector('#sheet .credit')||{}).innerText || '', visitedBtn: !!document.querySelector('#sheet button[data-act=visited]') }; }""")
            await pg.click("#sheetClose"); await pg.wait_for_timeout(200)
            det[k]["back"] = [await pg.evaluate("Math.round(scrollY)") == y0, await pg.evaluate("document.querySelector('.daytabs button[aria-pressed=true]').dataset.id")]
        ok = all(v["src"].endswith(PH[k]) and v["ok"] and v["addr"] and v["dir"] and v["order"] == sorted(v["order"]) and v["order"][0] >= 0 and "CC BY-SA 4.0" in v["credit"] and "Wikimedia Commons" in v["credit"] and not v["visitedBtn"] and v["back"] == [True, "2"] for k, v in det.items())
        check("후속01 리틀인디아", "세 곳: 실사진·주소·길찾기, 상세는 역사→볼거리→동선→방문 팁, 사진 크레디트(작가·위키미디어 공용·CC BY-SA 4.0), 닫으면 3일차·같은 스크롤", ok, det)
        after = await pg.evaluate("[document.querySelector('#hero').dataset.next, JSON.stringify(state.choice), JSON.stringify(state.visited), document.querySelector('.daytabs button[aria-pressed=true]').dataset.id]")
        check("후속01 리틀인디아", "세 곳을 열어 본 뒤에도 다음 일정·아침 식당·다녀왔어요 상태가 그대로", before == after, (before, after))
        await tab(pg, "places"); found = {}
        for qy in ("페루말", "비라마칼리암만", "탄텡니아", "Tan Teng Niah", "Srinivasa"):
            await pg.fill("#q", qy); found[qy] = await pg.evaluate("[...document.querySelectorAll('#list .card')].map(c => c.dataset.id)")
        await pg.fill("#q", "리틀인디아"); li_all = await pg.evaluate("[...document.querySelectorAll('#list .card')].map(c => c.dataset.id)")
        await pg.click(".card[data-id='sri_veeramakaliamman']"); same = await pg.evaluate("[document.querySelector('#sheet .detail-photo img').getAttribute('src'), document.querySelector('#sheet .when').textContent]"); await pg.click("#sheetClose")
        check("후속01 리틀인디아", "장소 검색(한글·별칭·영문·‘리틀인디아’)으로 각 장소, ‘선택 관광지’ 표시, 같은 상세", found["페루말"][:1] == ["sri_srinivasa_perumal"] and found["비라마칼리암만"][:1] == ["sri_veeramakaliamman"] and found["탄텡니아"][:1] == ["tan_teng_niah"] and found["Tan Teng Niah"][:1] == ["tan_teng_niah"] and set(LI3) <= set(li_all) and same[0].endswith(PH["sri_veeramakaliamman"]) and "선택 관광지" in same[1], (found, li_all, same))
        await tab(pg, "home")
        for bfk, first in (("ananda", "1 아난다 바반"), ("tekka", "1 테카센터 · 1층 호커센터")):
            await pg.evaluate(f"setChoice('breakfast', '{bfk}'); render()"); await pg.click(".daytabs button[data-id='2']"); await pg.click(".dayhead button[data-act=mapDay]"); await pg.wait_for_selector("#sheet .leaflet-container")
            if (await pg.evaluate("document.querySelector('.daymap').dataset.sid")) != "d3am": await pg.click("#sheet button[data-act=mapSlot][data-id='d3am']"); await pg.wait_for_selector("#sheet .leaflet-container")
            await pg.evaluate("ACT.mapFit()"); await pg.wait_for_timeout(300)
            m = await pg.evaluate("""() => ({ route: [...document.querySelectorAll('.maplist .maprow.route')].map(r => r.innerText.replace(/\s+/g, ' ')).slice(0, 2), near: [...document.querySelectorAll('.maplist .maprow.near')].map(r => r.dataset.id),
              inView: ['sri_srinivasa_perumal', 'sri_veeramakaliamman', 'tan_teng_niah'].every(k => dayMap.getBounds().contains([D.route.places[k].lat, D.route.places[k].lon])), lines: document.querySelectorAll('.leaflet-overlay-pane path, .leaflet-overlay-pane canvas').length })""")
            check("후속01 지도", f"3일차 오전 지도({bfk}): 1·2번은 아침 식당·무스타파, 세 곳은 주변 핀이고 기본 범위 안에 보임", m["route"] == [first, "2 무스타파 센터"] and set(LI3) <= set(m["near"]) and m["inView"], m)
            if bfk == "tekka":
                for k in LI3:
                    await pg.click(f"#sheet .maprow[data-id='{k}']"); await pg.click("#mapSel button[data-act=place]"); await pg.wait_for_timeout(250)
                    src = await pg.evaluate("document.querySelector('#sheet .detail-photo img').getAttribute('src')")
                    await pg.click("#sheetBack"); await pg.wait_for_selector("#sheet .leaflet-container"); sid = await pg.evaluate("document.querySelector('.daymap').dataset.sid")
                    check("후속01 지도", f"{k}: 핀 목록 → ‘장소 보기’ 실사진 상세 → 돌아가기 = 3일차 오전 지도", src.endswith(PH[k]) and sid == "d3am", (src, sid))
                pin = await pg.evaluate("(() => { const el = [...document.querySelectorAll('.leaflet-marker-icon')].find(m => (m.title || '').includes('탄텡니아')); if (!el) return 'none'; el.dispatchEvent(new MouseEvent('click', {bubbles: true})); return document.querySelector('#mapSel').innerText.includes('탄텡니아') ? 'ok' : 'nosel'; })()")
                check("후속01 지도", "지도 핀(탄텡니아)을 눌러 같은 장소 선택 상자", pin == "ok", pin)
            await pg.click("#sheetClose")
        other = await pg.evaluate("['d3pm', 'd2am', 'd2pm', 'd1pm'].map(s => D.route.sections.find(x => x.id === s)).some(s => [...s.near, ...s.extra, ...s.route].some(k => ['sri_srinivasa_perumal', 'sri_veeramakaliamman', 'tan_teng_niah'].includes(k)))")
        check("후속01 지도", "세 곳은 다른 날짜·오후 지도에 나오지 않고, 순서선·식당 선택 목록에도 없음", not other and await pg.evaluate("!D.choices['@breakfast'].options.some(k => k.startsWith('sri') || k === 'tan_teng_niah')"))
        await pg.evaluate("setChoice('breakfast', '')")
        await pg.click(".daytabs button[data-id='2']"); await pg.click(".stop[data-id='d3-14']"); await pg.wait_for_timeout(250)
        mu = await pg.evaluate("""() => { const t = document.querySelector('#sheetBody').innerText, sec = document.querySelector('#sheet .mustafa-shop');
          return { titles: (t.match(/무스타파에서 고를 선물/g) || []).length, intro: sec.querySelector('.opinion').innerText, first: [...sec.querySelectorAll(':scope > .gifts li b')].map(b => b.textContent),
            more: sec.querySelectorAll('.more-gifts li').length, floors: [...sec.querySelectorAll('.floors th')].map(x => x.textContent), key: [...sec.querySelectorAll('.floors tr.key th')].map(x => x.textContent),
            asof: !!sec.querySelector('.asof') && sec.innerText.includes('11A'), srcs: sec.querySelectorAll('.srclist li b').length, price: /S\$|\d+\s?달러|원\b/.test(sec.innerText), floorHead: sec.innerText.includes('[방문자 의견] 2026년 방문 후기 기준'),
            official: t.includes('24시간'), cafe: t.includes('무스타파 카페') }; }""")
        check("후속01 무스타파", "선물: 첫 화면 [방문자 의견] 2층·1층 안내, 카야잼·해피히포·칠리크랩 소스 기본 + 6가지 펼쳐보기(9종), 제목 한 번", mu["titles"] == 1 and "2층부터" in mu["intro"] and mu["first"] == ["작은 카야잼", "킨더 해피히포", "프리마 테이스트 칠리크랩 소스"] and mu["more"] == 6, mu)
        check("후속01 무스타파", "층별 6행(B2~L4, 1·2층 강조)·‘2026년 방문 후기 기준’·구역 번호에 ‘방문 당시 정보’·후기 4건, 가격 표시 없음, 공식 24시간 안내 유지", mu["floors"] == ["B2", "B1", "L1", "L2", "L3", "L4"] and mu["key"] == ["L1", "L2"] and mu["floorHead"] and mu["asof"] and mu["srcs"] == 4 and not mu["price"] and mu["official"], mu)
        await pg.click("#sheetClose"); await ctx.close()
        for label, w, h, big in (("휴대폰 360 큰 글씨", 360, 780, True), ("태블릿 세로", 820, 1180, False), ("태블릿 가로 큰 글씨", 1180, 820, True)):
            ctx, pg = await page_at(vw=w, vh=h)
            if big: await pg.click("#bigBtn")
            res = {}
            for k in LI3 + ["mustafa"]:
                await pg.evaluate(f"openPlace('{k}')"); await pg.wait_for_timeout(200); res[k] = await pg.evaluate(OVER)
                if k in ("tan_teng_niah", "mustafa") and w == 360: await pg.screenshot(path=str(SHOTS / f"f01-{k}-360big.png"), full_page=False)
                await pg.click("#sheetClose")
            bad = {k: v for k, v in res.items() if v["over"] > 0 or v["clip"] or v["nav"] or not v["navVisible"]}
            check("후속01 화면", f"{label} {w}×{h}: 세 장소·무스타파 상세 잘림·넘침 없음, 하단 메뉴 보임", not bad, bad)
            await ctx.close()
        check("기본", "브라우저 콘솔 오류 없음", not errors, errors[:5])
        await browser.close()
    bad = [r for r in results if not r[2]]
    (SHOTS / "results-v3.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{len(results) - len(bad)} / {len(results)} 통과" + ("" if not bad else " · 실패 " + str(len(bad))))
    sys.exit(1 if bad else 0)
asyncio.run(main())
