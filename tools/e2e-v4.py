#!/usr/bin/env python3
"""브라우저 검수 — 후속 02·03 통합 수정지시서(2026-12-05).
더 숍스·LTA 사진 6장, 무스타파 센터/카페, 장소·식당 목록의 날짜·시간대 정렬, 숙소의 ‘푸난몰 안내 열기’, 사진 26건 정리,
업데이트 전후 선택값 보존과 비행기 모드(서비스워커 캐시)까지 헤드리스 크롬으로 확인해요. 실제 휴대폰·설치본 확인은 아니에요.
준비: 앱 폴더에서 `python3 -m http.server 8765 --bind 127.0.0.1`, Playwright + 크롬.
사용: python3 tools/e2e-v4.py [캡처 폴더] [직전 버전 폴더]
  직전 버전 폴더(예: git worktree add /tmp/sg-prev <직전 커밋>)를 주면 같은 주소(8766)에서 직전 버전 → 이번 버전으로
  갱신하는 검수도 해요. 없으면 그 항목은 ‘건너뜀’으로 적어요."""
import asyncio, datetime, functools, http.server, json, os, pathlib, sys, tempfile, threading, urllib.request
from playwright.async_api import async_playwright

BASE = "http://localhost:8765/index.html"
SHOTS = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "shots-v4"); SHOTS.mkdir(parents=True, exist_ok=True)
PREV = pathlib.Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent
results = []
def check(group, name, ok, detail=""):
    results.append((group, name, bool(ok), str(detail)[:700]))
    print(("PASS" if ok else "FAIL"), "|", group, "|", name, ("| " + str(detail)[:700]) if detail and not ok else "")

SHOPPES = [("u02-shoppes-interior", "shoppes-interior.webp", "유리 지붕"), ("u02-shoppes-sampan", "shoppes-sampan.webp", "삼판 보트"), ("u02-mbs-complex-view", "mbs-complex-view.webp", "단지 외관 참고 이미지")]
LTA = [("u02-lta-bus", "lta-bus.webp", "초록색 버스"), ("u02-lta-rail", "lta-rail.webp", "철도 차량"), ("u02-lta-transport-planner", "lta-transport-planner.webp", "Transport Planner")]
ALBUMS = {  # 지시서 ‘대표 사진과 상세 앨범 순서’ 표
    "trapizza": ["fp-trapizza-front", "fp-trapizza-pizza"],
    "blanco": ["fp-blanco-prawn-mee", "fp-blanco-front", "fp-blanco-order"],
    "gifts": ["fp-kaya", "fp-twg", "fp-owl", "fp-chilli-crab-sauce", "fp-irvins", "fp-bengawan-display", "b24-bacha", "b09-mug", "b10-candy"],
    "library": ["fp-library-marine", "fp-library-coral", "px-library-alcove", "px-library-building"],
    "supertree": ["fp-supertree-show", "b35-supertreeday"],
    "wings": ["fp-wings-lasers", "fp-wings-bird", "b59-firework"],
    "yakun": ["fp-yakun-toast", "fp-yakun-breakfast", "fp-yakun-sign", "fp-kaya", "b21-kopi"],
    "haji": ["fp-haji-shophouses", "fp-haji-colour", "b48-haji"],
    "merlion": ["fp-merlion-photo-pose", "fp-merlion-bay", "fp-merlion-night"],
    "mbsShoppes": [x[0] for x in SHOPPES], "lta": [x[0] for x in LTA],
}
REMOVED = ["b60-trapizzafront", "b60-trapizza", "b49-blancosign", "b49-blanco", "b22-yakunstore", "b46-kayatoast", "b24-kaya", "b24-twg", "b24-owl", "b24-crabpaste",
           "b24-irvins", "b24-bengawan", "b23-heyteacup", "b38-bakery", "b29-librarytree", "b48-lantern", "b48-hajishade", "b35-supertreenight", "b59-wings", "b31-mbs",
           "b44-merlion", "b40-market", "b20-hawkerroom", "b35-gardenindoor", "b65-pandarest", "haji-lane-street"]
OLD_GIFT_FILES = ["b24-kaya", "b24-twg", "b24-owl", "b24-crabpaste", "b24-irvins", "b24-bengawan"]

DETAIL = """() => { const s = document.querySelector('#sheet'), big = s.querySelector('.detail-photo img'), key = s.querySelector('.detail-photo') && s.querySelector('.detail-photo').dataset.id;
  return { big: big ? big.getAttribute('src').split('/').pop() : null, bigW: big ? big.naturalWidth : 0, all: key ? famRows(key.split('#')[0].split(',')).map(r => r.id) : [],
    thumbs: [...s.querySelectorAll('.album .thumb img')].map(i => i.getAttribute('src').split('/').pop()), more: (s.querySelector('.album h3 small') || {}).textContent || '',
    noPhotoHint: [...s.querySelectorAll('.hint')].some(h => /실제 사진은 아직/.test(h.textContent)), icon: !!s.querySelector('.detail-icon'), credit: (s.querySelector('.credit') || {}).textContent || '' }; }"""
VIEW = "() => ({ src: (document.querySelector('#viewerImg')||{getAttribute:()=>''}).getAttribute('src').split('/').pop(), w: (document.querySelector('#viewerImg')||{}).naturalWidth || 0, n: (document.querySelector('.viewer-row b')||{}).textContent, cap: (document.querySelector('.viewer-cap')||{}).textContent || '' })"
GROUPS = """() => [...document.querySelectorAll('#list > section.listgroup')].map(s => ({ key: s.dataset.group, day: s.querySelector('h2.lg-day').textContent, half: (s.querySelector('h3.lg-half')||{}).textContent || '',
  visit: [...s.querySelectorAll(':scope > .cards:not(.lg-opt ~ .cards) .card')].map(c => c.dataset.id), alt: [...s.querySelectorAll(':scope > .lg-opt ~ .cards .card')].map(c => c.dataset.id),
  all: [...s.querySelectorAll('.card')].map(c => c.dataset.id), whens: [...s.querySelectorAll('.card')].map(c => !!c.querySelector('.card-when')) }))"""
