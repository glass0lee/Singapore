#!/usr/bin/env python3
"""브라우저 검수 — 2026-12-04 지시서 8절 장면 1~10(2026-12-05 최종 수정에 맞게 고침)과 기존 기본 검증(시간대·바우처·오프라인·버튼·저장소).
준비: 앱 폴더에서 `python3 -m http.server 8765 --bind 127.0.0.1`, Playwright + 크롬.
사용: python3 tools/e2e-test.py [캡처 폴더] [조사표.md(선택: 표 3 대조용)]
시각은 브라우저 시계 자체를 바꿔서 넣어요(실제 Date.now 경로). localhost 전용 ?now= 주소도 한 번 확인해요."""
import asyncio, datetime, json, pathlib, re, sys, urllib.parse
from playwright.async_api import async_playwright

BASE = "http://localhost:8765/index.html"
SHOTS = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "shots"); SHOTS.mkdir(parents=True, exist_ok=True)
RESEARCH_MD = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent
results = []
def check(group, name, ok, detail=""):
    results.append((group, name, bool(ok), str(detail)[:900]))
    print(("PASS" if ok else "FAIL"), "|", group, "|", name, ("| " + str(detail)[:900]) if detail and not ok else "")
q = lambda url: dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
NAV_OFF = "document.querySelector('#nav').style.display='none'"; NAV_ON = "document.querySelector('#nav').style.display=''"
HERO = """() => { const h = document.querySelector('#hero'); const a = h.querySelector('a.btn.primary'); const img = h.querySelector('img.hero-img');
  return { state: h.dataset.state, next: h.dataset.next || '', sub: h.dataset.sub || '', place: h.dataset.place || '', head: h.querySelector('.hero-head span').textContent.trim(),
    time: (h.querySelector('#heroTime')||{}).textContent || '', name: (h.querySelector('#heroName')||{}).textContent || '', desc: (h.querySelector('#heroDesc')||{}).textContent || '',
    href: a ? a.href : '', img: img ? img.getAttribute('src') : '', imgOk: !!(img && img.complete && img.naturalWidth > 0), text: h.innerText,
    marked: [...h.querySelectorAll('.flight-row.on')].map(r => r.dataset.row + ' ' + r.querySelector('.nextflag').textContent.trim()) }; }"""
