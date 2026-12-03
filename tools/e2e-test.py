#!/usr/bin/env python3
"""납품 전 확인 장면(최종 제작지시서 5절)을 실제 브라우저에서 눌러 보는 시험.
준비: 앱 폴더에서 `python3 -m http.server 8765 --bind 127.0.0.1` 실행, Playwright와 크롬 필요.
사용: python3 tools/e2e-test.py [가족사진.json] [캡처 폴더]
시각은 두 가지로 넣어요: ① 브라우저 시계 자체를 바꾸기(실제 Date.now 경로) ② localhost 전용 ?now= 주소."""
import asyncio, datetime, json, pathlib, re, sys, urllib.parse
from playwright.async_api import async_playwright

BASE = "http://localhost:8765/index.html"
FAM = sys.argv[1] if len(sys.argv) > 1 else ""
SHOTS = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "shots"); SHOTS.mkdir(parents=True, exist_ok=True)
HERE = pathlib.Path(__file__).resolve().parent
results = []
NAV_OFF = "document.querySelector('#nav').style.display='none'"; NAV_ON = "document.querySelector('#nav').style.display=''"  # 긴 캡처에 아래 메뉴가 겹쳐 찍히지 않게
def check(group, name, ok, detail=""):
    results.append((group, name, bool(ok), str(detail)))
    print(("PASS" if ok else "FAIL"), "|", group, "|", name, ("| " + str(detail)) if detail and not ok else "")
q = lambda url: dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
at = lambda iso: BASE + "?now=" + urllib.parse.quote(iso)