OVER = """() => { const w = document.documentElement.clientWidth, root = document.querySelector('#sheet').open ? document.querySelector('#sheetBody') : document.body;
  const clip = [...root.querySelectorAll('button, a')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.right > w + 1 || r.left < -1 || e.scrollWidth > e.clientWidth + 2); }).map(e => e.textContent.trim().slice(0, 18)).slice(0, 6);
  const nav = document.querySelector('#nav').getBoundingClientRect(); return { over: document.documentElement.scrollWidth - w, clip, navVisible: nav.bottom <= innerHeight + 1 && nav.top < innerHeight }; }"""
HOTEL = """() => { const s = document.querySelector('#sheet'), addr = s.querySelector('.addr'), acts = addr && addr.nextElementSibling;
  const bs = acts ? [...acts.children].map(b => { const r = b.getBoundingClientRect(); return { t: b.textContent.trim(), act: b.dataset.act || b.tagName, top: Math.round(r.top), left: Math.round(r.left), cut: b.scrollWidth > b.clientWidth + 2 || b.scrollHeight > b.clientHeight + 2 }; }) : [];
  const firstH3 = s.querySelector('.research h3, .story h3, .history h3'); return { guideCount: s.querySelectorAll('[data-act=funanGuide]').length, isHotelActs: !!(acts && acts.classList.contains('hotel-acts')), bs,
    actsBeforeResearch: !!(acts && firstH3 && (acts.compareDocumentPosition(firstH3) & Node.DOCUMENT_POSITION_FOLLOWING)), title: (s.querySelector('#sheetTitle')||{}).textContent }; }"""

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve_switchable(port, link):
    """link(심볼릭 링크)를 요청마다 따라가요. 링크만 바꾸면 같은 주소에서 다른 버전을 내줘요."""
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Quiet, directory=str(link)))
    threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        errors = []
        async def page_at(iso="2027-02-27T08:45:00+08:00", vw=412, vh=915, big=False, base=BASE, ctx=None, offline_ok=False):
            ctx = ctx or await browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2, timezone_id="Asia/Seoul", locale="ko-KR")
            pg = await ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" and not (offline_ok and "ERR_INTERNET_DISCONNECTED" in m.text) else None)
            if iso: await pg.clock.set_fixed_time(datetime.datetime.fromisoformat(iso))
            await pg.goto(base); await pg.wait_for_selector("#hero")
            if big: await pg.evaluate("localStorage.setItem('sgTrip2027.big','true')"); await pg.reload(); await pg.wait_for_selector("#hero")
            await pg.wait_for_timeout(400); return ctx, pg
        async def tab(pg, t): await pg.click(f"#nav button[data-id='{t}']"); await pg.wait_for_timeout(250)
        async def open_place(pg, pid): await pg.evaluate(f"closeSheet(); openPlace('{pid}')"); await pg.wait_for_timeout(250)
        async def walk_album(pg, pid):
            """대표·작은 사진을 각각 눌러 열린 사진과 번호를 모아요."""
            await open_place(pg, pid); d = await pg.evaluate(DETAIL); opened = []
            await pg.click("#sheet .detail-photo"); await pg.wait_for_timeout(250); opened.append(await pg.evaluate(VIEW)); await pg.evaluate("backSheet()"); await pg.wait_for_timeout(150)
            for k in range(len(d["thumbs"])):
                th = await pg.query_selector_all("#sheet .album .thumb"); await th[k].click(); await pg.wait_for_timeout(250)
                opened.append(await pg.evaluate(VIEW)); await pg.evaluate("backSheet()"); await pg.wait_for_timeout(150)
            await pg.evaluate("closeSheet()"); return d, opened

        # ═══ 1. 더 숍스 · 싱가포르 모빌리티 갤러리 ═══
        ctx, pg = await page_at("2027-02-27T09:30:00+08:00")
        fam = await pg.evaluate("Object.fromEntries(D.fam.filter(r => r.id.startsWith('u02-')).map(r => [r.id, { file: r.file, caption: r.caption, src: r.sourceLabel, w: r.width, h: r.height }]))")
        for pid, spec, label in (("mbsShoppes", SHOPPES, "더 숍스"), ("lta", LTA, "LTA 모빌리티 갤러리")):
            d, opened = await walk_album(pg, pid)
            check("더 숍스·LTA", f"{label}: 상세 대표 = 첫 사진, ‘사진 더 보기’ = 두 번째·세 번째(대표 중복 없음), 전체 3장 순서", d["big"] == spec[0][1] and d["thumbs"] == [spec[1][1], spec[2][1]] and d["all"] == [x[0] for x in spec] and d["more"] == "2장" and d["bigW"] > 0, d)
            check("더 숍스·LTA", f"{label}: 대표·두 번째·세 번째를 각각 누르면 그 사진이 1/3·2/3·3/3으로 크게 열리고 캡션·출처(사용자 제공 자료)가 맞음",
                  [o["src"] for o in opened] == [x[1] for x in spec] and [o["n"] for o in opened] == ["1 / 3", "2 / 3", "3 / 3"] and all(o["w"] > 0 and x[2] in o["cap"] and "사용자 제공 자료" in o["cap"] for o, x in zip(opened, spec)), opened)
            check("더 숍스·LTA", f"{label}: ‘실제 사진은 아직 없어요’ 문구와 큰 대체 아이콘이 사라짐", not d["noPhotoHint"] and not d["icon"] and "사용자 제공 자료" in d["credit"], d)
            card = await pg.evaluate(f"(() => {{ closeSheet(); state.tab = 'places'; state.q = ''; render(); const i = document.querySelector('#list .card[data-id={pid}] img'); return i ? i.getAttribute('src').split('/').pop() : null; }})()")
            check("더 숍스·LTA", f"{label}: 장소 목록 카드의 대표도 첫 사진", card == spec[0][1], card)
        check("더 숍스·LTA", "외관 파일: ‘단지 외관 참고 이미지’ 캡션, 출처에 Pngtree 표기, 원본 크기 960×538 그대로", fam["u02-mbs-complex-view"]["caption"].startswith("단지 외관 참고 이미지") and "Pngtree" in fam["u02-mbs-complex-view"]["src"] and (fam["u02-mbs-complex-view"]["w"], fam["u02-mbs-complex-view"]["h"]) == (960, 538), fam["u02-mbs-complex-view"])
        sums = json.loads((ROOT / "data" / "family-photos.json").read_text(encoding="utf-8"))["photos"]
        import hashlib
        bad = [r["id"] for r in sums if r["id"].startswith("u02-") and hashlib.sha256((ROOT / r["file"]).read_bytes()).hexdigest() != r["sha256"]]
        check("더 숍스·LTA", "사용자 사진 6장이 ZIP의 체크섬과 같은 원본 그대로", len([r for r in sums if r["id"].startswith("u02-")]) == 6 and not bad, bad)
        await pg.evaluate("closeSheet(); state.tab = 'home'; state.day = 1; render()"); await pg.wait_for_timeout(900)
        home = await pg.evaluate("(() => { const b = document.querySelector('button.stop[data-id=\"d2-02\"] .instant-photo img'); return [b ? b.getAttribute('src').split('/').pop() : null, b ? b.naturalWidth : 0, !!document.querySelector('button.stop[data-place=lta], button.stop[data-id*=lta]'), [...document.querySelectorAll('button.stop')].some(s => /모빌리티/.test(s.textContent))]; })()")
        check("더 숍스·LTA", "홈 2일차 수첩의 더 숍스 사진 = 쇼핑몰 내부, LTA는 일정이 아니라 홈에 나오지 않음", home[0] == "shoppes-interior.webp" and home[1] > 0 and not home[2] and not home[3], home)
        await pg.evaluate("state.day = 1; state.allDays = false; render()"); await pg.wait_for_timeout(300)
        await pg.evaluate("document.querySelector('button.stop[data-id=\"d2-02\"]').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(500)
        await pg.screenshot(path=str(SHOTS / "home-d2-shoppes.png"))
        await open_place(pg, "mbsShoppes"); await pg.screenshot(path=str(SHOTS / "detail-mbsShoppes.png"))
        await open_place(pg, "lta"); await pg.screenshot(path=str(SHOTS / "detail-lta.png")); await pg.evaluate("closeSheet()")
        await ctx.close()

        # ═══ 2. 무스타파 센터 · 카페 ═══
        ctx, pg = await page_at()
        out = {}
        for t in ("places", "food"):
            await tab(pg, t); await pg.fill("#q", "무스타파"); await pg.wait_for_timeout(300)
            first = await pg.evaluate("document.querySelector('#list .card').dataset.id")
            await pg.click("#list .card"); await pg.wait_for_timeout(400)
            out[t] = await pg.evaluate("""() => { const s = document.querySelector('#sheet'); return { first: null, title: s.querySelector('#sheetTitle').textContent, img: (s.querySelector('.detail-photo img')||{getAttribute:()=>null}).getAttribute('src'), w: (s.querySelector('.detail-photo img')||{}).naturalWidth || 0,
              shop: !!s.querySelector('.mshop, .mustafa-shop, [class*=mustafa]') || /무스타파에서 고를 선물/.test(s.textContent), floors: /층별로 무엇을 볼까요/.test(s.textContent), link: [...s.querySelectorAll('a.btn')].filter(a => /카페 현장 사진 보기/.test(a.textContent)).map(a => a.href),
              icon: !!s.querySelector('.detail-icon'), hint: /실제 사진은 아직/.test(s.textContent), lead: (s.querySelector('#sheetDesc')||{}).textContent }; }""")
            out[t]["first"] = first; await pg.screenshot(path=str(SHOTS / f"mustafa-{t}.png")); await pg.evaluate("closeSheet()")
        c, f = out["places"], out["food"]
        check("무스타파", "장소 탭 ‘무스타파’ 검색 첫 카드 = 무스타파 센터: 간판 사진(photos/web/mustafa.webp)과 선물·층별 안내", c["first"] == "mustafa" and c["img"] == "photos/web/mustafa.webp" and c["w"] > 0 and c["shop"] and c["floors"], c)
        check("무스타파", "식당 탭 첫 카드 = 무스타파 카페: 제목·짧은 소개·‘카페 현장 사진 보기 ↗’(트립어드바이저), 빈 사진 영역·‘실제 사진은 아직’ 없음, 백화점 간판 사진 없음",
              f["first"] == "mustafa_cafe" and f["title"] == "무스타파 카페" and f["img"] is None and not f["icon"] and not f["hint"] and f["link"] and "tripadvisor.com" in f["link"][0] and "쇼핑 전후" in (f["lead"] or ""), f)
        await ctx.close()

        # ═══ 3. 장소·식당 목록: 날짜 → 시간대 → 방문 순서 ═══
        ctx, pg = await page_at()
        await pg.evaluate("localStorage.removeItem('sgTrip2027.choice'); state.choice = { dome: '', park: '' }; rebuildPlan()")
        await tab(pg, "places"); gp = await pg.evaluate(GROUPS); await tab(pg, "food"); gf = await pg.evaluate(GROUPS)
        G = lambda gs, k: next((g for g in gs if g["key"] == k), None)
        heads = await pg.evaluate("[...document.querySelectorAll('#list section.listgroup')].every(s => s.firstElementChild.tagName === 'H2' && (s.dataset.group === 'ref' || s.children[1].tagName === 'H3'))")
        check("목록 정렬", "두 탭 모두 날짜(h2) → 오전·점심/오후·저녁(h3) → 카드 순서, 묶음 순서 2/26 → 3/1 → 날짜 미정·여행 참고", heads and [g["key"] for g in gp] == ["d1pm", "d2am", "d2pm", "d3am", "d3pm", "d4am", "d4pm", "ref"] and [g["key"] for g in gf][-1] == "ref", ([g["key"] for g in gp], [g["key"] for g in gf]))
        check("목록 정렬", "장소 2/26 오후: 숙소 체크인 → 리버크루즈(일정 순), 마트·무지개 경찰서는 ‘선택’", G(gp, "d1pm")["visit"] == ["funan", "cruise"] and set(G(gp, "d1pm")["alt"]) >= {"market", "oldHillStreetPolice"}, G(gp, "d1pm"))
        check("목록 정렬", "2/27 오전·점심: 야쿤 → 엠부(식당), 머라이언 → 더 숍스(장소). 고르지 않은 오전 장소 4곳은 ‘선택’이고 방문 시각 없음",
              G(gf, "d2am")["visit"] == ["yakun", "embu"] and G(gp, "d2am")["visit"] == ["merlion", "mbsShoppes"] and set(G(gp, "d2am")["alt"]) >= {"library", "marinamalls", "suntec", "fire"}, (G(gf, "d2am"), G(gp, "d2am")))
        check("목록 정렬", "2/27 오후·저녁: 갤러리 → 온실(공통) → 슈퍼트리 / 쥬라식 네스트 → 사테, 엠부 점심은 오전·점심 묶음 끝",
              G(gp, "d2pm")["visit"] == ["gallery", "domes", "supertree"] and G(gf, "d2pm")["visit"] == ["jurassic", "satay"] and G(gf, "d2am")["visit"][-1] == "embu", (G(gp, "d2pm"), G(gf, "d2pm")))
        check("목록 정렬", "2/28 오전·점심: 아난다(기본 아침) → 블랑코 / 무스타파 → 술탄 모스크 → 하지 레인. 리틀인디아 세 곳·무스타파 카페·다른 아침 식당은 ‘선택’",
              G(gf, "d3am")["visit"] == ["ananda", "blanco"] and G(gp, "d3am")["visit"] == ["mustafa", "arab", "haji"] and {"sri_srinivasa_perumal", "sri_veeramakaliamman", "tan_teng_niah"} <= set(G(gp, "d3am")["alt"]) and {"mustafa_cafe", "tekka", "komala", "azmi", "bangalore"} <= set(G(gf, "d3am")["alt"]), (G(gf, "d3am"), G(gp, "d3am")))
        check("목록 정렬", "2/28 오후·저녁: 비보시티 → 모노레일 → 실로소 → 윙즈 오브 타임 / 트라피자",
              G(gp, "d3pm")["visit"] == ["vivo", "express", "siloso", "wings"] and G(gf, "d3pm")["visit"] == ["trapizza"], (G(gp, "d3pm"), G(gf, "d3pm")))
        check("목록 정렬", "3/1(공원 미선택): 만다이(공통)만 방문, 동물원·리버 원더스와 두 공원 점심은 모두 ‘선택’(점심 두 곳 동시 확정 없음) · 오후 주얼 창이",
              G(gp, "d4am")["visit"] == ["mandai"] and set(G(gp, "d4am")["alt"]) == {"zoo", "river"} and G(gf, "d4am")["visit"] == [] and set(G(gf, "d4am")["alt"]) == {"zooLunch", "riverLunch"} and G(gp, "d4pm")["visit"] == ["jewel"], (G(gp, "d4am"), G(gf, "d4am"), G(gp, "d4pm")))
        ref_p, ref_f = G(gp, "ref")["all"], G(gf, "ref")["all"]
        check("목록 정렬", "맨 끝 ‘날짜 미정·여행 참고’: LTA·선물·마사지(장소), 호커·음료·간식(식당) — 방문 시각 없음", {"lta", "gifts", "massage"} <= set(ref_p) and {"hawker", "drinks", "snacks"} <= set(ref_f) and not any(G(gp, "ref")["whens"]), (ref_p, ref_f))
        allp = [i for g in gp for i in g["all"]]; allf = [i for g in gf for i in g["all"]]
        funan = await pg.evaluate("(() => { state.tab='places'; render(); const c = document.querySelector('#list .card[data-id=funan]'); return [document.querySelectorAll('#list .card[data-id=funan]').length, (c.querySelector('.card-more')||{}).textContent]; })()")
        check("목록 정렬", "같은 장소는 탭마다 한 번(숙소는 첫 방문 2/26에 한 장, 다른 때는 카드 안에 2/27·2/28 휴식, 3/1 체크아웃·짐 찾기)",
              len(allp) == len(set(allp)) and len(allf) == len(set(allf)) and funan[0] == 1 and all(w in funan[1] for w in ("2/27", "2/28", "3/1", "짐 찾기")), funan)
        await pg.evaluate("scrollTo(0,0)"); await pg.screenshot(path=str(SHOTS / "list-places-before.png"))
        # 선택 반영: 아침 식당·온실·공원·오전 장소를 고르면 목록이 함께 바뀌어요
        await pg.evaluate("setChoice('breakfast','tekka'); setChoice('dome','flower'); setChoice('park','river'); setChoice('morning','library'); render()")
        await tab(pg, "places"); gp2 = await pg.evaluate(GROUPS); await tab(pg, "food"); gf2 = await pg.evaluate(GROUPS)
        check("목록 정렬", "고른 뒤: 테카센터가 2/28 아침, 플라워 돔이 2/27 온실, 도서관이 더 숍스 다음, 리버 원더스·마마 판다 키친이 3/1 오전·점심(아멩은 ‘선택’)",
              G(gf2, "d3am")["visit"][0] == "tekka" and "ananda" in G(gf2, "d3am")["alt"] and G(gp2, "d2pm")["visit"] == ["gallery", "flower", "supertree"] and G(gp2, "d2am")["visit"] == ["merlion", "mbsShoppes", "library"]
              and G(gp2, "d4am")["visit"] == ["river"] and G(gf2, "d4am")["visit"] == ["riverLunch"] and G(gf2, "d4am")["alt"] == ["zooLunch"], (G(gf2, "d3am"), G(gp2, "d2pm"), G(gp2, "d2am"), G(gp2, "d4am"), G(gf2, "d4am")))
        before = await pg.evaluate("localStorage.getItem('sgTrip2027.choice')")
        for pid in ("zoo", "ananda", "zooLunch", "cloud", "marinamalls", "tan_teng_niah", "mustafa_cafe"):
            await tab(pg, "food" if pid in ("ananda", "zooLunch", "mustafa_cafe") else "places")
            await pg.click(f"#list .card[data-id='{pid}']"); await pg.wait_for_timeout(200); await pg.evaluate("closeSheet()")
        after = await pg.evaluate("localStorage.getItem('sgTrip2027.choice')")
        check("목록 정렬", "목록에서 후보 상세를 열고 닫기만 해서는 저장한 선택값이 바뀌지 않음", before == after and json.loads(after)["breakfast"] == "tekka", (before, after))
        # 검색·필터·뒤로가기 복원
        await tab(pg, "places"); await pg.fill("#q", "센토사"); await pg.wait_for_timeout(250)
        sg = await pg.evaluate(GROUPS); empty = [g["key"] for g in sg if not g["all"]]
        await pg.click("#nav button[data-id='food']"); await pg.wait_for_timeout(200); await pg.click(".chips button[data-id='2']"); await pg.wait_for_timeout(200)
        fg = await pg.evaluate(GROUPS); await pg.evaluate("scrollTo(0, 500)"); y0 = await pg.evaluate("Math.round(scrollY)")
        first = await pg.evaluate("document.querySelector('#list .card').dataset.id"); await pg.click(f"#list .card[data-id='{first}']"); await pg.wait_for_timeout(300)
        await pg.go_back(); await pg.wait_for_timeout(400)
        rest = await pg.evaluate("[state.tab, state.filter, document.querySelector('#q').value, Math.round(scrollY), document.querySelector('#sheet').open, document.querySelectorAll('#list .listgroup').length]")
        check("목록 정렬", "검색(‘센토사’)·필터(음료·간식) 뒤 빈 묶음은 숨기고, 상세를 열었다가 뒤로 가면 같은 탭·필터·스크롤", sg and not empty and all(g["all"] for g in fg) and rest[0] == "food" and rest[1] == 2 and abs(rest[3] - y0) <= 2 and not rest[4], (sg, fg, rest, y0))
        await ctx.close()
        for w, h in ((360, 780), (820, 1180)):
            ctx, pg = await page_at(vw=w, vh=h, big=True); await tab(pg, "places")
            o = await pg.evaluate(OVER); hh = await pg.evaluate("(() => { const s = document.querySelector('#list .listgroup'), d = s.querySelector('h2').getBoundingClientRect(), hf = s.querySelector('h3').getBoundingClientRect(), c = s.querySelector('.card').getBoundingClientRect(); const cs = [...document.querySelectorAll('#list .listgroup:first-child .card')].map(x => Math.round(x.getBoundingClientRect().left)); return [d.top < hf.top && hf.top < c.top, new Set(cs).size]; })()")
            check("목록 정렬", f"큰 글씨 {w}×{h}: 날짜·시간대 제목이 카드보다 먼저, 카드는 한 줄에 한 장, 넘침 없음, 하단 메뉴 보임", hh[0] and hh[1] == 1 and o["over"] <= 0 and not o["clip"] and o["navVisible"], (hh, o))
            if w == 360: await pg.screenshot(path=str(SHOTS / "list-places-big-360.png"))
            await ctx.close()

        # ═══ 4. 숙소의 ‘푸난몰 안내 열기’ ═══
        for w, h, big in ((360, 780, True), (820, 1180, True), (412, 915, False)):
            ctx, pg = await page_at("2027-02-27T13:30:00+08:00", vw=w, vh=h, big=big)
            label = f"{'큰 글씨 ' if big else ''}{w}×{h}"
            for how in ("홈 숙소 카드", "장소 탭", "휴식 일정"):
                if how == "홈 숙소 카드": await pg.evaluate("closeSheet(); openPlace('funan')")
                elif how == "장소 탭": await pg.evaluate("closeSheet()"); await tab(pg, "places"); await pg.click("#list .card[data-id='funan']")
                else: await pg.evaluate("closeSheet()"); await tab(pg, "home"); await pg.evaluate("openEvent('d2-05')")
                await pg.wait_for_timeout(300); hv = await pg.evaluate(HOTEL); o = await pg.evaluate(OVER)
                order = [b["act"] for b in hv["bs"]]
                rows_ok = len(hv["bs"]) == 4 and hv["bs"][0]["top"] == hv["bs"][1]["top"] and hv["bs"][2]["top"] == hv["bs"][3]["top"] and hv["bs"][0]["top"] < hv["bs"][2]["top"]
                await pg.click("#sheet .hotel-acts [data-act=funanGuide]"); await pg.wait_for_timeout(300); g = await pg.evaluate("document.querySelector('#sheetKind').textContent")
                await pg.click("#sheet .sheet-back, #sheet [data-act=back], #sheetBack") if await pg.query_selector("#sheet .sheet-back, #sheet [data-act=back], #sheetBack") else await pg.evaluate("backSheet()")
                await pg.wait_for_timeout(300); back = await pg.evaluate("[document.querySelector('#sheetTitle').textContent, !!document.querySelector('#sheet .hotel-acts')]")
                check("숙소 버튼", f"{label} · {how}: 주소 바로 아래 ‘여기로 길찾기 | 푸난몰 안내 열기’ / ‘지도에서 보기 | 영문 이름·주소 복사’, 안내 버튼 한 번, 현장에서 볼 것보다 앞, 잘림 없음",
                      hv["isHotelActs"] and hv["guideCount"] == 1 and order == ["A", "funanGuide", "A", "copy"] and rows_ok and hv["actsBeforeResearch"] and not any(b["cut"] for b in hv["bs"]) and o["over"] <= 0 and not o["clip"], (hv, o))
                check("숙소 버튼", f"{label} · {how}: 안내를 열고 돌아가면 같은 숙소 화면", g == "푸난몰 안내" and back[1] and back[0] in ("리프 푸난 싱가포르", "숙소에서 낮잠과 휴식"), (g, back))
                if big and how == "홈 숙소 카드":
                    await pg.evaluate("(() => { const a = document.querySelector('#sheet .addr'); document.querySelector('#sheetBody').scrollTop = Math.max(0, a.offsetTop - 160); })()"); await pg.wait_for_timeout(200)
                    await pg.screenshot(path=str(SHOTS / f"funan-buttons-big-{w}.png"))
            await ctx.close()

        # ═══ 5. 사진 26건 정리 · 대표와 앨범 ═══
        ctx, pg = await page_at()
        for pid, want in ALBUMS.items():
            if pid in ("mbsShoppes", "lta"): continue
            d, opened = await walk_album(pg, pid)
            names = await pg.evaluate(f"{json.dumps(want)}.map(id => famUrl(id).split('/').pop())")
            ok = d["all"] == want and d["big"] == names[0] and d["thumbs"] == names[1:] and [o["src"] for o in opened] == names and [o["n"] for o in opened] == [f"{i + 1} / {len(want)}" for i in range(len(want))] and all(o["w"] > 0 for o in opened) and d["more"] == f"{len(want) - 1}장"
            check("사진 정리", f"{pid}: 대표 + 사진 더 보기 {len(want) - 1}장(고유 {len(want)}장), 누른 사진부터 크게 열림", ok, (d, [(o['src'], o['n']) for o in opened]))
            if pid in ("gifts", "trapizza", "blanco"):
                await open_place(pg, pid); await pg.screenshot(path=str(SHOTS / f"detail-{pid}-top.png"))
                await pg.evaluate("(() => { const a = document.querySelector('#sheet .album'); document.querySelector('#sheetBody').scrollTop = a.offsetTop - 60; })()"); await pg.wait_for_timeout(700)
                await pg.screenshot(path=str(SHOTS / f"detail-{pid}-album.png")); await pg.evaluate("closeSheet()")
        cap = await pg.evaluate("(() => { openPlace('trapizza'); document.querySelector('#sheet .detail-photo').click(); return document.querySelector('.viewer-cap').textContent; })()"); await pg.evaluate("closeSheet()")
        check("사진 정리", "크게 보기 아래에 실제 표시한 파일의 출처가 나옴(코드 조각이 보이지 않음)", "가족이 올린 사진" in cap and "famCredit" not in cap, cap)
        misc = await pg.evaluate("""() => { const ids = k => famRows(k.split(',')).map(r => r.id), P = id => photoKey(place(id), cover(id));
          return { market: [cover('market').fam, FAM['fp-fairprice-sign'].caption, ids(P('market'))], hawker: ids(P('hawker')), domes: ids(P('domes')), river: ids(P('river')), arab: [cover('arab').fam, ids(P('arab'))],
            waterfront: ids(P('waterfront')), cruise: ids(P('cruise')), jewel: ids(P('jewel')), drinks: ids(P('drinks')), snacks: ids(P('snacks')), funan: ids(P('funan')) }; }""")
        check("사진 정리", "마트: 새 간판(‘페어프라이스 파이니스트 간판 예시예요.’) + 과일 매대, 옛 외관 없음", misc["market"][0] == "fp-fairprice-sign" and misc["market"][1] == "페어프라이스 파이니스트 간판 예시예요." and misc["market"][2] == ["fp-fairprice-sign", "b40-fresh"], misc["market"])
        check("사진 정리", "호커 식당가 예시 = 테카센터 공용 좌석, 온실 공통 = 외관 + 플라워 돔, 리버 원더스 판다 한 장·매너티 유지",
              "b53-tekkahall" in misc["hawker"] and misc["domes"] == ["b35-conservatory", "web:flower"] and misc["river"].count("b61-panda") == 1 and "b65-manatee" in misc["river"], misc)
        check("사진 정리", "술탄 모스크·아랍 스트리트 대표 = 낮 모스크(한 번만), 색유리 등은 새 사진, 수변·크루즈는 머라이언 쪽 전경",
              misc["arab"][0] == "fp-arab-mosque-day" and misc["arab"][1].count("fp-arab-mosque-day") == 1 and "web:arab" not in misc["arab"][1] and "px-arab-street-lamps" in misc["arab"][1]
              and "fp-merlion-bay" in misc["waterfront"] and "fp-merlion-bay" in misc["cruise"], misc)
        check("사진 정리", "주얼: TWG·벵가완 간판(매장 찾기)·진열 유지, 음료: OWL·헤이티 새 사진, 간식: 크루아상, 숙소에는 빵 사진 없음",
              {"fp-twg", "fp-bengawan-shop"} <= set(misc["jewel"]) and {"fp-owl", "fp-heytea-cup"} <= set(misc["drinks"]) and "fp-bakery-croissants" in misc["snacks"] and not any("bakery" in i for i in misc["funan"]), misc)
        src = await pg.evaluate("(() => { setChoice('cruise','cruiseSRC'); const c = cover(resolve('@cruise').id); const k = famRows(photoKey(place(resolve('@cruise').id), c).split(',')).map(r => r.id); setChoice('cruise',''); return [c.src, k]; })()")
        check("사진 정리", "SRC를 고르면 워터비 배·선착장 사진이 대표·앨범에 나오지 않음", "waterb" not in src[0] and not any("waterb" in i for i in src[1]), src)
        # 앱 전체 훑기: 장소·식당 상세, 모든 일정 상세, 홈 4일·아이 보기, 크게 보기 목록에 옛 사진이 한 장도 없어야 해요
        seen = await pg.evaluate("""async () => { const out = new Set(), grab = () => document.querySelectorAll('img').forEach(i => out.add(i.getAttribute('src') || '')); const keys = new Set();
          for (const id of LISTED) { openPlace(id); grab(); const d = document.querySelector('#sheet .detail-photo'); if (d) keys.add(d.dataset.id.split('#')[0]); document.querySelectorAll('#sheet .thumb').forEach(t => keys.add(t.dataset.id.split('#')[0])); closeSheet(); }
          for (const id of Object.keys(EV)) { openEvent(id); grab(); closeSheet(); }
          for (const kid of [false, true]) { state.kid = kid; state.tab = 'home'; state.allDays = true; render(); await new Promise(r => setTimeout(r, 900)); grab(); for (const t of ['places', 'food']) { state.tab = t; render(); grab(); } }
          state.kid = false; state.allDays = false; state.tab = 'home'; render();
          keys.forEach(k => famRows(k.split(',')).forEach(r => out.add(famUrl(r.id)))); return [...out]; }""")
        hit = [s for s in seen if any(r + ".webp" in s for r in REMOVED)]
        check("사진 정리", f"앱 전체({len(seen)}개 이미지 주소)에서 정리한 옛 사진 26건이 보이는 화면 0곳(구형 선물 6장 포함)", not hit, hit)
        journal = await pg.evaluate("""async () => { state.tab = 'home'; state.allDays = true; render(); await new Promise(r => setTimeout(r, 1200));
          const g = id => { const i = document.querySelector('button.stop[data-id="' + id + '"] .instant-photo img'); return i ? i.getAttribute('src').split('/').pop() : null; };
          const r = { 'd2-01': g('d2-01'), 'd2-12': g('d2-12'), 'd2-09': g('d2-09'), 'd3-03': g('d3-03'), 'd3-10': g('d3-10'), 'd3-15': g('d3-15') }; state.allDays = false; render(); return r; }""")
        check("사진 정리", "홈 수첩도 새 대표: 야쿤 토스트·머라이언 촬영 구도·슈퍼트리 야간 쇼·하지 레인 골목·트라피자 간판·블랑코 새우국수",
              journal == {"d2-01": "yakun-toast.webp", "d2-12": "merlion-photo-pose.webp", "d2-09": "supertree-show.webp", "d3-03": "haji-shophouses.webp", "d3-10": "trapizza-front.webp", "d3-15": "blanco-prawn-mee.webp"}, journal)
        pre = json.loads((ROOT / "offline-files.js").read_text(encoding="utf-8").split("self.PRECACHE = ", 1)[1].rstrip().rstrip(";"))
        paths = [f["path"] for f in pre["files"]]
        gone = []
        for r in REMOVED:
            folder = "extra" if r == "haji-lane-street" else "book"
            try: urllib.request.urlopen(f"http://127.0.0.1:8765/photos/{folder}/{r}.webp"); gone.append(r)
            except Exception: pass
        check("사진 정리", "정리한 옛 파일 26개는 배포 폴더·오프라인 목록에서 빠지고, 새 6장(photos/updates-02)은 오프라인 목록에 들어감",
              not gone and not any(any(r + ".webp" in pth for r in REMOVED) for pth in paths) and sum(pth.startswith("photos/updates-02/") for pth in paths) == 6 and sum(pth.startswith("photos/book/") for pth in paths) == 53, (gone, len(paths)))
        hidden = await pg.evaluate("[FAM['fp-kopi-menu-reference'].hide, FAM['fp-jacob-slides'].hide, !!FAM['b21-kopi'], !!FAM['b56-railmap']]")
        check("사진 정리", "숨김 13·34번은 그대로 숨김, 코피 주문표·모노레일 노선도는 유지", hidden == [True, True, True, True], hidden)
        await ctx.close()

        # ═══ 6. 새 설치 · 비행기 모드(서비스워커 캐시만으로 다시 열기) ═══
        async def offline_round(ctx, base, tag):
            pg = await ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
            await pg.goto(base); await pg.wait_for_selector("#hero"); await pg.wait_for_timeout(500)
            got = {}
            for pid in ("mbsShoppes", "lta", "trapizza", "gifts"):
                d, opened = await walk_album(pg, pid); got[pid] = [(o["src"], o["n"], o["w"] > 0) for o in opened]
            st = await pg.evaluate("[state.choice.breakfast || '', state.choice.dome || '', state.choice.park || '', state.choice.morning || '', document.documentElement.classList.contains('big')]")
            await tab(pg, "food"); await pg.fill("#q", "무스타파"); await pg.wait_for_timeout(200); await pg.click("#list .card[data-id='mustafa_cafe']"); await pg.wait_for_timeout(300)
            cafe = await pg.evaluate("[document.querySelector('#sheetTitle').textContent, (document.querySelector('#sheetDesc')||{}).textContent]")
            await pg.evaluate("closeSheet()"); await pg.evaluate("openPlace('mbsShoppes')"); await pg.wait_for_timeout(300); await pg.screenshot(path=str(SHOTS / f"offline-{tag}-mbsShoppes.png"))
            await pg.close(); return got, st, cafe
        def six_ok(got):
            return [x[0] for x in got["mbsShoppes"]] == [x[1] for x in SHOPPES] and [x[0] for x in got["lta"]] == [x[1] for x in LTA] and all(x[2] for k in ("mbsShoppes", "lta") for x in got[k])
        ctx, pg = await page_at(offline_ok=True)
        await tab(pg, "settings"); await pg.wait_for_function("document.querySelector('#offlineState') && document.querySelector('#offlineState').dataset.state==='ready'", timeout=240000)
        cnt = await pg.inner_text("#offlineCount"); ver = await pg.inner_text("#offlineActive")
        await ctx.set_offline(True); await pg.close()
        got, st, cafe = await offline_round(ctx, BASE, "new")
        check("새 설치·비행기 모드", f"새로 연 앱({ver}, {cnt}): 네트워크를 끊고 다시 열어 더 숍스·LTA의 대표·두 번째·세 번째 6장을 각각 눌러 순서대로 열림", six_ok(got) and cnt == f"{pre['files'].__len__()} / {len(pre['files'])}" and ver == pre["version"], (got, cnt, ver))
        check("새 설치·비행기 모드", "오프라인에서 트라피자 간판·피자 2장, 선물 9장(대표·첫/끝 썸네일 포함)이 열리고 무스타파 카페 글이 보임",
              [x[0] for x in got["trapizza"]] == ["trapizza-front.webp", "trapizza-pizza.webp"] and all(x[2] for x in got["trapizza"] + got["gifts"]) and len(got["gifts"]) == 9 and cafe[0] == "무스타파 카페" and "쇼핑 전후" in cafe[1], (got["trapizza"], got["gifts"][:2], cafe))
        await ctx.close()

        # ═══ 7. 직전 버전 → 이번 버전 갱신(같은 주소) · 선택값 보존 ═══
        if PREV and (PREV / "index.html").exists():
            tmp = pathlib.Path(tempfile.mkdtemp()); link = tmp / "site"; os.symlink(PREV, link)
            srv = serve_switchable(8766, link); base2 = "http://localhost:8766/index.html"
            ctx, pg = await page_at(base=base2, offline_ok=True)
            # 직전 버전에서 화면으로 고르기(아침 식당 코말라·온실 클라우드 포레스트·공원 동물원·오전 장소 도서관) + 큰 글씨 + 바우처 메모
            await pg.evaluate("setChoice('breakfast','komala'); setChoice('dome','cloud'); setChoice('park','zoo'); setChoice('morning','library'); localStorage.setItem('sgTrip2027.big','true'); localStorage.setItem('sgTrip2027.voucherMemo', JSON.stringify({hotel:'예약번호 메모'}))")
            await tab(pg, "settings"); await pg.wait_for_function("document.querySelector('#offlineState') && document.querySelector('#offlineState').dataset.state==='ready'", timeout=240000)
            v_old = await pg.inner_text("#offlineActive"); before = await pg.evaluate("localStorage.getItem('sgTrip2027.choice')")
            had_new = await pg.evaluate("typeof photoKey !== 'undefined'")
            link.unlink(); os.symlink(ROOT, link)  # 서버의 파일을 이번 버전으로 바꿔요(가족 휴대폰에서 main이 바뀐 것과 같은 상황)
            await pg.reload(); await pg.wait_for_selector("#hero"); await tab(pg, "settings")
            await pg.wait_for_function("document.querySelector('#offlineState') && ['ready-reload','ready'].includes(document.querySelector('#offlineState').dataset.state) && document.querySelector('#offlineActive').textContent === " + json.dumps(pre["version"]), timeout=240000)
            label = await pg.inner_text("#offlineState")
            await pg.reload(); await pg.wait_for_selector("#hero"); await pg.wait_for_timeout(500)
            after = await pg.evaluate("[localStorage.getItem('sgTrip2027.choice'), typeof photoKey !== 'undefined', document.documentElement.classList.contains('big'), localStorage.getItem('sgTrip2027.voucherMemo')]")
            await tab(pg, "food"); gf3 = await pg.evaluate(GROUPS); await tab(pg, "places"); gp3 = await pg.evaluate(GROUPS)
            check("갱신·선택값", f"직전 버전({v_old}) → 이번 버전({pre['version']}): 아침 식당·온실·공원·오전 장소 선택값이 그대로(전 {before} / 후 {after[0]})",
                  not had_new and after[1] and json.loads(before) == json.loads(after[0]) and after[2] and "예약번호 메모" in (after[3] or ""), (before, after, label))
            check("갱신·선택값", "갱신 뒤 목록에도 고른 곳만 방문으로: 코말라(2/28 아침)·클라우드 포레스트·도서관·동물원·아멩 레스토랑(마마 판다 키친은 ‘선택’)",
                  G(gf3, "d3am")["visit"][0] == "komala" and "cloud" in G(gp3, "d2pm")["visit"] and "library" in G(gp3, "d2am")["visit"] and G(gp3, "d4am")["visit"] == ["zoo"] and G(gf3, "d4am")["visit"] == ["zooLunch"] and G(gf3, "d4am")["alt"] == ["riverLunch"], (G(gf3, "d3am"), G(gp3, "d4am"), G(gf3, "d4am")))
            await ctx.set_offline(True); await pg.close()
            got, st, cafe = await offline_round(ctx, base2, "updated")
            check("갱신·선택값", "갱신한 앱을 비행기 모드로 다시 열기: 더 숍스·LTA 6장·트라피자 2장이 열리고 선택값·큰 글씨 유지",
                  six_ok(got) and [x[0] for x in got["trapizza"]] == ["trapizza-front.webp", "trapizza-pizza.webp"] and st == ["komala", "cloud", "zoo", "library", True], (got, st))
            await ctx.close(); srv.shutdown()
        else:
            print("SKIP | 갱신·선택값 | 직전 버전 폴더를 주지 않아 건너뛰었어요")

        check("기본", "브라우저 콘솔 오류 없음", not errors, errors[:5])
        await browser.close()
    n = sum(1 for r in results if r[2])
    (SHOTS / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{n} / {len(results)} 통과")
    sys.exit(0 if n == len(results) else 1)

asyncio.run(main())