MEASURE = """() => { const w = document.documentElement.clientWidth, bad = [], px = e => parseFloat(getComputedStyle(e).fontSize);
  document.querySelectorAll('.album-caption time, .album-caption strong, #heroTime, #heroName, .hotel address, .fr-leg span, .fr-team b').forEach(e => { const r = e.getBoundingClientRect();
    if (!r.width) return; if (r.left < -0.5 || r.right > w + 0.5 || e.scrollWidth > e.clientWidth + 1) bad.push(e.textContent.trim().slice(0, 20) + ' ' + Math.round(r.left) + '~' + Math.round(r.right)); });
  const small = [...document.querySelectorAll('button, a.btn, a.chip, a.optlink, label.btn')].filter(e => e.offsetParent && !e.closest('dialog') && (e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)).map(e => e.textContent.trim().slice(0, 14) + ' ' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height));
  const mins = sel => Math.min(...[...document.querySelectorAll(sel)].filter(e => e.getBoundingClientRect().width).map(px));
  return { bad, small, overflow: document.documentElement.scrollWidth - w, time: mins('.album-caption time:not(.when)'), name: mins('.album-caption strong'), fr: mins('.fr-leg'), stack: document.documentElement.classList.contains('stack') }; }"""

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        errors = []
        async def page_at(iso=None, tz="Asia/Seoul", width=360, ctx=None, offline_ok=False):
            ctx = ctx or await browser.new_context(viewport={"width": width, "height": 780}, device_scale_factor=2, timezone_id=tz, locale="ko-KR", permissions=["clipboard-read", "clipboard-write"])
            pg = await ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" and not (offline_ok and "ERR_INTERNET_DISCONNECTED" in m.text) else None)
            if iso: await pg.clock.set_fixed_time(datetime.datetime.fromisoformat(iso))
            await pg.goto(BASE); await pg.wait_for_selector("#hero"); await pg.wait_for_timeout(500)
            return ctx, pg
        hero = lambda pg: pg.evaluate(HERO)
        async def day(pg, d): await pg.click(f".daytabs button[data-id='{d}']"); await pg.wait_for_timeout(250)
        async def choose(pg, key, val):
            await pg.evaluate(f"openChoose('{key}')"); await pg.click(f"#sheet button[data-act='choose'][data-id='{val}']")
            await pg.wait_for_timeout(250); await pg.click("#sheetClose"); await pg.wait_for_timeout(350)
        async def leg_url(pg, leg):
            await pg.click(f".via[data-id='{leg}']"); await pg.wait_for_selector("#sheet[open] .fromto")
            a = await pg.query_selector("#sheet a.btn.primary"); u = await a.get_attribute("href") if a else ""
            steps = await pg.eval_on_selector_all("#sheet .steps li", "els => els.map(e => [e.innerText.replace(/\\s+/g,' '), (e.querySelector('a')||{}).href||''])")
            txt = await pg.inner_text("#sheet .fromto"); await pg.click("#sheetClose"); await pg.wait_for_timeout(150); return u, steps, txt
        row_title = lambda pg, sid: pg.evaluate(f"(document.querySelector('#ev-{sid} .album-caption strong')||{{}}).textContent || ''")

        # ═══ 1. 첫날 항공 ═══
        ctx, pg = await page_at("2027-02-26T08:00:00+09:00")
        h = await hero(pg)
        check("1 첫날 항공", "2/26 한국 08:00: 실시간 카드에 두 팀 한 묶음, 인천팀 08:50 출발이 ‘다가오는 출발’", h["next"] == "d1-air" and h["marked"] == ["icn ▶ 다가오는 출발"] and "부산팀" in h["text"] and "인천팀" in h["text"] and h["time"] == "한국 08:50", h)
        await day(pg, 0)
        card = await pg.evaluate("[...document.querySelectorAll('#day-1 .flight-card')].map(c => [...c.querySelectorAll('.flight-row')].map(r => r.innerText.replace(/\\s+/g,' ')))")
        want = [["부산팀 SQ615 07:45 부산 김해 출발 → 13:35 싱가포르 창이 도착", "인천팀 SQ607", "08:50 인천 출발 → 14:25 싱가포르 창이 도착"]]
        ok = len(card) == 1 and len(card[0]) == 2 and card[0][0].startswith("부산팀 SQ615 07:45 부산 김해 출발 → 13:35 싱가포르 창이 도착") and card[0][1].startswith("인천팀 SQ607") and "08:50 인천 출발 → 14:25 싱가포르 창이 도착" in card[0][1]
        check("1 첫날 항공", "하루 수첩: 항공 카드 1장 · 팀별 2행 · 출도착 네 시각·편명", ok, card)
        dup = await pg.evaluate("[document.querySelectorAll('#day-1 .via').length, [...document.querySelectorAll('#day-1 .via')].filter(v => /비행|합류|탑승/.test(v.innerText)).length, document.querySelectorAll('#day-1 .stop').length]")
        check("1 첫날 항공", "같은 출도착 카드·비행/합류 화살표가 아래에 다시 나오지 않음", dup[1] == 0 and dup[2] == 6, dup)
        await pg.click("button[data-act='allDays']"); await pg.wait_for_timeout(300)
        n = await pg.evaluate("[document.querySelectorAll('.flight-card').length, [...document.querySelectorAll('.flight-card')].map(c => c.querySelectorAll('.flight-row').length)]")
        check("1 첫날 항공", "4일 전체 보기: 가는 날·돌아오는 날 카드 각 1장, 팀별 2행", n == [2, [2, 2]], n)
        await pg.click("button[data-act='allDays']")
        await pg.click(".flight-card .flight-row[data-row='pus'] button[data-act='slot']"); slot = await pg.inner_text("#sheetTitle"); await pg.click("#sheetClose")
        check("1 첫날 항공", "항공 행에서 팀별 바우처(기존 슬롯 air-pus) 열림", "부산 왕복" in slot, slot)
        await pg.clock.set_fixed_time(datetime.datetime.fromisoformat("2027-02-26T14:40:00+08:00")); await pg.evaluate("tick()"); h = await hero(pg)
        check("1 첫날 항공", "두 팀 도착 뒤 다음 일정은 15:10 창이공항 합류", h["next"] == "d1-05" and h["time"] == "15:10" and h["name"] == "창이공항에서 온 가족이 만나요", h)
        await ctx.close()

        # ═══ 2. 마지막 날 자정 ═══
        st = {}
        for tz, iso in (("Asia/Singapore", "2027-03-01T23:50:00+08:00"), ("Asia/Seoul", "2027-03-02T00:50:00+09:00")):
            ctx, pg = await page_at(iso, tz=tz); h = await hero(pg)
            tabs = await pg.evaluate("[document.querySelectorAll('.daytabs button').length, document.querySelector('.daytabs button[aria-pressed=true]').dataset.id, document.querySelectorAll('#day-4 .flight-card').length]")
            st[tz] = (h["next"], h["sub"], h["time"], h["marked"], tabs)
            rows = await pg.evaluate("[...document.querySelectorAll('#hero .flight-row')].map(r => r.innerText.replace(/\\s+/g,' '))")
            check("2 마지막 날 자정", f"{tz} 휴대폰: 인천편 3/2 00:10 출발이 다음, 두 한국 도착 3/2 06:45·07:25", h["sub"] == "icn:dep" and h["time"] == "3/2 00:10" and "3/2(화) 06:45 부산 김해 도착" in rows[0] and "3/2(화) 00:10 싱가포르 창이 출발" in rows[1] and "3/2(화) 07:25 인천 도착" in rows[1], (h, rows))
            check("2 마지막 날 자정", f"{tz}: 4일차 카드가 남고 5일차가 생기지 않음", tabs == [4, "3", 1], tabs)
            await ctx.close()
        check("2 마지막 날 자정", "싱가포르 23:50과 한국 00:50이 같은 상태", st["Asia/Singapore"] == st["Asia/Seoul"], st)
        ctx, pg = await page_at("2027-03-02T07:40:00+09:00"); h = await hero(pg)
        check("2 마지막 날 자정", "두 도착 예정 시각 뒤에도 ‘한국 도착 완료’로 단정하지 않고 예정 시각을 보여 줌", h["state"] == "done" and "도착 완료" not in h["text"] and "06:45" in h["text"] and "07:25" in h["text"], h["text"][:200])
        await ctx.close()

        # ═══ 3. 토요일 오전 ═══
        ctx, pg = await page_at("2027-02-27T08:45:00+08:00"); h = await hero(pg)
        check("3 토요일 오전", "08:45 다음 방문지는 09:00 머라이언 파크, 실제 사진과 가족사진 문구", h["next"] == "d2-12" and h["time"] == "09:00" and h["name"] == "머라이언 파크에서 가족사진" and h["desc"] == "머라이언 앞에서 온 가족이 사진을 찍어요." and h["imgOk"] and "merlion" in h["img"], h)
        await day(pg, 1)
        img = await pg.evaluate("(() => { const i = document.querySelector('#ev-d2-12 .instant-photo img'); return [i && i.naturalWidth > 0, i && i.alt]; })()")
        u0, s0, _ = await leg_url(pg, "d2-01>d2-12"); lab0 = await pg.inner_text(".via[data-id='d2-01>d2-12']")
        u1, s1, t1 = await leg_url(pg, "d2-12>d2-02")
        check("3 토요일 오전", "수첩 머라이언 카드에 실제 사진, 푸난→머라이언 ‘도보 약 25분’", img[0] and "도보 약 25분" in lab0 and q(u0)["destination"] == "Merlion Park, Singapore" and q(u0)["travelmode"] == "walking", (img, lab0, u0))
        qq = q(u1)
        check("3 토요일 오전", "머라이언→더 숍스: 도보, 목적지 마리나 베이 샌즈 쇼핑몰, 임의 경유지 없음", "waypoints" not in qq and qq["destination"].startswith("The Shoppes at Marina Bay Sands") and qq["travelmode"] == "walking" and "더 숍스" in t1, (qq, t1))
        await ctx.close()

        # ═══ 4. 오전 선택(고른 경우에만 엠부 앞에) ═══
        ctx, pg = await page_at("2027-02-27T07:00:00+08:00"); await day(pg, 1)
        rows = await pg.evaluate("[...document.querySelectorAll('#day-2 .stop')].map(b => b.dataset.id)")
        t2 = await row_title(pg, "d2-02"); d0, _, _ = await leg_url(pg, "d2-02>d2-04")
        check("4 오전 선택", "새 설치: 오전 선택 장소가 자동으로 들어가지 않음(머라이언 → 더 숍스 → 엠부, 11개)", "d2-03" not in rows and len(rows) == 11 and t2 == "마리나 베이 샌즈 쇼핑몰 ‘더 숍스’" and q(d0)["origin"].startswith("The Shoppes") and "Mandarin Oriental" in q(d0)["destination"], (rows, t2, q(d0)))
        for opt, title, mapq in (("library", "중앙공공도서관", "Central Public Library"), ("fire", "센트럴 소방서", "Central Fire Station"), ("suntec", "선텍시티", "Suntec City"), ("marinamalls", "마리나 스퀘어", "Marina Square")):
            await choose(pg, "@morning", "morning:" + opt); await day(pg, 1)
            a, _, _ = await leg_url(pg, "d2-02>d2-03"); b, _, _ = await leg_url(pg, "d2-03>d2-04")
            n_direct = await pg.evaluate("document.querySelectorAll(\".via[data-id='d2-02>d2-04']\").length")
            others = [x for x in ("마리나 스퀘어", "중앙공공도서관", "센트럴 소방서", "선텍시티") if x != title and x in await pg.inner_text("#ev-d2-03 .album-caption")]
            check("4 오전 선택", f"{title} 직접 선택: 더 숍스→{title}→엠부, 직행 버튼은 숨김", q(a)["origin"].startswith("The Shoppes") and q(a)["destination"].startswith(mapq) and q(b)["origin"].startswith(mapq) and "Mandarin Oriental" in q(b)["destination"] and not others and n_direct == 0, (q(a), q(b), others, n_direct))
            if opt == "library":
                await pg.click(".stop[data-id='d2-03']"); txt = await pg.inner_text("#sheet"); await pg.click("#sheetClose")
                check("4 오전 선택", "도서관 상세: 100 Victoria Street 지하 1층(B1), 해파리 영상·상어 턱뼈", "Basement 1" in txt and "지하 1층" in txt and "해파리" in txt and "상어 턱뼈" in txt, txt[:300])
        await choose(pg, "@morning", "morning:"); await day(pg, 1)
        rows = await pg.evaluate("[...document.querySelectorAll('#day-2 .stop')].map(b => b.dataset.id)")
        check("4 오전 선택", "선택 취소하면 원래대로(더 숍스 → 엠부 직행)", "d2-03" not in rows and await pg.evaluate("document.querySelectorAll(\".via[data-id='d2-02>d2-04']\").length") == 1, rows)
        homes = await pg.inner_text("#content")
        check("4 오전 선택", "옛 문구(샌즈 쪽으로 건너가지 않아요·주빌리 브리지 경유·09:30~10:00 수변 산책·10:00 마리나 스퀘어) 없음", not any(w in homes for w in ("샌즈 쪽으로 건너가지", "주빌리 브리지 경유", "09:30~10:00", "10:00 마리나")), homes[:200])
        await ctx.close()

        # ═══ 5. 엠부·휴식 ═══
        EMBU = ("엠부 뷔페", "만다린 오리엔탈 호텔 뷔페에서 온 가족이 환갑기념 점심을 함께해요.")
        ctx, pg = await page_at("2027-02-27T11:50:00+08:00"); got = []
        for mode in ("basic", "big", "kid"):
            if mode == "big": await pg.click("#bigBtn")
            if mode == "kid": await pg.click("#bigBtn"); await pg.click("#kidBtn")
            h = await hero(pg); await day(pg, 1); rt = await row_title(pg, "d2-04")
            await pg.click(".stop[data-id='d2-04']"); dt = (await pg.inner_text("#sheetTitle"), await pg.inner_text("#sheetDesc")); await pg.click("#sheetClose")
            got.append((mode, h["name"], h["desc"], rt, dt))
        check("5 엠부·휴식", "일반·큰 글씨·아이 화면의 엠부 제목·문장이 지정 문구와 같음", all(g[1] == EMBU[0] and g[2] == EMBU[1] and g[3] == EMBU[0] and g[4] == EMBU for g in got), got)
        await ctx.close()
        for iso, test, label in (
            ("2027-02-27T15:59:00+08:00", lambda h: h["state"] == "rest" and h["head"] == "16:00까지 휴식" and h["next"] == "d2-06", "토 15:59 → ‘16:00까지 휴식’"),
            ("2027-02-27T16:00:30+08:00", lambda h: h["state"] == "next" and h["next"] == "d2-06" and h["time"] == "16:30" and "차량" in h["text"] and "16:00 숙소 출발" in h["text"], "토 16:00 이후 → 휴식 대신 16:30 갤러리로 차량 이동 안내"),
            ("2027-02-27T16:30:00+08:00", lambda h: h["next"] == "d2-06" and "지금 시작" in h["text"] and "16:30~17:15 관람" in h["text"], "토 16:30 → 갤러리 관람 안내"),
            ("2027-02-28T15:59:00+08:00", lambda h: h["state"] == "rest" and h["head"] == "16:00까지 휴식" and h["next"] == "d3-07", "일 15:59 → ‘16:00까지 휴식’"),
            ("2027-02-28T16:00:00+08:00", lambda h: h["state"] == "next" and h["next"] == "d3-07" and h["time"] == "16:00" and h["name"] == "비보시티로 출발", "일 16:00 → ‘비보시티로 출발’"),
            ("2027-02-28T16:01:00+08:00", lambda h: h["next"] == "d3-08" and h["time"] == "17:10", "일 16:01 → 다음 예정 17:10 모노레일")):
            ctx, pg = await page_at(iso); h = await hero(pg); check("5 엠부·휴식", label, test(h), h); await ctx.close()

        # ═══ 6. 일요일 아침 ═══
        BF = {"ananda": ("아난다 바반 · 95번 지점", "Ananda Bhavan Vegetarian, 95 Syed Alwi Road"), "komala": ("코말라 빌라스", "Komala Vilas, 76 Serangoon Road"),
              "bangalore": ("방갈로르 카페", "Bangalore Cafe, 79 Syed Alwi Road"), "azmi": ("아즈미", "Azmi Restaurant, 168 Serangoon Road"), "tekka": ("테카센터 · 1층 호커센터", "Tekka Centre")}
        async def breakfast_state(pg):
            h = await hero(pg); htag = await pg.evaluate("(document.querySelector('#hero .hero-tag')||{}).textContent || ''"); await day(pg, 2)
            note = await pg.evaluate("((document.querySelector('#ev-d3-13 .instant-note svg')||{}).getAttribute||(()=>'')).call(document.querySelector('#ev-d3-13 .instant-note svg'), 'aria-label') || ''")
            row = await row_title(pg, "d3-13"); first, _, ft = await leg_url(pg, "funan>d3-13"); toM, _, _ = await leg_url(pg, "d3-13>d3-14")
            await pg.wait_for_timeout(400)
            ph = await pg.evaluate("(() => { const b = document.querySelector('#ev-d3-13'); const i = b.querySelector('.instant-photo img'); return [i ? i.getAttribute('src') : 'icon', b.innerText.includes('프라타'), !!(i && i.complete && i.naturalWidth > 0), b.dataset ? (b.querySelector('button.stop') || {}).dataset?.journalSticker || '' : '']; })()")
            await pg.click("button[data-act='allDays']"); await pg.wait_for_timeout(400); allrow = await row_title(pg, "d3-13")
            allph = await pg.evaluate("(() => { const i = document.querySelector('#ev-d3-13 .instant-photo img'); return [i ? i.getAttribute('src') : 'icon', !!(i && i.naturalWidth > 0)]; })()"); await pg.click("button[data-act='allDays']")
            await pg.click(".stop[data-id='d3-13']"); await pg.wait_for_timeout(300); det = (await pg.inner_text("#sheetTitle"), await pg.inner_text("#sheet .choose li.on b"))
            cap = await pg.evaluate("(() => { const i = document.querySelector('#sheet .detail-photo img'); return i ? [i.alt, i.getAttribute('src'), i.naturalWidth > 0, (document.querySelector('#sheet .credit')||{}).innerText || ''] : ['icon', '', false, '']; })()"); await pg.click("#sheetClose")
            return dict(tags=(htag.strip(), note.strip()), hero=(h["name"], q(h["href"]).get("destination", ""), q(h["href"]).get("origin")), heroImg=(h["img"], h["imgOk"]), row=row, all=allrow, allph=allph, first=(q(first).get("origin", ""), q(first).get("destination", ""), ft), toM=(q(toM).get("origin", ""), q(toM).get("destination", "")), photo=ph, det=det, cap=cap)
        ctx, pg = await page_at("2027-02-28T07:40:00+08:00")
        s = await breakfast_state(pg)
        check("6 일요일 아침", "새 기기: 아난다 바반 95번 지점이 기본, 홈 다음 장소와 바로 길찾기", s["hero"][0] == BF["ananda"][0] and s["hero"][1].startswith(BF["ananda"][1]) and s["hero"][2] is None, s)
        for k, (title, mapq) in BF.items():
            await choose(pg, "@breakfast", "breakfast:" + k); s = await breakfast_state(pg)
            ok = (s["hero"][0] == title and s["hero"][1].startswith(mapq) and s["row"] == title and s["all"] == title and s["det"][0] == title and s["det"][1].endswith(title)
                  and s["first"][0].startswith("lyf Funan") and s["first"][1].startswith(mapq) and ("리프 푸난" in s["first"][2] and title in s["first"][2])
                  and s["toM"][0].startswith(mapq) and s["toM"][1].startswith("Mustafa Centre") and (k == "tekka" or (not s["photo"][1] and "테카" not in s["cap"][0])))
            check("6 일요일 아침", f"{title}: 홈·수첩·전체·상세 이름, 숙소→식당·식당→무스타파 길찾기", ok, s)
            want = "photos/book/b53-tekkahall.webp" if k == "tekka" else f"photos/web/bf-{k}.webp"
            pok = (s["heroImg"][0] == want and s["heroImg"][1] and s["photo"][0] == want and s["photo"][2] and s["allph"] == [want, True] and s["cap"][1] == want and s["cap"][2]
                   and ("사진 ·" in s["cap"][3] or k == "tekka") and ("메뉴 예시" in s["cap"][0] or title.split(" ·")[0] in s["cap"][0]) and s["photo"][3] == "prata")
            check("6 일요일 아침", f"{title}: 대표사진이 홈·수첩·전체 보기·상세에서 실제로 열리고 캡션·출처가 맞음, 프라타 스티커 유지", pok, (s["heroImg"], s["photo"], s["allph"], s["cap"]))
            ex = "메뉴 예시" in s["cap"][0]
            old = "예전 모습" in s["cap"][0]
            tok = (s["tags"] == (s["cap"][0], s["cap"][0])) if ex else (s["tags"][0] == (s["cap"][0] if old else "") and "메뉴 예시" not in s["tags"][1] and (not old or "예전" in s["tags"][1]))
            check("6 일요일 아침", f"{title}: 다른 곳 음식 사진이면 홈 사진과 수첩 폴라로이드에 ‘메뉴 예시’, 옛 지점 사진이면 ‘예전 모습’ 표시", tok, (s["cap"][0], s["tags"]))
        await choose(pg, "@breakfast", "breakfast:bangalore"); await pg.reload(); await pg.wait_for_selector("#hero"); h = await hero(pg)
        check("6 일요일 아침", "새로고침 뒤 마지막 선택(방갈로르 카페) 유지", h["name"] == BF["bangalore"][0], h["name"])
        await ctx.close()
        ctx, pg = await page_at("2027-02-28T07:40:00+08:00")
        await pg.evaluate("""() => { localStorage.setItem('sgTrip2027.choice', JSON.stringify({dome: 'cloud', park: 'zoo'})); localStorage.setItem('sgTrip2027.visited', JSON.stringify({'d3-01': true}));
          localStorage.setItem('sgTrip2027.legDone', JSON.stringify({'d3-01>d3-02': true})); localStorage.setItem('sgTrip2027.paint', JSON.stringify({express: {'7': '#9172BC'}})); localStorage.setItem('sgTrip2027.big', 'true'); }""")
        await pg.reload(); await pg.wait_for_selector("#hero"); h = await hero(pg); await day(pg, 2)
        v = await pg.evaluate("[document.querySelector('#ev-d3-13').innerText.includes('다녀왔어요'), document.querySelectorAll('.via.done').length, document.documentElement.classList.contains('big')]")
        await day(pg, 1); dome = await row_title(pg, "d2-07"); await day(pg, 3); park = await row_title(pg, "d4-02")
        check("6 일요일 아침", "업데이트 기기(아침 식당 저장값 없음): 아난다가 기본, 온실·공원·큰 글씨 유지, 테카 방문 체크가 아난다로 옮겨 가지 않음", h["name"] == BF["ananda"][0] and v == [False, 0, True] and dome == "클라우드 포레스트" and park == "싱가포르 동물원", (h["name"], v, dome, park))
        await pg.click("#nav button[data-id=home]"); await day(pg, 2); await pg.click(".stop[data-id='d3-08']")
        await pg.evaluate("state.kid = true; render()"); await pg.evaluate("openColoring('express')"); fill = await pg.get_attribute(".paint-art path[data-id='7']", "fill"); await pg.click("#sheetClose")
        check("6 일요일 아침", "이전 버전의 색칠 데이터 유지", fill == "#9172BC", fill)
        await ctx.close()

        # ═══ 7. 일요일 오전 동선 ═══
        ctx, pg = await page_at("2027-02-28T08:30:00+08:00"); h = await hero(pg)
        seg = await pg.evaluate("[...document.querySelectorAll('#hero .segment li')].map(l => l.innerText.replace(/\\s+/g,' '))")
        check("7 일요일 오전", "08:30 실시간 카드: 10:00 소품 쇼핑 앞에 ‘아침 식사 후 무스타파 → 무스타파 쇼핑 후 술탄 모스크’ 순서와 길찾기", h["next"] == "d3-03" and len(seg) == 2 and "아침 식사 후" in seg[0] and "무스타파" in seg[0] and "무스타파 쇼핑 후" in seg[1] and "술탄 모스크" in seg[1] and "길찾기" in seg[0], seg)
        await pg.clock.set_fixed_time(datetime.datetime.fromisoformat("2027-02-28T10:30:00+08:00")); await pg.evaluate("tick()")
        seg2 = await pg.evaluate("[...document.querySelectorAll('#hero .segment li')].map(l => l.innerText.replace(/\\s+/g,' '))"); h2 = await hero(pg)
        check("7 일요일 오전", "10:30 실시간 카드: 12:00 블랑코 앞, 로카메이드 안내 없음", h2["next"] == "d3-15" and not any("로카" in x for x in seg2), seg2)
        await day(pg, 2)
        order = await pg.evaluate("[...document.querySelectorAll('#day-3 .stop')].map(b => b.dataset.id + ' ' + b.querySelector('time').textContent)")
        check("7 일요일 오전", "수첩 순서: 아침 08:00 → 무스타파(정식 일정) → 모스크 → 하지 레인 10:00 → 블랑코 12:00, 예전 09:15 모스크 없음",
              order[:5] == ["d3-13 08:00", "d3-14 아침 식사 후", "d3-02 무스타파 쇼핑 후", "d3-03 10:00", "d3-15 12:00"] and not any("09:15" in o for o in order), order)
        u1, _, _ = await leg_url(pg, "d3-14>d3-02")
        check("7 일요일 오전", "무스타파→모스크 도보 버튼", q(u1)["origin"].startswith("Mustafa Centre") and q(u1)["destination"].startswith("Sultan Mosque") and q(u1)["travelmode"] == "walking", q(u1))
        opt = await pg.evaluate("({zam: [...document.querySelectorAll('#ev-d3-02 .optional button')].map(b => b.dataset.id), haji: [...document.querySelectorAll('#ev-d3-03 .optional button')].map(b => b.dataset.id + ':' + b.textContent)})")
        check("7 일요일 오전", "잠잠은 모스크 아래, 유토피아·타릭은 하지 레인 아래(로카메이드 삭제)", opt["zam"] == ["zam"] and [x.split(":")[0] for x in opt["haji"]] == ["yutopia", "tarik"], opt)
        maps = []
        for sid in ("yutopia",):
            await pg.click(f"#ev-d3-03 .optional button[data-id='{sid}']"); maps.append(q(await pg.get_attribute("#sheet a.btn.primary", "href"))["destination"]); await pg.click("#sheetClose")
        check("7 일요일 오전", "하지 레인 유토피아는 지점 지도", maps == ["Yutopia, 74 Haji Lane, Singapore"], maps)
        await pg.click("#ev-d3-02 .optional button[data-id='zam']"); home_zam = await pg.inner_text("#sheetBody"); await pg.click("#sheetClose")
        await pg.click("#nav button[data-id=food]"); await pg.fill("#q", "잠잠"); await pg.click(".card[data-id=zam]"); search_zam = await pg.inner_text("#sheetBody"); await pg.click("#sheetClose")
        check("7 일요일 오전", "검색으로 연 잠잠과 홈에서 연 잠잠의 주소·메뉴가 같음", home_zam == search_zam and "697–699 North Bridge Road" in home_zam and "Chicken Murtabak" in home_zam, (len(home_zam), len(search_zam)))
        ram = {}
        for sid in ("arab", "zam", "tarik", "azmi"):
            await pg.evaluate(f"openPlace('{sid}')"); ram[sid] = "라마단" in await pg.inner_text("#sheetBody"); await pg.click("#sheetClose")
        await pg.evaluate("openPlace('blanco')"); bl = await pg.inner_text("#sheetBody"); await pg.click("#sheetClose")
        await pg.evaluate("openPlace('mustafa')"); mu = await pg.inner_text("#sheetBody"); await pg.click("#sheetClose")
        check("7 일요일 오전", "라마단 안내는 모스크·잠잠·타릭·아즈미 상세에만", all(ram.values()) and "라마단" not in bl, ram)
        check("7 일요일 오전", "블랑코 기본 점심(243 Beach Road), 무스타파 백화점·카페·머스타드는 서로 다른 장소", "243 Beach Road" in bl and "145 Syed Alwi Road" in mu and await pg.evaluate("place('mustafa_cafe').title !== place('mustafa').title && place('mustard').map !== place('mustafa').map"))
        await ctx.close()

        # ═══ 8. 오후·마지막 날 선택 ═══
        ctx, pg = await page_at("2027-02-27T17:20:00+08:00")
        for opt, cap, mapq in (("cloud", "클라우드 포레스트", "Cloud Forest"), ("flower", "플라워 돔", "Flower Dome")):
            await choose(pg, "@dome", "dome:" + opt); h = await hero(pg); await day(pg, 1)
            a, _, _ = await leg_url(pg, "d2-06>d2-07"); b, _, _ = await leg_url(pg, "d2-07>d2-08")
            check("8 선택", f"온실 {cap}: 홈 제목·사진·목적지, 수첩 양옆 이동", h["name"] == cap and h["imgOk"] and q(h["href"])["destination"].startswith(mapq) and q(a)["destination"].startswith(mapq) and q(b)["origin"].startswith(mapq), (h["name"], h["img"], q(a), q(b)))
        await ctx.close()
        ctx, pg = await page_at("2027-03-01T09:00:00+08:00")
        for opt, title, lunch, lunchq, pic in (("zoo", "싱가포르 동물원", "아멩 레스토랑", "Ah Meng", "tiger"), ("river", "리버 원더스", "마마 판다 키친", "Mama Panda", "panda")):
            await choose(pg, "@park", "park:" + opt); h = await hero(pg); await day(pg, 3)
            l1, _, _ = await leg_url(pg, "d4-02>d4-03"); lt = await row_title(pg, "d4-03")
            ph = await pg.evaluate("(document.querySelector('#ev-d4-02 .instant-photo img')||{}).getAttribute?.('src') || ''")
            check("8 선택", f"공원 {title}: 관람 카드·점심 {lunch}·지도·사진이 함께 바뀜", h["name"] == title and lt == lunch and q(l1)["destination"].startswith(lunchq) and pic in ph, (h["name"], lt, q(l1), ph))
        await day(pg, 2)
        _, s1, _ = await leg_url(pg, "d3-08>d3-09"); _, s2, _ = await leg_url(pg, "d3-11>d3-12"); lab = await pg.inner_text("#ev-d3-08 .album-caption")
        await pg.click(".via[data-id='d3-07>d3-08']"); n78 = await pg.inner_text("#sheet .lead"); await pg.click("#sheetClose")
        check("8 선택", "센토사 모노레일 왕복 상세(가는 길 2단계·오는 길 3단계), 3층 로비 L·방향 안내", len(s1) == 2 and len(s2) == 3 and all(x[1] for x in s1 + s2) and "로비 L" in lab and "비치역) 방향" in n78 and "비보시티 방향" in (await pg.evaluate("LEG['d3-11>d3-12'].note")), (s1, s2))
        await ctx.close()

        # ═══ 기록 정정: 무스타파·도서관·공원 점심 ═══
        ctx, pg = await page_at("2027-02-28T07:40:00+08:00"); await day(pg, 2); await pg.wait_for_timeout(400)
        mu = await pg.evaluate("(() => { const i = document.querySelector('#ev-d3-14 .instant-photo img'); return i ? [i.getAttribute('src'), i.naturalWidth > 0] : ['icon', false]; })()")
        await pg.evaluate("openPlace('mustafa')"); await pg.wait_for_timeout(300); mud = await pg.evaluate("(() => { const i = document.querySelector('#sheet .detail-photo img'); return i ? [i.getAttribute('src'), i.naturalWidth > 0] : ['icon', false]; })()"); await pg.click("#sheetClose")
        check("기록 정정", "무스타파 센터: 3일차 카드와 장소 상세 모두 photos/web/mustafa.webp 표시", mu == ["photos/web/mustafa.webp", True] and mud == mu, (mu, mud))
        await pg.evaluate("openPlace('library')"); await pg.wait_for_timeout(300); lib = await pg.evaluate("(() => { const i = document.querySelector('#sheet .detail-photo img'); return i ? [i.alt, i.naturalWidth > 0] : ['icon', false]; })()"); await pg.click("#sheetClose")
        check("기록 정정", "중앙공공도서관: 대표사진은 업로드 43번(해양 어린이 서가), 캡션은 배치표대로", lib == ["물고기 장식과 바다 그림으로 꾸민 어린이 서가예요.", True], lib)
        await day(pg, 3); await pg.wait_for_timeout(300)
        lunch = []
        for opt in ("", "park:zoo", "park:river"):
            if opt: await choose(pg, "@park", opt); await day(pg, 3); await pg.wait_for_timeout(500)
            lunch.append(await pg.evaluate("(() => { const b = document.querySelector('#ev-d4-03'); const i = b.querySelector('.instant-photo img'); return [b.querySelector('strong').textContent, i ? i.getAttribute('src') : 'icon', !!(i && i.naturalWidth > 0)]; })()"))
        check("기록 정정", f"공원 점심 세 경우: 선택 전 아이콘 / 동물원 → {lunch[1][0]} 사진 / 리버 원더스 → {lunch[2][0]} 사진", lunch[0][1] == "icon" and lunch[1] == ["아멩 레스토랑", "photos/web/zooLunch.webp", True] and lunch[2] == ["마마 판다 키친", "photos/web/riverLunch.webp", True], lunch)
        await ctx.close()

        # ═══ 9. 출처·선택 안내 ═══
        ctx, pg = await page_at("2027-02-27T07:00:00+08:00")
        audit = await pg.evaluate("""() => { const out = {}, used = new Set(D.plan.flatMap(d => d.stops.map(s => s.place)));
          const resolvable = new Set([...used].flatMap(k => D.choices[k] ? [...(D.choices[k].options || []), ...Object.values(D.choices[k].map || {})] : [k]));
          for (const id of Object.keys(D.research)) {
            const where = resolvable.has(id) ? "홈 일정" : LISTED.includes(id) ? "장소·식당 목록" : Object.values(D.optional).some(o => (o.places||[]).some(x => (Array.isArray(x) ? x[0] : x) === id)) ? "관련 장소" : "";
            openPlace(id); const sec = document.querySelector('#sheet .research[data-research="' + id + '"]');
            const links = sec ? [...sec.querySelectorAll('.srclist a')].map(a => [a.dataset.src, a.href]) : [];
            const want = [...D.research[id].reviews, ...D.research[id].official];
            out[id] = { where, section: !!sec, links: links.length === want.length && links.every(([n, u], i) => n === want[i] && u === D.sources[n].url) };
            closeSheet(); }
          return out; }""")
        bad = {k: v for k, v in audit.items() if not (v["where"] and v["section"] and v["links"])}
        check("9 출처·선택", f"표 1의 {len(audit)}개 ID 모두 적용 위치(홈/목록/관련 장소)가 있고 상세에 조사 자료·출처 링크가 맞게 연결", len(audit) == 57 and not bad, bad)
        if RESEARCH_MD and RESEARCH_MD.exists():
            md = RESEARCH_MD.read_text(encoding="utf-8"); t3 = {}
            for line in md[md.index("## 표3_출처목록"):].split("\n"):
                m = re.match(r"\|\s*([ROL]\d{2})\s*\|.*?\((?:<)?(https?://[^>)\s]+)", line)
                if m: t3[m.group(1)] = m.group(2)
            src = await pg.evaluate("D.sources"); mism = [k for k in t3 if k != "O27" and src.get(k, {}).get("url") != t3[k]]
            check("9 출처·선택", f"R·O·L 번호 {len(t3)}건이 표 3의 실제 URL과 일치(로카메이드 전용 O27은 삭제)", len(t3) == 102 and not mism and "O27" not in src, mism[:5])
        homes = []
        for d in range(4):
            await day(pg, d); homes.append(await pg.inner_text("#content"))
        await pg.click("button[data-act='allDays']"); homes.append(await pg.inner_text("#content"))
        bad = [w for w in ("토끼", "펫", "Pet ", "스파", "덕투어", "축제", "#02-722", "13시쯤") if any(w in t for t in homes)]
        check("9 출처·선택", "홈에 선텍 펫숍·토끼용품·호텔 스파·덕투어·축제·13시 알림이 없음", not bad, bad)
        pets = {}
        for sid in ("pets", "bugis", "vivo", "suntec"):
            await pg.evaluate(f"openPlace('{sid}')"); pets[sid] = await pg.inner_text("#sheetBody"); await pg.click("#sheetClose")
        check("9 출처·선택", "토끼용품은 부기스 #B1-27·비보시티 #03-03 상세에서만, 선텍 연결 제거(선텍 일반 쇼핑은 유지)",
              "#B1-27" in pets["pets"] and "#03-03" in pets["pets"] and "#02-722" not in pets["pets"] and "#B1-27" in pets["bugis"] and "#03-03" in pets["vivo"] and "토끼" not in pets["suntec"] and "쇼핑몰" in pets["suntec"], {k: ("#B1-27" in v, "#03-03" in v, "#02-722" in v) for k, v in pets.items()})
        await pg.evaluate("openPlace('fire')"); fire = await pg.inner_text("#sheetBody"); await pg.click("#sheetClose")
        nxt = (await hero(pg))["next"]
        check("9 출처·선택", "소방서·펫숍·마사지 상세를 열어 보기만 해서는 다음 목적지·선택이 바뀌지 않음", nxt == "d2-01" and await pg.evaluate("!state.choice.morning"), nxt)
        await pg.click("#nav button[data-id=places]"); await pg.fill("#q", "토끼"); hits = await pg.eval_on_selector_all("#list .card", "els => els.map(e => e.dataset.id)")
        check("9 출처·선택", "검색으로 토끼용품·마사지 상세에 접근", hits[:1] == ["pets"])
        await ctx.close()

        # ═══ 10. 모바일·오프라인·업데이트 ═══
        ctx, pg = await page_at("2027-02-26T08:00:00+09:00")
        await pg.click("button[data-act='allDays']")
        m = await pg.evaluate(MEASURE)
        check("10 모바일", "360px 기본: 4일 전체의 항공 두 행·시각·장소명이 잘리지 않음, 가로 넘침 없음", not m["bad"] and m["overflow"] <= 0, m)
        check("10 모바일", "360px 기본: 버튼·길찾기 터치 영역 44px 이상", not m["small"], m["small"])
        await pg.evaluate(NAV_OFF); await pg.screenshot(path=str(SHOTS / "home-basic-360.png")); await pg.evaluate(NAV_ON)
        await pg.click("#bigBtn"); m = await pg.evaluate(MEASURE)
        check("10 모바일", f"큰 글씨: 잘림·넘침 없음, 시각 {m['time']:.0f}px·장소명 {m['name']:.0f}px·항공 행 {m['fr']:.0f}px, 버튼 44px 이상", not m["bad"] and m["overflow"] <= 0 and not m["small"] and min(m["time"], m["name"], m["fr"]) >= 20, m)
        await pg.click("button[data-act='allDays']"); await pg.evaluate("scrollTo(0,0)"); await pg.evaluate(NAV_OFF); await pg.screenshot(path=str(SHOTS / "home-big-360.png"))
        for d in range(4):
            await day(pg, d); await pg.locator(f"#day-{d+1}").screenshot(path=str(SHOTS / f"day{d+1}-big-360.png"))
        await pg.evaluate(NAV_ON); await pg.click("#bigBtn")
        await pg.click("#kidBtn"); await pg.click("button[data-act='allDays']"); m = await pg.evaluate(MEASURE)
        check("10 모바일", "아이 보기: 항공 두 행·버튼이 잘리지 않고 44px 이상", not m["bad"] and m["overflow"] <= 0 and not m["small"], m)
        await pg.click("button[data-act='allDays']"); await pg.click("#kidBtn")
        for d in range(4):
            await day(pg, d); await pg.evaluate(NAV_OFF); await pg.locator(f"#day-{d+1}").screenshot(path=str(SHOTS / f"day{d+1}-basic-360.png")); await pg.evaluate(NAV_ON)
        await pg.evaluate("scrollTo(0,0)"); await pg.screenshot(path=str(SHOTS / "hero-flight-360.png"))
        await pg.click("button[data-act='copyHotel']"); clip = await pg.evaluate("navigator.clipboard.readText()")
        check("10 모바일", "숙소 영문 주소 복사·지도 열기 유지", clip == "lyf Funan Singapore, 67 Hill Street, #04-01, Singapore 179370" and "lyf Funan" in q(await pg.get_attribute(".hotel-act a", "href"))["query"], clip)
        man = await pg.evaluate("fetch('manifest.webmanifest').then(r => r.json())")
        check("10 모바일", "설치 아이콘 머라이언 v2·앱 ID 유지", man["id"] == "singapore-family-2027-02-26" and [i["src"] for i in man["icons"]][:1] == ["icons/merlion-v2-any-192.png"], man["icons"])
        # 기존 바우처를 넣어 두고 오프라인으로 다시 열기
        await pg.click("#nav button[data-id=settings]"); await pg.click(".setwallet"); await pg.click("#sheet .slot[data-id='air-icn']")
        await pg.set_input_files("#voucherFile", [str(HERE / "fixtures" / "sample-voucher.pdf"), str(HERE / "fixtures" / "sample-qr.png")])
        await pg.wait_for_function("document.querySelectorAll('#sheet .files li').length===2"); await pg.fill("#memo", "TEST-MEMO"); await pg.click("#sheetBack")
        st1 = await pg.inner_text("#sheet .slot[data-id='air-icn'] .slot-state"); st2 = await pg.inner_text("#sheet .slot[data-id='hotel'] .slot-state"); await pg.click("#sheet .slot[data-id='cruise']"); st3 = await pg.inner_text("#sheetBody"); await pg.click("#sheetBack")
        check("10 바우처", "항공(인천): 파일 2개 넣은 뒤 ‘예약 근거 있음 · 파일 2개 보관’, 숙소는 ‘예약 근거 있음 · 보관한 파일 없음’", st1 == "예약 근거 있음 · 파일 2개 보관" and st2 == "예약 근거 있음 · 보관한 파일 없음" and "운영사 미정" in st3, (st1, st2))
        VS = lambda sid: pg.inner_text(f".slot[data-id='{sid}'] .slot-state")
        e0 = await VS("embu")
        await pg.click("#sheet .slot[data-id='embu']"); await pg.set_input_files("#voucherFile", [str(HERE / "fixtures" / "sample-qr.png")]); await pg.wait_for_function("document.querySelectorAll('#sheet .files li').length===1"); await pg.click("#sheetBack")
        e1 = await VS("embu")
        await pg.click("#sheet .slot[data-id='embu']"); await pg.click("#sheet button[data-act='fileAsk']"); await pg.click("#sheet button[data-act='fileDelete']"); await pg.wait_for_function("document.querySelectorAll('#sheet .files li').length===0"); await pg.click("#sheetBack")
        e2 = await VS("embu")
        check("10 바우처", f"엠부: 메뉴판 넣기 전 ‘{e0}’ → 넣은 뒤 ‘{e1}’ → 지운 뒤 ‘{e2}’ (예약 상태는 그대로)", e0 == "예약 예정 · 보관한 파일 없음" and e1 == "예약 예정 · 파일 1개 보관" and e2 == e0, (e0, e1, e2))
        c0 = await VS("cruise")
        await pg.click("#sheet .slot[data-id='cruise']"); await pg.set_input_files("#voucherFile", [str(HERE / "fixtures" / "sample-voucher.pdf")]); await pg.wait_for_function("document.querySelectorAll('#sheet .files li').length===1"); await pg.click("#sheetBack")
        c1 = await VS("cruise"); picked = await pg.evaluate("state.choice.cruise || ''")
        check("10 바우처", f"크루즈: 파일을 넣어도 ‘{c1}’, 운영사·선착장 자동 확정 없음", c0 == "현장 선택 · 보관한 파일 없음" and c1 == "현장 선택 · 파일 1개 보관" and picked == "", (c0, c1, picked))
        await pg.click("#sheet .slot[data-id='cruise']"); await pg.click("#sheet button[data-act='fileAsk']"); await pg.click("#sheet button[data-act='fileDelete']"); await pg.wait_for_function("document.querySelectorAll('#sheet .files li').length===0"); await pg.click("#sheetBack")
        check("10 바우처", "목록에 ‘예약 완료’라는 말이 쓰이지 않음", "예약 완료" not in await pg.inner_text("#sheetBody"))
        await pg.click("#nav button[data-id=settings]")
        await pg.wait_for_function("document.querySelector('#offlineState') && document.querySelector('#offlineState').dataset.state==='ready'", timeout=120000)
        cnt = await pg.inner_text("#offlineCount"); caches = await pg.evaluate("caches.keys()")
        check("10 오프라인", f"온라인에서 오프라인 준비 완료({cnt}), 캐시 이름 sg-trip-", cnt.split(" / ")[0] == cnt.split(" / ")[1] and len(caches) == 1 and caches[0].startswith("sg-trip-"), (cnt, caches))
        await ctx.set_offline(True)
        pg2 = await ctx.new_page(); pg2.on("pageerror", lambda e: errors.append(str(e)))
        await pg2.goto(BASE); await pg2.wait_for_selector("#hero"); await pg2.click("button[data-act='allDays']"); await pg2.wait_for_timeout(2500)
        info = await pg2.evaluate("({ stops: document.querySelectorAll('.stop').length, merlion: !!document.querySelector('#ev-d2-12'), imgs: [...document.querySelectorAll('.instant-photo img')].filter(i => i.complete && i.naturalWidth > 0).length, icons: document.querySelectorAll('.instant-photo .nophoto').length, stickers: document.querySelectorAll('button.stop[data-journal-sticker]').length })")
        check("10 오프라인", f"네트워크를 끄고 다시 열기: 새 일정(머라이언 포함, 오전 선택 장소는 고르기 전이라 제외) 37개, 사진 {info['imgs']}장·사진 없는 곳 아이콘 {info['icons']}곳·스티커 {info['stickers']}곳", info["stops"] == 37 and info["merlion"] and info["imgs"] + info["icons"] == 37 and info["stickers"] == 13, info)
        await pg2.evaluate("openChoose('@breakfast')"); await pg2.click("#sheet button[data-id='breakfast:komala']"); await pg2.click("#sheetClose"); await pg2.wait_for_timeout(300)
        t = await pg2.evaluate("document.querySelector('#ev-d3-13 .album-caption strong').textContent")
        await pg2.evaluate("openPlace('waterfront')"); hist = await pg2.inner_text("#sheetBody"); await pg2.click("#sheetClose")
        check("10 오프라인", "오프라인에서 선택 변경(아침 식당 → 코말라)·역사 문답 열림", t == "코말라 빌라스" and "알고 보면 더 재미있어요" in hist and "쌍용건설" in hist, (t, "쌍용건설" in hist))
        await pg2.click("#nav button[data-id=settings]"); await pg2.click(".setwallet"); await pg2.click("#sheet .slot[data-id='air-icn']")
        nfile = await pg2.locator("#sheet .files li").count(); memo = await pg2.input_value("#memo")
        await pg2.click("#sheet .files li:has-text('sample-qr.png') button[data-act='fileOpen']"); await pg2.wait_for_timeout(400); w = await pg2.evaluate("(document.querySelector('#sheet .viewer img')||{}).naturalWidth || 0")
        check("10 오프라인", "오프라인·다시 실행 뒤 기존 바우처 파일 2개·메모·이미지 열림", nfile == 2 and memo == "TEST-MEMO" and w == 300, (nfile, memo, w))
        await pg2.click("#sheetBack"); await pg2.click("#sheetBack"); st_off = await pg2.inner_text(".slot[data-id='air-icn'] .slot-state")
        check("10 오프라인", "다시 연 뒤에도 ‘예약 근거 있음 · 파일 2개 보관’", st_off == "예약 근거 있음 · 파일 2개 보관", st_off)
        await pg2.click("#nav button[data-id=home]"); await day(pg2, 2)
        bf = await pg2.evaluate("(() => { const i = document.querySelector('#ev-d3-13 .instant-photo img'); return i ? [i.getAttribute('src'), i.naturalWidth > 0] : ['icon', false]; })()")
        check("10 오프라인", "오프라인에서 고른 아침 식당(코말라)의 대표사진이 열림", bf == ["photos/web/bf-komala.webp", True], bf)
        await day(pg2, 0)
        await pg2.click(".via[data-id='d1-07>d1-08']"); note = await pg2.inner_text("#sheet"); await pg2.click("#sheetClose")
        check("10 오프라인", "리버크루즈 운영사 미선택: 이동 상세가 선착장 선택을 먼저 열게 함(외부 지도는 온라인 기능)", "운영사와 선착장을 먼저 고르면" in note and "선착장 고르기" in note, note[:200])
        dbs = await pg2.evaluate("indexedDB.databases().then(d => d.map(x => x.name).sort())"); keys = await pg2.evaluate("Object.keys(localStorage)")
        check("10 업데이트", "저장소 이름 유지(바우처 DB·sgTrip2027.* 키), 상하이 앱과 분리", dbs == ["SingaporeTrip2027_v1"] and all(k.startswith("sgTrip2027.") for k in keys), (dbs, keys))
        await ctx.close()

        # ═══ 크루즈 선택 ═══
        ctx, pg = await page_at("2027-02-26T18:00:00+08:00"); h = await hero(pg)
        check("1 첫날 항공", "리버크루즈 홈 제목 ‘클락키 리버크루즈’, 운영사 미선택이면 길찾기 버튼이 선착장 선택을 먼저 엶", h["name"] == "클락키 리버크루즈" and not h["href"] and "선착장 고르기" in h["text"], h)
        urls = {}
        for opt in ("cruiseWaterB", "cruiseSRC"):
            await choose(pg, "@cruise", "cruise:" + opt); urls[opt] = q((await hero(pg))["href"])["destination"]
        check("1 첫날 항공", "워터비 포트캐닝·SRC 클락키 선착장이 서로 다른 핀으로 열림", urls["cruiseWaterB"].startswith("WaterB Fort Canning") and urls["cruiseSRC"].startswith("Singapore River Cruise Clarke Quay") and urls["cruiseWaterB"] != urls["cruiseSRC"], urls)
        await pg.evaluate("openPlace('jumbo')"); j = await pg.inner_text("#sheetBody"); await pg.click("#sheetClose")
        check("1 첫날 항공", "점보 지점은 상세에서 식별(30 Merchant Road), 홈에 간판 확인 지시 없음", "30 Merchant Road" in j and "간판" not in await pg.inner_text("#heroBox"))
        await ctx.close()

        # 시험용 시각 주소(localhost 전용) 한 번
        ctx = await browser.new_context(viewport={"width": 360, "height": 780}); pg = await ctx.new_page()
        await pg.goto(BASE + "?now=" + urllib.parse.quote("2027-02-27T08:45:00+08:00")); await pg.wait_for_selector("#hero"); h = await hero(pg)
        check("기본", "localhost 전용 시험 시각 주소 동작(배포 주소에서는 무시)", h["next"] == "d2-12" and "TEST_HOST" in (ROOT / "js" / "core.js").read_text(encoding="utf-8"))
        await ctx.close()
        text = "".join((ROOT / f).read_text(encoding="utf-8") for f in ["index.html", "manifest.webmanifest", "sw.js", "css/app.css", "js/data.js", "js/app.js", "js/core.js", "js/offline.js", "js/pen.js", "js/time.js"])
        code = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        leak = re.findall(r"Shanghai|디즈니|Disney|shTrip|ShanghaiTrip|sh-trip|wechat|alipay", code, flags=re.I)
        check("기본", "상하이 앱 저장 키·콘텐츠가 섞이지 않음", not leak, leak[:5])
        check("기본", "브라우저 콘솔 오류 없음", not errors, errors[:5])
        await browser.close()
    bad = [r for r in results if not r[2]]
    (SHOTS / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{len(results) - len(bad)} / {len(results)} 통과" + ("" if not bad else " · 실패 " + str(len(bad))))
    sys.exit(1 if bad else 0)
asyncio.run(main())