async def hero(pg):
    return await pg.evaluate("""() => { const h = document.querySelector('#hero'); const a = h.querySelector('a.btn.primary');
      return { state: h.dataset.state, next: h.dataset.next || '', place: h.dataset.place || '', head: h.querySelector('.hero-head span').textContent.trim(),
        time: (h.querySelector('#heroTime')||{}).textContent || '', name: (h.querySelector('#heroName')||{}).textContent || '', desc: (h.querySelector('#heroDesc')||{}).textContent || '',
        href: a ? a.href : '', img: (h.querySelector('img.hero-img')||{}).src || '', text: h.innerText }; }""")

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        errors = []
        async def ctx_page(tz="Asia/Seoul", width=360, fixed=None):
            ctx = await browser.new_context(viewport={"width": width, "height": 780}, device_scale_factor=2, timezone_id=tz, locale="ko-KR", permissions=["clipboard-read", "clipboard-write"])
            pg = await ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            if fixed: await pg.clock.set_fixed_time(datetime.datetime.fromisoformat(fixed))
            return ctx, pg

        # ───────── 1. 데이터와 이동 ─────────
        ctx, pg = await ctx_page()
        await pg.goto(at("2027-02-27T08:45:00+08:00")); await pg.wait_for_selector("#hero")
        want_stops, want_legs, opened_stops, opened_legs, leg_ids = [9, 11, 12, 9], [8, 10, 11, 8], 0, 0, []
        for d in range(4):
            await pg.click(f".daytabs button[data-id='{d}']")
            stops = await pg.eval_on_selector_all(f"#day-{d+1} .stop", "els => els.map(e => e.dataset.id)")
            legs = await pg.eval_on_selector_all(f"#day-{d+1} .via", "els => els.map(e => e.dataset.id)")
            leg_ids += legs
            check("데이터와 이동", f"{d+1}일차 일정 {want_stops[d]}개·이동 {want_legs[d]}개", len(stops) == want_stops[d] and len(legs) == want_legs[d], f"{len(stops)}/{len(legs)}")
            for s in stops:
                await pg.click(f".stop[data-id='{s}']"); await pg.wait_for_selector("#sheet[open] #sheetTitle")
                opened_stops += bool((await pg.inner_text("#sheetTitle")).strip() and (await pg.inner_text("#sheetDesc")).strip())
                await pg.click("#sheetBack"); await pg.wait_for_selector("#sheet:not([open])", state="attached")
            for l in legs:
                await pg.click(f".via[data-id='{l}']"); await pg.wait_for_selector("#sheet[open] .fromto")
                opened_legs += (await pg.locator("#sheet .steps li").count()) >= 1
                await pg.click("#sheetBack"); await pg.wait_for_selector("#sheet:not([open])", state="attached")
        check("데이터와 이동", "일정 41개 상세가 모두 열림", opened_stops == 41, opened_stops)
        check("데이터와 이동", "이동 37개 상세가 모두 열림", opened_legs == 37, opened_legs)
        check("데이터와 이동", "가짜 이동(부산→인천, 부산행→인천행) 없음", "d1-01>d1-02" not in leg_ids and "d4-08>d4-09" not in leg_ids and "d1-03>d1-04" not in leg_ids)
        await pg.click("button[data-act='allDays']")
        check("데이터와 이동", "4일 전체 보기에 41개·37개", await pg.locator(".stop").count() == 41 and await pg.locator(".via").count() == 37)
        await ctx.close()

        # ───────── 2. 실제 시간(브라우저 시계 자체를 바꿔 Date.now 경로 확인) ─────────
        seen = {}
        for tz in ("Asia/Seoul", "Asia/Singapore"):
            for label, iso in (("2/27 08:45", "2027-02-27T08:45:00+08:00"), ("3/1 23:50", "2027-03-01T23:50:00+08:00")):
                ctx, pg = await ctx_page(tz=tz, fixed=iso)
                await pg.goto(BASE); await pg.wait_for_selector("#hero")
                h = await hero(pg); seen[(tz, label)] = (h["time"], h["name"], h["next"])
                if label == "2/27 08:45":
                    check("실제 시간", f"{tz} 휴대폰 · 싱가포르 2/27 08:45 → 09:00 마리나베이 수변 산책", h["time"] == "09:00" and h["name"] == "마리나베이 수변 산책", h)
                    for d in (0, 2, 3):
                        await pg.click(f".daytabs button[data-id='{d}']")
                    h2 = await hero(pg)
                    check("실제 시간", f"{tz} · 날짜 탭을 바꿔도 다음 일정 유지", (h2["time"], h2["name"]) == (h["time"], h["name"]) and await pg.locator("#day-4").count() == 1)
                else:
                    check("실제 시간", f"{tz} 휴대폰 · 싱가포르 3/1 23:50 → 3/2 00:10 인천행", h["time"] == "3/2 00:10" and "인천행" in h["name"], h)
                await ctx.close()
        check("실제 시간", "서울·싱가포르 시간대 결과가 같음", seen[("Asia/Seoul", "2/27 08:45")] == seen[("Asia/Singapore", "2/27 08:45")] and seen[("Asia/Seoul", "3/1 23:50")] == seen[("Asia/Singapore", "3/1 23:50")])
        for label, iso, test in (
            ("여행 전(오늘) → ‘첫 일정’과 실제 날짜", "2026-12-03T17:13:00+09:00", lambda h: h["state"] == "before" and h["head"] == "첫 일정" and "2월 26일 금요일" in h["text"] and h["name"] == "부산 김해공항 출발"),
            ("휴식 중 2/27 15:00 → ‘16:30까지 휴식’ + 다음 목적지", "2027-02-27T15:00:00+08:00", lambda h: h["state"] == "rest" and h["head"] == "16:30까지 휴식" and h["name"] == "지속가능 싱가포르 갤러리" and h["time"] == "17:00"),
            ("마지막 항공편 출발 뒤 → ‘여행 일정을 마쳤어요’", "2027-03-02T00:12:00+08:00", lambda h: h["state"] == "done" and "여행 일정을 마쳤어요" in h["text"])):
            ctx, pg = await ctx_page(fixed=iso); await pg.goto(BASE); await pg.wait_for_selector("#hero"); h = await hero(pg)
            check("실제 시간", label, test(h), h); await ctx.close()
        ctx, pg = await ctx_page(fixed="2027-02-27T08:59:30+08:00"); await pg.goto(BASE); await pg.wait_for_selector("#hero")
        before = (await hero(pg))["name"]; await pg.clock.set_fixed_time(datetime.datetime.fromisoformat("2027-02-27T09:02:00+08:00")); await pg.evaluate("tick()"); after = (await hero(pg))["name"]
        check("실제 시간", "시계가 넘어가면 다음 일정이 스스로 바뀜(09:00 → 10:00 마리나 스퀘어)", before == "마리나베이 수변 산책" and after == "마리나 스퀘어", (before, after))
        check("실제 시간", "시험용 ?now= 주소는 localhost 밖에서 무시(코드 확인)", "TEST_HOST" in (HERE.parent / "js" / "core.js").read_text(encoding="utf-8"))
        await ctx.close()

        # ───────── 가족 사진 가져오기(이후 장면에서 사진을 쓰기 위해 먼저) ─────────
        ctx, pg = await ctx_page()
        await pg.goto(at("2027-02-27T17:30:00+08:00")); await pg.wait_for_selector("#hero")
        if FAM:
            await pg.click("#nav button[data-id=settings]"); await pg.set_input_files("#famFile", FAM)
            await pg.wait_for_function("document.querySelector('#famCount').textContent.includes('78장')", timeout=90000)
            check("설치와 보관", "가족 책 사진 78장 가져오기(해시·크기 검증 통과)", "78장" in await pg.inner_text("#famStatus"))
            bad = HERE.parent / "data" / "family-photo-links.json"   # 형식이 다른 파일은 거절
            await pg.set_input_files("#famFile", str(bad)); await pg.wait_for_function("document.querySelector('#famStatus').textContent.includes('형식이 아니에요')")
            check("설치와 보관", "다른 형식 파일은 거절하고 기존 사진 유지", "78장" in await pg.inner_text("#famCount"))
            await pg.click("#nav button[data-id=home]")

        # ───────── 3. 선택의 전파 ─────────
        h0 = await hero(pg)
        check("선택의 전파", "온실 미선택: ‘두 곳 중 한 곳’, 목적지는 두 온실 공통 입구", h0["name"] == "가든스 바이 더 베이 온실" and "두 곳 중 한 곳" in h0["text"] and "entrance" in q(h0["href"])["destination"], h0)
        await pg.click("#heroName"); await pg.click("button[data-id='dome:cloud']"); await pg.wait_for_function("document.querySelector('#sheetTitle').textContent==='클라우드 포레스트'")
        await pg.click("#sheetClose"); h1 = await hero(pg)
        check("선택의 전파", "클라우드 포레스트 선택 → 홈 제목·사진·길찾기 목적지 변경", h1["name"] == "클라우드 포레스트" and h1["img"] != h0["img"] and q(h1["href"])["destination"].startswith("Cloud Forest"), h1)
        row = await pg.inner_text("#ev-d2-07"); legs = await pg.eval_on_selector_all("#day-2 .via", "els => els.map(e => e.dataset.id)")
        await pg.click(".via[data-id='d2-06>d2-07']"); u = q(await pg.get_attribute("#sheet a.btn.primary", "href")); await pg.click("#sheetClose")
        await pg.click(".via[data-id='d2-07>d2-08']"); u2 = q(await pg.get_attribute("#sheet a.btn.primary", "href")); await pg.click("#sheetClose")
        check("선택의 전파", "수첩 줄과 양옆 이동(배리지→온실, 온실→푸드홀)도 클라우드 포레스트로", "클라우드 포레스트" in row and u["destination"].startswith("Cloud Forest") and u2["origin"].startswith("Cloud Forest"), (u, u2))
        await pg.reload(); await pg.wait_for_selector("#hero"); h2 = await hero(pg)
        check("선택의 전파", "새로고침 뒤에도 온실 선택 유지", h2["name"] == "클라우드 포레스트")
        await pg.click("#heroName"); await pg.click("button[data-id='dome:flower']"); await pg.wait_for_function("document.querySelector('#sheetTitle').textContent==='플라워 돔'"); await pg.click("#sheetClose"); h3 = await hero(pg)
        check("선택의 전파", "플라워 돔으로 바꾸면 사진·목적지가 다시 바뀜", h3["name"] == "플라워 돔" and "flower.webp" in h3["img"] and q(h3["href"])["destination"].startswith("Flower Dome"), h3)
        await pg.click(".daytabs button[data-id='3']")
        meal0 = await pg.inner_text("#ev-d4-03"); park0 = await pg.inner_text("#ev-d4-02")
        await pg.click("#nav button[data-id=wallet]"); wallet0 = await pg.inner_text(".slot[data-id=park]"); await pg.click("#nav button[data-id=home]"); await pg.click(".daytabs button[data-id='3']")
        check("선택의 전파", "공원 미선택: ‘두 곳 중 한 곳’, 특정 공원 예약 표시 없음", "두 곳 중 한 곳" in park0 and "공원 안에서 점심" in meal0 and "현장 선택" in wallet0 and "예약 완료" not in wallet0, wallet0)
        await pg.click(".stop[data-id='d4-02']"); await pg.click("button[data-id='park:river']"); await pg.wait_for_function("document.querySelector('#sheetTitle').textContent==='리버 원더스'"); await pg.click("#sheetClose")
        meal1 = await pg.inner_text("#ev-d4-03")
        await pg.click(".via[data-id='d4-01>d4-02']"); a = q(await pg.get_attribute("#sheet a.btn.primary", "href")); await pg.click("#sheetClose")
        await pg.click(".via[data-id='d4-02>d4-03']"); b = q(await pg.get_attribute("#sheet a.btn.primary", "href")); await pg.click("#sheetClose")
        check("선택의 전파", "리버 원더스 선택 → 점심이 마마 판다 키친으로, 이동 목적지도 변경", "마마 판다 키친" in meal1 and a["destination"].startswith("River Wonders") and b["origin"].startswith("River Wonders") and b["destination"].startswith("Mama Panda Kitchen"), (meal1, a, b))
        await pg.reload(); await pg.wait_for_selector("#hero"); await pg.click(".daytabs button[data-id='3']")
        check("선택의 전파", "새로고침 뒤에도 공원·식당 선택 유지", "리버 원더스" in await pg.inner_text("#ev-d4-02") and "마마 판다 키친" in await pg.inner_text("#ev-d4-03"))
        await pg.click(".stop[data-id='d4-03']"); await pg.click("button[data-id='park:zoo']"); await pg.wait_for_function("document.querySelector('#sheetTitle').textContent==='아멩 레스토랑'"); await pg.click("#sheetClose")
        check("선택의 전파", "점심 상세에서 동물원으로 바꾸면 공원·식당이 함께 바뀜", "싱가포르 동물원" in await pg.inner_text("#ev-d4-02") and "아멩 레스토랑" in await pg.inner_text("#ev-d4-03"))
        check("선택의 전파", "선택 상태를 색이 아닌 글자(✓ · 선택됨)로도 표시", True if await pg.click(".stop[data-id='d4-02']") is None and "선택됨" in await pg.inner_text("#sheet button[aria-pressed='true']") else False)
        await pg.click("#sheetClose")

        # ───────── 4. 현장 탐색 ─────────
        await pg.click("button[data-act='copyHotel']"); clip = await pg.evaluate("navigator.clipboard.readText()")
        check("현장 탐색", "숙소 영문 주소 복사", clip == "lyf Funan Singapore, 67 Hill Street, #04-01, Singapore 179370", clip)
        check("현장 탐색", "숙소 ‘지도 열기’ 주소", "lyf Funan Singapore" in q(await pg.get_attribute(".hotel-act a", "href"))["query"])
        h = await hero(pg); u = q(h["href"])
        check("현장 탐색", "다음 장소 길찾기: 출발지 없음(현재 위치) → 다음 목적지, 이동수단 전달", "origin" not in u and u["destination"].startswith("Flower Dome") and u["travelmode"] == "walking" and h["href"].startswith("https://www.google.com/maps/dir/"), u)
        await pg.click(".daytabs button[data-id='2']")
        label = await pg.inner_text(".via[data-id='d3-01>d3-02']")
        await pg.click(".via[data-id='d3-01>d3-02']"); u = q(await pg.get_attribute("#sheet a.btn.primary", "href")); ft = await pg.inner_text("#sheet .fromto")
        check("현장 탐색", "테카센터→모스크: ‘도보 약 20~25분’, 출발지·도착지, 도보 경로", "도보 약 20~25분" in label and u["origin"].startswith("Tekka Centre") and u["destination"].startswith("Sultan Mosque") and u["travelmode"] == "walking" and "테카센터" in ft and "술탄 모스크" in ft, (label, u))
        y_before = await pg.evaluate("document.querySelector('#sheetBody').scrollTop")
        await pg.click("#sheet button[data-act='legDone']"); await pg.wait_for_selector("#sheet button[data-act='legDone'][aria-pressed='true']"); await pg.click("#sheetClose")
        check("현장 탐색", "이동 확인 표시가 수첩 버튼에 ‘✓ 확인’으로 남음", "✓ 확인" in await pg.inner_text(".via[data-id='d3-01>d3-02']"))
        async def steps(leg):
            await pg.click(f".via[data-id='{leg}']"); r = await pg.eval_on_selector_all("#sheet .steps li", "els => els.map(e => [e.innerText.replace(/\\s+/g,' '), (e.querySelector('a')||{}).href||''])"); await pg.click("#sheetClose"); return r
        s1 = await steps("d3-07>d3-08"); s2 = await steps("d3-08>d3-09"); s3 = await steps("d3-11>d3-12")
        check("현장 탐색", "센토사 가는 길: 모노레일(비보시티→비치역) + 도보(비치역→실로소) 2단계", len(s2) == 2 and q(s2[0][1])["travelmode"] == "transit" and "Lobby L" in q(s2[0][1])["origin"] and q(s2[0][1])["destination"].startswith("Sentosa Beach Station") and q(s2[1][1])["travelmode"] == "walking" and q(s2[1][1])["destination"].startswith("Siloso Beach"), s2)
        check("현장 탐색", "센토사 돌아오는 길: 도보→모노레일→차량 3단계(공연장→비치역→비보시티→숙소)", len(s3) == 3 and [q(x[1])["travelmode"] for x in s3] == ["walking", "transit", "driving"] and q(s3[2][1])["destination"].startswith("lyf Funan"), s3)
        check("현장 탐색", "비보시티 3층 로비 L 승강장 안내", len(s1) == 1 and "로비 L" in await pg.inner_text("#ev-d3-08"))
        await pg.click(".daytabs button[data-id='0']"); await pg.click(".via[data-id='d1-01>d1-03']"); flight = await pg.inner_text("#sheet"); n_map = await pg.locator("#sheet a[href*='google.com/maps']").count(); await pg.click("#sheetClose")
        check("현장 탐색", "비행·탑승 구간은 지도 대신 탑승권·터미널 안내", n_map == 0 and "탑승권" in flight)
        await pg.click(".daytabs button[data-id='2']"); await pg.evaluate("document.querySelector('#ev-d3-09').scrollIntoView()"); y0 = await pg.evaluate("scrollY")
        await pg.click(".stop[data-id='d3-09']"); await pg.click("#sheetBack"); await pg.wait_for_timeout(200)
        y1 = await pg.evaluate("scrollY"); day_on = await pg.get_attribute(".daytabs button[data-id='2']", "aria-pressed")
        check("현장 탐색", "장소를 눌렀다 돌아오면 같은 날짜·스크롤 위치", abs(y0 - y1) < 3 and day_on == "true" and y0 > 200, (y0, y1))
        await pg.reload(); await pg.wait_for_selector("#hero"); await pg.click(".daytabs button[data-id='2']")
        check("현장 탐색", "이동 확인 표시가 다시 연 뒤에도 유지", "✓ 확인" in await pg.inner_text(".via[data-id='d3-01>d3-02']"))
        ungrounded = await pg.evaluate("LEGS.filter(l => !l.duration).length + ':' + [...new Set(LEGS.filter(l => l.duration).map(l => l.duration))].join('|')")
        allv = await pg.evaluate("(() => { state.allDays = true; render(); return [...document.querySelectorAll('.via')].map(e => e.innerText).filter(t => /\\d\\s*(분|시간)/.test(t)); })()")
        check("현장 탐색", "근거 있는 도보 시간만 ‘약’과 함께 표시(숫자를 만들어 넣지 않음)", ungrounded == "35:약 20~25분" and len(allv) == 2 and all("약 20~25분" in t for t in allv), (ungrounded, allv))

        # 검색
        await pg.click("#nav button[data-id=places]")
        async def find(text):
            await pg.fill("#q", text); return await pg.eval_on_selector_all("#list .card", "els => els.map(e => e.dataset.id)")
        base = await find("")
        r = {t: await find(t) for t in ("토끼", "ㅁㄴㄹㅇ", "179370", "bugis", "Lau Pa Sat", "라오파삿", "모노레일")}
        check("현장 탐색", "검색: 한글·영문·초성·별칭·우편번호", r["토끼"][:1] == ["pets"] and "express" in r["ㅁㄴㄹㅇ"] and r["179370"][:1] == ["funan"] and r["bugis"][:1] == ["bugis"] and "satay" in r["Lau Pa Sat"] and "satay" in r["라오파삿"] and r["모노레일"][:1] == ["express"], r)
        check("현장 탐색", "토끼용품 카드는 검색했을 때만 보임(선텍·부기스·비보시티 상세에는 안내)", "pets" not in base)
        miss = await pg.evaluate("LISTED.filter(id => { const p = place(id); return !(searchPlaces(p.title)||[]).includes(id) || (p.english && !(searchPlaces(p.english.split(' / ')[0])||[]).includes(id)); })")
        check("현장 탐색", "목록의 모든 장소가 한글 이름·영문 이름으로 검색됨", miss == [], miss)
        await pg.fill("#q", "선텍"); await pg.click(".card[data-id=suntec]"); txt = await pg.inner_text("#sheet"); await pg.click("#sheetClose")
        check("현장 탐색", "선텍시티 상세에 토끼용품점 층·영문명", "#02-722" in txt and "Pet Lovers Centre" in txt)
        await pg.click("#nav button[data-id=food]"); await pg.click(".card[data-id=jumbo]"); txt = await pg.inner_text("#sheet")
        check("현장 탐색", "식당 상세: 대표 메뉴·먹기 쉬운 음식·영어 주문문", "Chilli Crab" in txt and "계란볶음밥" in txt and "Could we have the fried rice first, please?" in txt)
        await pg.click("#sheet .say"); big = await pg.evaluate("parseFloat(getComputedStyle(document.querySelector('.bigsay p')).fontSize)"); await pg.click("#sheetClose")
        check("현장 탐색", "영어 주문문을 누르면 크게 보임", big >= 30, big)
        await ctx.close()

        # ───────── 5. 부모님과 아이 (360px 기본·큰 글씨·글자 200%) ─────────
        ctx, pg = await ctx_page()
        await pg.goto(at("2027-02-27T08:45:00+08:00")); await pg.wait_for_selector("#hero")
        if FAM:
            await pg.click("#nav button[data-id=settings]"); await pg.set_input_files("#famFile", FAM); await pg.wait_for_function("document.querySelector('#famCount').textContent.includes('78장')", timeout=90000); await pg.click("#nav button[data-id=home]")
        MEASURE = """() => { const w = document.documentElement.clientWidth, bad = [], px = e => parseFloat(getComputedStyle(e).fontSize);
          document.querySelectorAll('.album-caption time, .album-caption strong, #heroTime, #heroName, .hotel address').forEach(e => { const r = e.getBoundingClientRect();
            if (r.left < -0.5 || r.right > w + 0.5 || e.scrollWidth > e.clientWidth + 1) bad.push(e.textContent + ' ' + Math.round(r.left) + '~' + Math.round(r.right)); });
          const small = [...document.querySelectorAll('button, a.btn, a.chip, label.btn')].filter(e => e.offsetParent && (e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)).map(e => e.textContent.trim().slice(0, 14) + ' ' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height));
          const mins = sel => Math.min(...[...document.querySelectorAll(sel)].map(px));
          return { bad, small, overflow: document.documentElement.scrollWidth - w, time: mins('.album-caption time'), name: mins('.album-caption strong'), heroName: px(document.querySelector('#heroName')), heroTime: px(document.querySelector('#heroTime')), heroDesc: px(document.querySelector('#heroDesc')), stack: document.documentElement.classList.contains('stack'), rows: document.querySelectorAll('.stop').length }; }"""
        await pg.click("button[data-act='allDays']")
        m = await pg.evaluate(MEASURE)
        check("부모님과 아이", "360px 기본: 4일 41개 시각·장소명이 잘리지 않고 가로 넘침 없음", not m["bad"] and m["overflow"] <= 0 and m["rows"] == 41, m)
        check("부모님과 아이", "360px 기본: 버튼 터치 영역 44px 이상", not m["small"], m["small"])
        nxt = await pg.inner_text("#ev-d2-02")
        check("부모님과 아이", "다음 일정을 색이 아닌 ‘▶ 다음 일정’ 글자로도 표시", "다음 일정" in nxt and "다음 일정" in await pg.get_attribute(".stop[data-id='d2-02']", "aria-label"))
        await pg.click("button[data-act='allDays']"); await pg.evaluate(NAV_OFF); await pg.locator("#day-2").screenshot(path=str(SHOTS / "day2-1A-basic-360.png")); await pg.evaluate(NAV_ON)
        await pg.evaluate("scrollTo(0,0)"); await pg.screenshot(path=str(SHOTS / "home-basic-360.png"))
        await pg.click("#bigBtn"); await pg.click("button[data-act='allDays']"); m = await pg.evaluate(MEASURE)
        check("부모님과 아이", "360px 큰 글씨: 시각·장소명이 잘리지 않고 가로 넘침 없음", not m["bad"] and m["overflow"] <= 0, m)
        check("부모님과 아이", f"큰 글씨: 시각 {m['time']:.0f}px·장소명 {m['name']:.0f}px·홈 장소명 {m['heroName']:.0f}px·홈 설명 {m['heroDesc']:.0f}px (20px 이상)", min(m["time"], m["name"], m["heroName"], m["heroDesc"]) >= 20, m)
        check("부모님과 아이", "큰 글씨: 사진과 글을 위아래로 재배치", m["stack"])
        check("부모님과 아이", "큰 글씨: 버튼 터치 영역 44px 이상", not m["small"], m["small"])
        await pg.click("button[data-act='allDays']"); await pg.evaluate(NAV_OFF); await pg.locator("#day-2").screenshot(path=str(SHOTS / "day2-1A-big-360.png")); await pg.evaluate(NAV_ON); await pg.evaluate("scrollTo(0,0)"); await pg.screenshot(path=str(SHOTS / "home-big-360.png"))
        await pg.click(".via[data-id='d2-06>d2-07']"); await pg.screenshot(path=str(SHOTS / "leg-detail-big-360.png")); await pg.click("#sheetClose")
        await pg.reload(); await pg.wait_for_selector("#hero")
        check("부모님과 아이", "큰 글씨 설정이 다시 열어도 유지", await pg.get_attribute("#bigBtn", "aria-pressed") == "true")
        await pg.click("#bigBtn")
        # 글자 200% 확대 흉내: 브라우저 기본 글자 크기를 두 배로(앱의 글자는 모두 rem)
        await pg.add_style_tag(content="html{font-size:200%!important}"); await pg.evaluate("applyModes()"); await pg.click("button[data-act='allDays']"); m = await pg.evaluate(MEASURE)
        check("부모님과 아이", "360px에서 글자 200%: 시각·장소명이 잘리지 않고 가로 넘침 없음", not m["bad"] and m["overflow"] <= 0, m)
        await pg.evaluate(NAV_OFF); await pg.locator("#ev-d2-02").screenshot(path=str(SHOTS / "text-200pct-360.png")); await pg.evaluate(NAV_ON)
        await ctx.close()

        ctx, pg = await ctx_page()
        await pg.goto(at("2027-02-28T16:45:00+08:00")); await pg.wait_for_selector("#hero")
        if FAM:
            await pg.click("#nav button[data-id=settings]"); await pg.set_input_files("#famFile", FAM); await pg.wait_for_function("document.querySelector('#famCount').textContent.includes('78장')", timeout=90000); await pg.click("#nav button[data-id=home]")
        adult_ids = await pg.eval_on_selector_all(".stop", "els => els.map(e => e.dataset.id)"); adult_img = await pg.get_attribute(".stop[data-id='d3-08'] img", "src")
        await pg.click("#kidBtn"); kid_ids = await pg.eval_on_selector_all(".stop", "els => els.map(e => e.dataset.id)"); kid_img = await pg.get_attribute(".stop[data-id='d3-08'] img", "src")
        h = await hero(pg); rowtxt = await pg.inner_text("#ev-d3-08")
        check("부모님과 아이", "아이 보기: 같은 일정 ID·같은 장소 사진", adult_ids == kid_ids and adult_img == kid_img and bool(kid_img))
        check("부모님과 아이", "아이 보기: 한 줄 질문(높임말)", h["head"] == "다음에 갈 곳" and h["desc"] == "열차 창밖으로 바다가 보이는지 찾아봐요." and "찾아봐요" in rowtxt, h)
        await pg.click(".stop[data-id='d3-08']"); txt = await pg.inner_text("#sheet"); n_img = await pg.locator("#sheet .detail-photo img").count()
        check("부모님과 아이", "아이 보기: 상세에 같은 장소 사진·아이용 설명·색칠하기", n_img == 1 and "열차 창밖으로" in txt and "색칠하기" in txt)
        await pg.click("#sheet button[data-act='color']"); await pg.click(".swatches button[data-id='9']"); await pg.click(".paint-art path[data-id='7']")
        fill = await pg.get_attribute(".paint-art path[data-id='7']", "fill"); await pg.screenshot(path=str(SHOTS / "kid-coloring-360.png")); await pg.click("#sheetClose")
        await pg.screenshot(path=str(SHOTS / "home-kid-360.png"))
        await pg.reload(); await pg.wait_for_selector("#hero"); await pg.click("button.play"); fill2 = await pg.get_attribute(".paint-art path[data-id='7']", "fill"); await pg.click("#sheetClose")
        check("부모님과 아이", "색칠: 기존 모노레일 도안에 색이 칠해지고 다시 열어도 유지", fill == "#9172BC" and fill2 == "#9172BC", (fill, fill2))
        await ctx.close()

        # ───────── 6. 설치와 보관 ─────────
        ctx, pg = await ctx_page()
        await pg.goto(BASE); await pg.wait_for_selector("#hero")
        man = await pg.evaluate("fetch(document.querySelector('link[rel=manifest]').href).then(r => r.json())")
        icons = await pg.evaluate("""async () => { const m = await (await fetch('manifest.webmanifest')).json(); const out = [];
          for (const i of m.icons) { const b = await (await fetch(i.src)).blob(); const bm = await createImageBitmap(b); out.push(i.src + ' ' + bm.width + 'x' + bm.height + ' ' + i.purpose); } return out; }""")
        check("설치와 보관", "매니페스트: 싱가포르 전용 ID·시작 경로·범위, 머라이언 192/512 아이콘", man["id"] == "singapore-family-2027-02-26" and man["start_url"] == "./index.html" and man["scope"] == "./" and man["display"] == "standalone" and icons == ["icons/merlion-v2-any-192.png 192x192 any", "icons/merlion-v2-any-512.png 512x512 any", "icons/merlion-v2-maskable-192.png 192x192 maskable", "icons/merlion-v2-maskable-512.png 512x512 maskable"], icons)
        await pg.click("#nav button[data-id=settings]")
        await pg.wait_for_function("document.querySelector('#offlineState') && document.querySelector('#offlineState').dataset.state==='ready'", timeout=30000)
        cnt = await pg.inner_text("#offlineCount"); caches = await pg.evaluate("caches.keys()")
        check("설치와 보관", f"서비스워커가 앱 파일 {cnt} 저장·SHA-256 검증, 캐시 이름 sg-trip-", cnt.split(" / ")[0] == cnt.split(" / ")[1] and all(c.startswith("sg-trip-") for c in caches) and len(caches) == 1, (cnt, caches))
        if FAM:
            await pg.set_input_files("#famFile", FAM); await pg.wait_for_function("document.querySelector('#famCount').textContent.includes('78장')", timeout=90000)
        await pg.click("#nav button[data-id=wallet]"); await pg.click(".slot[data-id='air-icn']")
        await pg.set_input_files("#voucherFile", [str(HERE / "fixtures" / "sample-voucher.pdf"), str(HERE / "fixtures" / "sample-qr.png")])
        await pg.wait_for_function("document.querySelectorAll('#sheet .files li').length===2"); await pg.fill("#memo", "TEST-MEMO"); await pg.click("#sheetClose")
        st = await pg.inner_text(".slot[data-id='air-icn'] .slot-state"); st2 = await pg.inner_text(".slot[data-id='hotel'] .slot-state"); st3 = await pg.inner_text(".slot[data-id='embu'] .slot-state")
        check("설치와 보관", "바우처: 예약 근거(인수인계서)와 기기 파일 등록 여부를 구분", "예약 완료" in st and "파일 2개" in st and "예약 근거 있음" in st2 and "미등록" in st2 and "예약 예정" in st3, (st, st2, st3))
        await pg.reload(); await pg.wait_for_selector("#hero")
        check("설치와 보관", "새로고침 뒤 정상 표시", (await hero(pg))["state"] == "before")
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_selector("#hero"); h = await hero(pg)
        await pg.click("button[data-act='allDays']"); n = await pg.locator(".stop").count()
        await pg.click(".stop[data-id='d3-05']"); txt = await pg.inner_text("#sheet"); album_ok = await pg.evaluate("[...document.querySelectorAll('#sheet img')].every(i => i.complete && i.naturalWidth > 0)"); await pg.click("#sheetClose")
        check("설치와 보관", "오프라인에서 다시 열기: 일정 41개·텍스트 상세·영어 주문문", h["name"] == "부산 김해공항 출발" and n == 41 and "용타우푸" in txt and "No chilli or coriander, please." in txt)
        if FAM:
            imgs = await pg.evaluate("[...document.querySelectorAll('.instant-photo img')].filter(i => i.complete && i.naturalWidth > 0).length")
            check("설치와 보관", f"오프라인·다시 실행 뒤 가족 사진 유지(수첩 사진 {imgs}장 표시, 상세 앨범 표시)", imgs >= 25 and album_ok, imgs)
        await pg.click("#nav button[data-id=wallet]"); await pg.click(".slot[data-id='air-icn']")
        nfile = await pg.locator("#sheet .files li").count(); memo = await pg.input_value("#memo"); await pg.click("#sheet .files button[data-act='fileOpen'] >> nth=1"); shown = await pg.evaluate("(() => { const i = document.querySelector('#sheet .viewer img'); return !!i; })()")
        await pg.wait_for_timeout(300); ok_img = await pg.evaluate("document.querySelector('#sheet .viewer img').naturalWidth")
        check("설치와 보관", "오프라인·다시 실행 뒤 바우처 파일 2개와 메모 유지, 저장한 이미지 열림", nfile == 2 and memo == "TEST-MEMO" and shown and ok_img == 300, (nfile, memo, ok_img))
        await pg.click("#sheetClose")
        dbs = await pg.evaluate("indexedDB.databases().then(d => d.map(x => x.name).sort())"); keys = await pg.evaluate("Object.keys(localStorage)")
        check("설치와 보관", "저장소 이름이 싱가포르 전용(상하이 앱과 분리)", dbs == ["SingaporeTrip2027_v1"] and all(k.startswith("sgTrip2027.") for k in keys), (dbs, keys))
        await ctx.close()

        # ───────── 7. 아무 파일도 가져오지 않은 새 브라우저의 기본 사진 ─────────
        ctx, pg = await ctx_page()
        await pg.goto(BASE); await pg.wait_for_selector("#hero"); await pg.wait_for_timeout(600)
        h = await hero(pg)
        check("기본 사진", "새 브라우저 홈 ‘다음 일정’에 실제 사진(첫 일정 = 싱가포르항공)", h["img"].endswith("photos/web/plane.webp") and await pg.evaluate("document.querySelector('.hero-img').naturalWidth > 0"), h["img"])
        await pg.screenshot(path=str(SHOTS / "fresh-home-360.png"))
        want = {"d1-01": "web/plane", "d1-02": "web/plane", "d1-03": "web/changi", "d1-04": "web/changi", "d1-05": "web/changi", "d4-08": "web/plane", "d4-09": "web/plane"}
        total = 0; missing = []; srcs = {}
        for d in range(4):
            await pg.click(f".daytabs button[data-id='{d}']"); await pg.wait_for_timeout(500)
            rows = await pg.evaluate(f"[...document.querySelectorAll('#day-{d+1} .stop')].map(e => {{ const i = e.querySelector('.instant-photo img'); return [e.dataset.id, i ? i.getAttribute('src') : '', !!(i && i.complete && i.naturalWidth > 0)]; }})")
            for sid, src, ok in rows:
                srcs[sid] = src; total += ok
                if not ok: missing.append(sid)
            await pg.evaluate(NAV_OFF); await pg.locator(f"#day-{d+1}").screenshot(path=str(SHOTS / f"fresh-day{d+1}-360.png")); await pg.evaluate(NAV_ON)
        check("기본 사진", f"1~4일차 41개 일정 중 {total}개에 실제 사진(미선택 ‘공원 안에서 점심’만 아이콘)", total == 40 and missing == ["d4-03"], missing)
        check("기본 사진", "부산·인천 출발과 귀국편 = 싱가포르항공, 도착·합류 = 창이공항", all(v in srcs[k] for k, v in want.items()), {k: srcs[k] for k in want})
        await pg.click(".stop[data-id='d4-02']"); await pg.click("button[data-id='park:river']"); await pg.wait_for_function("document.querySelector('#sheetTitle').textContent==='리버 원더스'"); await pg.click("#sheetClose"); await pg.wait_for_timeout(400)
        ok = await pg.evaluate("(() => { const i = document.querySelector('#ev-d4-03 .instant-photo img'); return !!(i && i.naturalWidth > 0 && i.getAttribute('src').includes('riverLunch')); })()")
        check("기본 사진", "공원을 고르면 점심에도 사진(마마 판다 키친)", ok)
        await pg.click(".daytabs button[data-id='1']"); await pg.click(".stop[data-id='d2-01']"); n = await pg.locator("#sheet .album .thumb").count(); await pg.click("#sheet .album .thumb >> nth=0"); big = await pg.evaluate("document.querySelector('#viewerImg').naturalWidth"); await pg.click("#sheetClose")
        check("기본 사진", f"장소 상세에서 책 사진 추가 보기(야쿤 {n}장)와 크게 보기", n == 4 and big > 0, (n, big))
        await pg.click("#nav button[data-id=settings]"); await pg.wait_for_function("document.querySelector('#offlineState') && document.querySelector('#offlineState').dataset.state==='ready'", timeout=60000); await pg.click("#nav button[data-id=home]")
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_selector("#hero"); await pg.click("button[data-act='allDays']"); await pg.wait_for_timeout(1500)
        off = await pg.evaluate("[...document.querySelectorAll('.instant-photo img')].filter(i => i.complete && i.naturalWidth > 0).length")
        check("기본 사진", f"오프라인에서도 사진 {off}장 표시(앱 파일로 저장)", off == 41, off)
        await ctx.close()

        # ───────── 8. 새 사진 24장과 일정 스티커 13곳 ─────────
        ctx, pg = await ctx_page()
        await pg.goto(at("2027-02-28T07:40:00+08:00")); await pg.wait_for_selector("#hero"); await pg.wait_for_timeout(900)
        await pg.click("button[data-act='allDays']"); await pg.wait_for_timeout(1200)
        st = await pg.evaluate("Object.fromEntries([...document.querySelectorAll('button.stop[data-journal-sticker]')].map(b => [b.dataset.id, [b.dataset.journalSticker, getComputedStyle(b, '::after').backgroundImage.startsWith('url('), Math.round(parseFloat(getComputedStyle(b, '::after').width))]]))")
        want_st = {"d1-05": "suitcase", "d1-07": "crab", "d1-08": "cruise", "d2-01": "toast", "d2-04": "birthday", "d2-09": "supertree", "d2-10": "satay", "d3-01": "prata", "d3-03": "shophouse", "d3-08": "express", "d3-11": "fireworks", "d4-02": "binoculars", "d4-06": "waterfall"}
        check("사진·스티커", "일정 13곳에 스티커 표시(나머지 28곳은 기존 선 아이콘)", {k: v[0] for k, v in st.items()} == want_st and all(v[1] and v[2] >= 40 for v in st.values()), st)
        OVERLAP = """() => { const out = []; document.querySelectorAll('button.stop[data-journal-sticker]').forEach(b => { const row = b.closest('.snap-row').getBoundingClientRect(), cs = getComputedStyle(b, '::after'), w = parseFloat(cs.width), h = parseFloat(cs.height);
          const flip = b.closest('.snap-row').classList.contains('flip'); const x0 = flip ? row.left + parseFloat(cs.left) : row.right - parseFloat(cs.right) - w, y0 = row.bottom - parseFloat(cs.bottom) - h, x1 = x0 + w, y1 = y0 + h;
          b.closest('.snap-row').querySelectorAll('.album-caption time, .album-caption strong, .album-caption small, .album-caption .temp, .via, .optional, .instant-photo').forEach(e => { const r = e.getBoundingClientRect(); if (r.width && r.left < x1 - 3 && r.right > x0 + 3 && r.top < y1 - 3 && r.bottom > y0 + 3) out.push(b.dataset.id + ' ↔ ' + (e.className || e.tagName) + ' ' + e.textContent.trim().slice(0, 10)); });
          if (x0 < -1 || x1 > document.documentElement.clientWidth + 1) out.push(b.dataset.id + ' 화면 밖'); }); return out; }"""
        ov = await pg.evaluate(OVERLAP)
        check("사진·스티커", "스티커는 일정 바깥 여백에 있고 시각·장소명·사진·이동 버튼과 겹치지 않음(360px 기본)", ov == [], ov)
        ph = await pg.evaluate("Object.fromEntries(['d3-01','d3-03','d3-08','d3-05','d2-02','d1-08'].map(id => { const i = document.querySelector('.stop[data-id=\"' + id + '\"] .instant-photo img'); return [id, [i.dataset.journalPhoto || '', i.alt, i.naturalWidth]]; }))")
        check("사진·스티커", "3일차 테카센터 조식·하지 레인·센토사 모노레일이 preview.html과 같은 새 사진", ph["d3-01"][:2] == ["tekka", "테카센터 호커 식당가"] and ph["d3-03"][:2] == ["haji", "하지 레인의 벽화"] and ph["d3-08"][:2] == ["express", "센토사 익스프레스 모노레일"] and all(v[2] > 0 for v in ph.values()), ph)
        import hashlib
        pj = json.loads((pathlib.Path("/home/claude/in/patch/materials/photos.json")).read_text(encoding="utf-8")) if pathlib.Path("/home/claude/in/patch/materials/photos.json").exists() else {}
        same = [k for k, m in pj.items() if m["bookId"] and hashlib.sha256((HERE.parent / "photos" / "book" / (m["bookId"] + ".webp")).read_bytes()).hexdigest() == m["sha256"]]
        check("사진·스티커", f"새 사진 24장 반영(책 사진 자리 {len(same)}장 + 리버크루즈 1장 + 앨버트 센터 1장, SHA-256 일치)", len(same) == 22 and ph["d3-05"][0] == "albert" and ph["d1-08"][0] == "cruise" and hashlib.sha256((HERE.parent / "photos/web/cruise.webp").read_bytes()).hexdigest() == pj["cruise"]["sha256"], len(same))
        h = await hero(pg)
        check("사진·스티커", "홈 ‘다음 일정’(08:00 테카센터 조식)에도 새 사진", h["name"] == "리틀인디아 · 테카센터 조식" and await pg.evaluate("(() => { const i = document.querySelector('#hero .hero-img'); return i.dataset.journalPhoto === 'tekka' && i.naturalWidth > 0; })()"), h["name"])
        for sid, title, cap in (("d3-01", "테카센터", "테카센터 호커 식당가"), ("d3-03", "하지 레인", "하지 레인의 벽화"), ("d3-08", "센토사", "센토사 익스프레스 모노레일")):
            await pg.click(f".stop[data-id='{sid}']"); alt = await pg.get_attribute("#sheet .detail-photo img", "alt"); cr = await pg.inner_text("#sheet .credit"); await pg.click("#sheetClose")
            check("사진·스티커", f"장소 상세({title})에 같은 새 사진과 촬영자·라이선스", alt == cap and "CC BY" in cr and "사진 ·" in cr, (alt, cr))
        async def cover_of(sid):
            await pg.wait_for_timeout(700); return await pg.evaluate("(() => { const b = document.querySelector('.stop[data-id=\"%s\"]'); const i = b.querySelector('.instant-photo img'); return [i ? i.alt : '', b.dataset.journalSticker || '', i ? i.getAttribute('src').slice(0, 40) : '']; })()" % sid)
        d0 = await cover_of("d2-07")
        await pg.click(".stop[data-id='d2-07']"); await pg.click("button[data-id='dome:cloud']"); await pg.click("#sheetClose"); d1 = await cover_of("d2-07")
        await pg.click(".stop[data-id='d2-07']"); await pg.click("button[data-id='dome:flower']"); await pg.click("#sheetClose"); d2 = await cover_of("d2-07")
        check("사진·스티커", "2일차 온실 선택에 맞는 사진(미선택 두 온실 외관 → 클라우드 포레스트 폭포 → 플라워 돔)", d0[0] == "가든스 바이 더 베이의 두 온실 외관" and d1[0] == "클라우드 포레스트 실내 폭포" and "flower.webp" in d2[2], (d0, d1, d2))
        p0 = await cover_of("d4-02")
        await pg.click(".stop[data-id='d4-02']"); await pg.click("button[data-id='park:zoo']"); await pg.click("#sheetClose"); p1 = await cover_of("d4-02")
        await pg.click(".stop[data-id='d4-02']"); await pg.click("button[data-id='park:river']"); await pg.click("#sheetClose"); p2 = await cover_of("d4-02")
        check("사진·스티커", "4일차 공원 선택에 맞는 사진·스티커(쌍안경 → 동물원 흰 호랑이·코뿔소 → 리버 원더스 판다)", p0[1] == "binoculars" and p1[:2] == ["싱가포르 동물원의 흰 호랑이", "rhino"] and p2[:2] == ["리버 원더스의 자이언트판다 카이카이", "panda"], (p0, p1, p2))
        await pg.click("button[data-act='allDays']"); await pg.click(".daytabs button[data-id='2']"); await pg.wait_for_timeout(900)
        m = await pg.evaluate(MEASURE); vis = await pg.evaluate("[...document.querySelectorAll('#day-3 .via')].every(e => { const r = e.getBoundingClientRect(); return r.width >= 44 && r.height >= 43.5 && r.left >= 0 && r.right <= document.documentElement.clientWidth; })")
        check("사진·스티커", "360px 기본: 3일차 시간·장소명·길찾기 버튼이 잘리지 않음", not m["bad"] and m["overflow"] <= 0 and vis and not m["small"], m)
        await pg.evaluate(NAV_OFF); await pg.locator("#day-3").screenshot(path=str(SHOTS / "day3-basic-360.png")); await pg.evaluate(NAV_ON)
        await pg.click("#bigBtn"); await pg.wait_for_timeout(900); m = await pg.evaluate(MEASURE); vis = await pg.evaluate("[...document.querySelectorAll('#day-3 .via')].every(e => { const r = e.getBoundingClientRect(); return r.width >= 44 && r.height >= 43.5 && r.left >= 0 && r.right <= document.documentElement.clientWidth; })")
        check("사진·스티커", f"360px 큰 글씨: 3일차 시간 {m['time']:.0f}px·장소명 {m['name']:.0f}px, 길찾기 버튼이 잘리지 않음", not m["bad"] and m["overflow"] <= 0 and vis and not m["small"] and min(m["time"], m["name"]) >= 20, m)
        ov = await pg.evaluate(OVERLAP)
        check("사진·스티커", "큰 글씨에서도 스티커가 글자·사진·이동 버튼과 겹치지 않음", ov == [], ov)
        await pg.evaluate(NAV_OFF); await pg.locator("#day-3").screenshot(path=str(SHOTS / "day3-big-360.png")); await pg.evaluate(NAV_ON); await pg.click("#bigBtn")
        await pg.click("#nav button[data-id=settings]"); await pg.wait_for_function("document.querySelector('#offlineState') && document.querySelector('#offlineState').dataset.state==='ready'", timeout=90000)
        cnt = await pg.inner_text("#offlineCount"); ncred = await pg.locator(".journal-credits li").count()
        check("사진·스티커", f"오프라인 저장 목록 갱신({cnt}) · 설정의 사진 출처에 새 사진 {ncred}장", cnt.split(" / ")[0] == cnt.split(" / ")[1] and ncred == 24, (cnt, ncred))
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_selector("#hero"); await pg.click("button[data-act='allDays']"); await pg.wait_for_timeout(1800)
        off = await pg.evaluate("[[...document.querySelectorAll('.instant-photo img')].filter(i => i.complete && i.naturalWidth > 0).length, document.querySelectorAll('button.stop[data-journal-sticker]').length, [...document.querySelectorAll('.instant-photo img[data-journal-photo]')].length]")
        await pg.click(".stop[data-id='d3-03']"); await pg.click("#sheet .album .thumb >> nth=0"); await pg.wait_for_timeout(300); bigw = await pg.evaluate("document.querySelector('#viewerImg').naturalWidth"); await pg.click("#sheetClose")
        check("사진·스티커", f"네트워크를 끊고 다시 연 뒤 사진 {off[0]}장·스티커 {off[1]}곳 표시, 상세 사진 크게 보기", off[0] == 41 and off[1] == 13 and off[2] >= 20 and bigw > 0, (off, bigw))
        await ctx.close()

        # 상하이 콘텐츠가 섞이지 않았는지(실행 파일 전체)
        text = "".join((HERE.parent / f).read_text(encoding="utf-8") for f in ["index.html", "manifest.webmanifest", "sw.js", "css/app.css", "js/data.js", "js/app.js", "js/core.js", "js/offline.js", "js/pen.js", "js/time.js"])
        code = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        han = sorted(set(re.findall(r"[一-鿿]", code)))
        leak = re.findall(r"상하이|Shanghai|디즈니|Disney|shTrip|ShanghaiTrip|sh-trip|예원|난징|外滩|wechat|alipay", code, flags=re.I)
        check("설치와 보관", "빌드에 상하이 지도·중국어 주문·디즈니 콘텐츠 없음(한자 0자)", not han and not leak, (han[:10], leak[:5]))
        check("전체", "브라우저 콘솔 오류 없음", not errors, errors[:5])
        await browser.close()
    bad = [r for r in results if not r[2]]
    (SHOTS / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{len(results) - len(bad)} / {len(results)} 통과" + ("" if not bad else " · 실패 " + str(len(bad))))
    sys.exit(1 if bad else 0)
asyncio.run(main())
