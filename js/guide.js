/* 싱가포르 가족 여행수첩 — 2026-12-05 최종 수정지시서 화면
   기초회화(하단 네 번째 탭) · 직원/승무원에게 보여 주는 확대 문장 · 싱가포르항공 기내 가이드 · 싱가포르 소개 ·
   장소 이야기 · 마사지 지점별 요금 · 푸난몰 안내 · 날짜별 동선지도(Leaflet, 바탕 지도는 앱 파일)
   app.js의 btn·ext·esc·openSheet·place·cover를 써요. 이 파일은 app.js보다 먼저 읽히고, 함수는 누를 때 실행돼요. */
"use strict";

/* ───────── 문장 사전 ─────────
   지상 회화·식당 주문·쇼핑은 data/phrasebook.json, 기내 18개 카드(21문장)는 data/inflight.json 하나를 같이 써요. */
const PHR = D.phr.phrases;
const AIR = Object.fromEntries(D.air.cards.map(c => [c.id, c]));
const PH_BY_EN = Object.fromEntries(Object.entries(PHR).map(([id, p]) => [p.en, id]));
const BREAKFAST_IDS = () => D.choices["@breakfast"].options;
const COMMON_ORDER = ["local-small-share", "local-no-chilli-coriander", "local-sauce-side"];

function phraseOf(pid) { // "sq-tea-coffee:1" → 카드의 두 번째 고르기
  const [id, vi] = String(pid).split(":");
  if (PHR[id]) return { id, ko: PHR[id].ko, en: PHR[id].en, reading: PHR[id].reading, air: false };
  const c = AIR[id]; if (!c) return null;
  const v = c.variants[Number(vi) || 0];
  return { id, ko: v.ko, en: v.en, reading: v.reading, air: true, card: c, variant: Number(vi) || 0 };
}
/* 목록의 한 줄 = 버튼 하나: 한국어 뜻 → 영어 → 읽기 */
function phraseRow(pid, extraCls) {
  const [id] = String(pid).split(":"), c = AIR[id];
  if (c && c.variants.length > 1 && !String(pid).includes(":")) {
    return '<div class="phrase phrase-pick' + (extraCls ? " " + extraCls : "") + '" data-card="' + esc(id) + '"><b>' + esc(c.variants.map(v => v.ko).join(" / ")) + '</b><small>필요한 것을 골라 누르세요</small><span class="pick-row">' +
      c.variants.map((v, i) => btn("phrase", id + ":" + i, esc(v.label), "chip pick-variant")).join("") + "</span></div>";
  }
  const p = phraseOf(pid); if (!p) return "";
  return '<button type="button" class="phrase' + (extraCls ? " " + extraCls : "") + '" data-act="phrase" data-id="' + esc(pid) + '"><b>' + esc(p.ko) + '</b><span lang="en">' + esc(p.en) + "</span><small>읽기 · " + esc(p.reading) + "</small></button>";
}
/* 확대: 영어를 가장 크게, 아래에 한국어 뜻과 한글 읽기 */
function openPhrase(pid) {
  const p = phraseOf(pid); if (!p) return;
  const kind = p.air ? "승무원에게 보여주기" : "직원에게 보여주기";
  const other = p.air && p.card.variants.length > 1 ? '<div class="acts center">' + p.card.variants.map((v, i) => btn("phrase", p.id + ":" + i, (i === p.variant ? "✓ " : "") + esc(v.label), "chip", ' aria-pressed="' + (i === p.variant) + '"')).join("") + "</div>" : "";
  openSheet(kind, '<div class="pad bigsay"><p class="say-en" lang="en">' + esc(p.en) + '</p><p class="say-ko">' + esc(p.ko) + '</p><p class="say-read">읽기 · ' + esc(p.reading) + "</p>" + other +
    '<p class="hint">' + (p.air ? "승무원에게 이 화면을 보여 주세요." : "직원에게 이 화면을 보여 주세요.") + " 읽기는 한국어로 옮긴 비슷한 발음이에요.</p></div>", "phrase:" + pid);
}

/* 식당·매장 상세의 주문문: 매장 전용 문장 먼저, 실제 식당이면 공통 3문장(일요일 아침 다섯 곳은 ‘커리는 따로’까지)을 이어 붙여요. 같은 ID는 한 번만. */
function orderPhraseIds(id) {
  const f = D.food[id] || {}, ids = (f.say || []).map(en => PH_BY_EN[en]).filter(Boolean);
  const isMeal = categoryOf(id) === 2 && !isSnack(id) && id !== "snacks";
  if (isMeal) ids.push(...COMMON_ORDER);
  if (BREAKFAST_IDS().includes(id)) ids.push("local-curry-side");
  return [...new Set(ids)];
}
function phrasesBlock(ids, title, hint) {
  if (!ids.length) return "";
  return '<h3>' + esc(title) + '</h3><div class="phrases">' + ids.map(x => phraseRow(x)).join("") + '</div><p class="hint">' + esc(hint || "문장을 누르면 영어가 화면 가득 크게 보여요.") + "</p>";
}

/* ───────── 하단 기초회화 탭 ───────── */
let talkCat = 0;
function renderTalk() {
  const cats = D.phr.categories;
  const cat = cats[talkCat] || cats[0];
  let body;
  if (cat.label === "기내") {
    body = '<div class="acts">' + btn("inflight", "", ICON_TALK + "싱가포르항공 기내 가이드 열기", "btn") + "</div>" +
      D.air.groups.map(g => '<h2 class="talk-group">' + esc(g.label) + '</h2><div class="phrases">' + D.air.cards.filter(c => c.group === g.id).map(c => phraseRow(c.id)).join("") + "</div>").join("");
  } else body = '<div class="phrases">' + cat.ids.map(x => phraseRow(x)).join("") + "</div>";
  const note = { "쇼핑": "가격·재고·사이즈는 매장에서, 와펜 질문은 하지 레인 소품숍에서, 개별 포장과 선물 봉투 질문은 기념품을 고를 때 쓰기 좋아요.", "식당·결제": "식당 상세에서도 같은 문장을 열 수 있어요." }[cat.label] || "";
  $("#content").innerHTML = '<h1 class="pagetitle">기초회화</h1><p class="lead">한국어 뜻을 보고 누르면 영어가 크게 보여요. 그대로 보여 주거나 읽기를 보고 말해 보세요.</p>' +
    '<div class="chips talk-cats" role="group" aria-label="상황 고르기">' + cats.map((c, i) => btn("talkCat", i, (i === talkCat ? "✓ " : "") + esc(c.label), "chip", ' aria-pressed="' + (i === talkCat) + '"')).join("") + "</div>" +
    (note ? '<p class="hint">' + esc(note) + "</p>" : "") + body;
}

/* ───────── 싱가포르항공 기내 가이드 ───────── */
const ICON_TALK = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.5h16v10H11l-4.5 3.8v-3.8H4Z"/><path d="M8 9.5h8M8 12.3h5"/></svg>';
function openInflight() {
  const a = D.air, done = store.get("airCheck", {});
  const src = k => a.sources[k] ? ext(a.sources[k], "공식 안내 ↗", "textlink") : "";
  const html = '<div class="pad inflight"><h2 id="sheetTitle">' + esc(a.title) + '</h2><p class="hint">기준일 ' + esc(a.referenceDate) + " · 기종·좌석·제공 물품은 항공편마다 달라요. 예약 관리 화면에 보이는 선택 항목이 우선이에요.</p>" +
    "<h3>출발 전 준비</h3><ul class=\"checks\">" + a.checklist.map(c => '<li><label><input type="checkbox" data-aircheck="' + esc(c.id) + '"' + (done[c.id] ? " checked" : "") + "> <span>" + esc(c.text) + "</span></label> " + src(c.source) + "</li>").join("") + '</ul><p class="hint">체크 표시는 이 휴대폰에만 남아요. 회원번호·로그인 정보는 앱에 저장하지 않아요.</p>' +
    "<h3>기내 서비스</h3>" + a.services.map(s => '<section class="svc"><b>' + esc(s.title) + "</b><p>" + esc(s.text) + "</p>" + (s.cardId ? phraseRow(s.cardId) : src(s.source)) + "</section>").join("") +
    "<h3>기내 회화</h3>" + a.groups.map(g => '<h4 class="talk-group">' + esc(g.label) + '</h4><div class="phrases">' + a.cards.filter(c => c.group === g.id).map(c => phraseRow(c.id)).join("") + "</div>").join("") +
    '<p class="hint">링크는 인터넷이 연결돼야 열려요. 이 가이드와 회화는 비행기 모드에서도 열려요.</p></div>';
  openSheet("기내 가이드", html, "inflight:");
}

/* ───────── 싱가포르 소개 (장소 탭 맨 위) ───────── */
const STORY_SRC = k => D.stories.sources[k];
function storyHTML(st) {
  const srcs = (st.sourceKeys || []).map(STORY_SRC).filter(Boolean);
  return '<section class="story"><h3>' + esc(st.title) + "</h3>" + st.paragraphs.map(p => "<p>" + esc(p) + "</p>").join("") +
    (st.look ? '<p class="look"><b>현장에서 찾아보세요</b> ' + esc(st.look) + "</p>" : "") +
    (srcs.length ? '<details class="sources"><summary>출처 ' + srcs.length + "건</summary><ul class=\"srclist\">" + srcs.map(s => "<li>" + ext(s.url, esc(s.name), "textlink") + "</li>").join("") + '</ul><p class="hint">링크는 인터넷이 연결돼야 열려요.</p></details>' : "") + "</section>";
}
function storiesFor(id) { return D.stories.stories.filter(s => (s.placements || []).includes(id)); }
function placeStoriesHTML(id) {
  const list = storiesFor(id); if (!list.length) return "";
  return '<section class="stories"><h3 class="story-head">이곳 이야기</h3>' + list.map(storyHTML).join("") + "</section>";
}
function introCardHTML() {
  const g = D.guide.intro;
  return '<button type="button" class="introcard" data-act="guide" data-id="singapore"><img src="' + esc(g.flagFile) + '" alt="" width="90" height="60"><span><b>' + esc(g.title) + "</b><small>" + esc(g.lead) + '</small></span><i aria-hidden="true">›</i></button>';
}
function openGuide() {
  const g = D.guide.intro;
  const html = '<div class="pad intro"><h2 id="sheetTitle">' + esc(g.title) + "</h2>" +
    '<section class="basics"><h3>여행 기초 정보</h3><p>' + esc(g.basics) + "</p></section>" +
    '<section><h3>' + esc(g.flagTitle) + '</h3><figure class="flag"><img src="' + esc(g.flagFile) + '" alt="' + esc(g.flagAlt) + '" width="300" height="200"><figcaption>' + ext(g.flagCredit[1], esc(g.flagCredit[0]), "textlink") + "</figcaption></figure><p>" + esc(g.flag) + '</p><p class="look"><b>그림에서 찾아보세요</b> ' + esc(g.flagLook) + "</p></section>" +
    '<section><h3>' + esc(g.timelineTitle) + '</h3><ol class="timeline">' + g.timeline.map(([t, x]) => "<li><b>" + esc(t) + "</b><span>" + esc(x) + "</span></li>").join("") + "</ol></section>" +
    storiesFor("guide:singapore").map(storyHTML).join("") +
    '<section><h3>여행하며 다시 보기</h3><p>' + esc(g.revisit) + '</p><div class="acts">' + g.revisitPlaces.map(([n, id]) => btn("place", id, esc(n) + " ›", "chip")).join("") + "</div></section>" +
    '<details class="sources" open><summary>출처 보기</summary><ul class="srclist">' + [g.basicsSource, ...g.sources].map(([n, u]) => "<li>" + ext(u, esc(n), "textlink") + "</li>").join("") + '</ul><p class="hint">링크는 인터넷이 연결돼야 열려요.</p></details></div>';
  openSheet("싱가포르 소개", html, "guide:singapore");
}

/* ───────── 마사지: 네 지점 · 부위와 시간별 1인 요금 ───────── */
const MASSAGE_BRANCH = id => D.massage.branches.find(b => b.id === place(id).branch);
function priceListHTML(key, openAll) {
  const L = D.massage.priceLists[key];
  return '<p class="hint">' + esc(L.label) + " · " + esc(L.tax) + " · " + esc(D.massage.priceUnit) + "</p>" + L.courses.map((c, i) =>
    '<details class="course"' + (openAll || i === 0 ? " open" : "") + "><summary><b>" + esc(c.title) + "</b><span>" + esc(c.area) + "</span><em>" + (c.prices[0].minutes + "분 S$" + c.prices[0].sgd) + (c.prices.length > 1 ? " 부터" : "") + "</em></summary>" +
    '<ul class="prices">' + c.prices.map(p => "<li><b>" + p.minutes + "분</b><span>S$" + esc(p.sgd) + "</span>" + (p.composition ? "<small>" + esc(p.composition) + "</small>" : "") + "</li>").join("") + "</ul>" +
    (c.note ? '<p class="hint">' + esc(c.note) + "</p>" : "") + ext(c.source, "공식 요금표 ↗", "textlink") + "</details>").join("");
}
function massageListHTML() {
  const m = D.massage;
  return '<section class="shops massage"><h3>지점별 코스와 요금</h3><p class="hint">' + esc(m.notice) + "</p>" +
    D.massageShops.map(s => { const b = m.branches.find(x => x.id === s.branch), L = m.priceLists[b.priceList], foot = L.courses.find(c => c.title === "발 마사지");
      return '<button type="button" class="branch" data-act="place" data-id="' + s.id + '"><b>' + esc(b.name) + "</b><small>" + esc(b.near) + " · " + esc(b.hours) + "</small><span>" + (foot ? "발 마사지 " + foot.prices.map(p => p.minutes + "분 S$" + p.sgd).slice(0, 2).join(" · ") : "") + '</span><i aria-hidden="true">›</i></button>'; }).join("") +
    '<p class="hint">예약·이용은 선택이에요. 지점을 누르면 위치·전화와 모든 시간별 요금이 나와요.</p></section>';
}
function branchHTML(id) {
  const b = MASSAGE_BRANCH(id); if (!b) return "";
  return '<section class="branch-detail"><ul class="lines"><li>' + esc(b.near) + "</li><li>운영 " + esc(b.hours) + '</li><li>전화 <a href="tel:' + esc(b.phone.replace(/\s/g, "")) + '">' + esc(b.phone) + "</a></li></ul>" +
    '<div class="acts">' + ext(b.branchSource, "공식 지점 안내 ↗", "chip") + "</div><h3>코스와 시간별 1인 요금</h3>" + priceListHTML(b.priceList, false) + '<p class="hint">' + esc(D.massage.notice) + "</p></section>";
}

/* ───────── 숙소에서 여는 ‘푸난몰 안내’ ───────── */
function funanItemHTML(x) {
  const p = place(x.id), c = cover(x.id);
  return '<li class="funan-item"><div class="fi-head">' + (c ? '<img src="' + esc(c.src) + '" alt="" width="96" height="72">' : "") + '<div><small>' + esc(x.where) + "</small><b>" + esc(x.unit) + "</b></div></div><p>" + esc(x.text) + "</p>" +
    (x.history ? '<p class="hint">' + esc(x.history) + "</p>" : "") +
    '<div class="acts tight">' + btn("place", x.id, "장소 보기", "chip") + (p.noRoute ? "" : ext(searchUrl(p.map), ICON.place + "지도", "chip")) +
    (x.online ? ext(x.online[1], esc(x.online[0]) + " ↗ · 인터넷 필요", "chip") : "") + ext(x.source[1], "출처 ↗", "textlink") + "</div>" +
    "</li>";
}
function openFunanGuide() {
  const f = D.guide.funan;
  const near = f.nearby.map(n => { const p = place(n.id), c = cover(n.id);
    return '<li class="funan-item"><div class="fi-head">' + (c ? '<img src="' + esc(c.src) + '" alt="" width="96" height="72">' : "") + "<div><small>" + esc(p.category) + "</small><b>" + esc(p.title) + "</b></div></div><p>" + esc(n.text) + '</p><p class="addr" lang="en">' + esc(p.address) + "</p>" +
      '<div class="acts tight">' + btn("place", n.id, "장소 보기", "chip") + ext(n.walk, ICON.dir + "숙소에서 걸어가기", "chip") + "</div></li>"; }).join("");
  const html = '<div class="pad funan-guide"><h2 id="sheetTitle">푸난몰 안내</h2>' + hotelHTML(true) + '<p class="lead">' + esc(f.lead) + "</p>" +
    '<h3>푸난몰 안</h3><ul class="funan-list">' + f.inside.map(funanItemHTML).join("") + "</ul>" +
    '<h3>푸난몰 밖 · 근처</h3><ul class="funan-list">' + f.outside.map(funanItemHTML).join("") + "</ul>" +
    '<h3>숙소 근처 가볼 곳</h3><ul class="funan-list">' + near + "</ul>" +
    '<p class="hint">' + esc(f.checked) + " 고정 일정은 아니에요. 사진 원문 페이지는 인터넷이 연결돼야 열려요.</p>" +
    '<details class="sources"><summary>옛 매장 기록</summary><ul class="srclist">' + f.historySources.map(([n, u]) => "<li>" + ext(u, esc(n), "textlink") + "</li>").join("") + "</ul></details>" +
    btn("place", "funan", "숙소 상세 보기 ›", "textlink") + "</div>";
  openSheet("푸난몰 안내", html, "funanGuide:");
}

/* ───────── 날짜별 동선지도 ─────────
   지도 바탕·마커·목록은 앱 파일(js/map-base.js·js/vendor/leaflet.js)이라 비행기 모드에서도 열려요. 길찾기만 인터넷이 필요해요.
   선택값(선착장·오전 장소·온실·아침 식당)은 앱의 state.choice 하나를 읽고, 지도에서 바꿔도 같은 곳을 바꿔요. */
const RD = D.route, RP = RD.places;
const MAP_DAYS = { 0: ["d1pm"], 1: ["d2am", "d2pm"], 2: ["d3am", "d3pm"] };
const MAP_CHOICE = { cruise: "@cruise", morning: "@morning", dome: "@dome", breakfast: "@breakfast" };
let mapView = store.get("mapView", { sid: "", near: true, extra: false, views: {} }), dayMap = null, mapSel = "";
function mapSection(sid) { return RD.sections.find(s => s.id === sid); }
function detailOf(k) { return (D.places[k] || CARD[k]) ? k : (RP[k] ? RP[k].detailId : k); }
function routeNode(key) { // "@breakfast" → 가족이 고른(또는 기본) 장소 키. 아직 안 골랐으면 null
  if (key[0] !== "@") return key;
  const r = resolve(key); if (!r.chosen) return null;
  if (key === "@cruise" && r.id === "cruiseOther") return null;
  return RP[r.id] ? r.id : null;
}
function mapPinsFor(sec) {
  const route = [], rows = [];
  let n = 0;
  sec.route.forEach(key => {
    const k = routeNode(key);
    if (!k && key === "@morning") return; // 고르지 않으면 더 숍스에서 엠부로 바로
    n++;
    if (!k) { rows.push({ k: key, mark: "?", pending: true }); route.push(null); return; }
    rows.push({ k, mark: String(n), isRoute: true }); route.push(k);
  });
  const primary = route.filter(Boolean);
  const near = sec.near.filter(k => !primary.includes(k)), extra = sec.extra.filter(k => !primary.includes(k) && !near.includes(k));
  return { rows, route, near, extra };
}
const PENDING = { "@cruise": "리버크루즈 · 바우처에서 운영사와 선착장을 확인해요", "@dome": "가든스 바이 더 베이 · 온실 두 곳 중 한 곳" };
function mapRow(k, mark, kind) {
  const a = RP[k];
  if (!a) return '<div class="maprow pending"><span class="num">?</span><span>' + esc(PENDING[k] || k) + "</span></div>";
  return '<button type="button" class="maprow ' + (kind || "") + '" data-act="mapPick" data-id="' + esc(k) + '"><span class="num' + (kind === "route" ? "" : " dot") + '">' + esc(mark) + "</span><span>" + esc(a.label) + "</span></button>";
}
function mapHTML(sid) {
  const sec = mapSection(sid), day = Number(sid[1]) - 1, slots = MAP_DAYS[day];
  const P = mapPinsFor(sec), ck = sec.choice && MAP_CHOICE[sec.choice];
  const choiceLine = ck ? (() => { const r = resolve(ck), c = D.choices[ck];
    return '<div class="map-choice"><span>' + esc(RD.choices[sec.choice][0]) + ": <b>" + (r.chosen && !(ck === "@cruise" && r.id === "cruiseOther") ? esc(place(r.id).title) + (r.isDefault ? " (기본)" : "") : r.chosen ? esc(place(r.id).title) + " · 바우처 확인" : esc(RD.choices[sec.choice][1] || "아직 고르지 않았어요")) + "</b></span>" + btn("choose", ck, esc(c.pickLabel || "고르기") + " ›", "chip pick-open") + "</div>"; })() : "";
  const near = mapView.near !== false;
  return '<div class="pad daymap" data-sid="' + sid + '"><div class="map-head"><small>' + esc(sec.date + " · " + sec.slot) + "</small><h2 id=\"sheetTitle\">" + esc(sec.title) + "</h2><p>" + esc(sec.blurb) + "</p></div>" +
    (slots.length > 1 ? '<div class="chips map-slots" role="group" aria-label="시간대">' + slots.map(s => btn("mapSlot", s, (s === sid ? "✓ " : "") + esc(mapSection(s).slot), "chip", ' aria-pressed="' + (s === sid) + '"')).join("") + "</div>" : "") +
    choiceLine + '<div class="acts tight">' + btn("mapNear", "", (near ? "✓ " : "") + "주변 핀", "chip", ' aria-pressed="' + near + '"') + btn("mapFit", "", "이 구간 전체 보기", "chip") + "</div>" +
    '<div class="mapbox"><div id="dayMap" data-mount="map" role="region" aria-label="' + esc(sec.date + " " + sec.slot) + ' 동선지도"></div></div>' +
    '<div class="legend"><span><b class="lg route"></b>방문 순서</span><span><b class="lg near"></b>주변·선택</span><span><i class="lg-line"></i>순서 연결선</span><span class="lg-hotel">' + HOUSE_SVG + "숙소(화면 안에 있을 때)</span></div>" +
    '<div id="mapSel" aria-live="polite"></div>' +
    '<h3>방문 순서</h3><div class="maplist">' + P.rows.map(r => r.pending ? mapRow(r.k, "?") : mapRow(r.k, r.mark, "route")).join("") + "</div>" +
    (P.near.length ? '<h3>주변에서 볼 곳</h3><div class="maplist">' + P.near.map((k, i) => mapRow(k, String.fromCharCode(65 + i), "near")).join("") + "</div>" : "") +
    (P.extra.length ? '<details class="extra"' + (mapView.extra ? " open" : "") + ' data-mapextra><summary>참고 장소 더 보기 · ' + P.extra.length + "곳</summary><div class=\"maplist\">" + P.extra.map(k => mapRow(k, "+", "extra")).join("") + "</div></details>" : "") +
    '<p class="credits">지도 데이터 © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a> · ODbL 1.0 · 선은 방문 순서예요. 실제 걷는 길·차량 경로는 ‘길찾기’에서 구글 지도로 확인해요(인터넷 필요). 일부 핀은 건물·거리 대표 위치예요.</p></div>';
}
const MAP_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6.5 9 4l6 2.5L21 4v13.5L15 20l-6-2.5L3 20Z"/><path d="M9 4v13.5M15 6.5V20"/></svg>';
const HOUSE_SVG = '<svg aria-hidden="true" viewBox="0 0 32 32" width="18" height="18"><path fill="#172c49" stroke="#fff" stroke-width="1.8" stroke-linejoin="round" d="M1.8 14.2 16 2l14.2 12.2-3.5 1.4v9.7h-7.1L16 30l-3.7-4.7H5.3v-9.7z"/><path fill="#fff" d="m8.4 14.2 7.6-6.6 7.6 6.6v7.3h-5v-5.4h-5.2v5.4h-5z"/></svg>';
function openDayMap(sid) {
  if (!mapSection(sid)) return;
  mapView.sid = sid; store.set("mapView", mapView); mapSel = "";
  openSheet("동선지도", mapHTML(sid), "dayMap:" + sid);
}
function openDayMapForDay(di) {
  const slots = MAP_DAYS[di]; if (!slots) return;
  const last = mapView.sid && slots.includes(mapView.sid) ? mapView.sid : slots[0];
  openDayMap(last);
}
/* Leaflet·바탕 지도는 처음 지도를 열 때만 읽어요(설치하면 미리 저장돼요) */
function loadAsset(src, css) {
  return new Promise((res, rej) => {
    if (document.querySelector((css ? 'link[href="' : 'script[src="') + src + '"]')) return res();
    const el = css ? Object.assign(document.createElement("link"), { rel: "stylesheet", href: src }) : Object.assign(document.createElement("script"), { src });
    el.onload = res; el.onerror = rej; document.head.appendChild(el);
  });
}
async function mountMap() {
  const box = $("#dayMap"), wrap = box && box.closest(".daymap"); if (!box) return;
  try { await Promise.all([loadAsset("css/leaflet.css", true), loadAsset("js/vendor/leaflet.js"), loadAsset("js/map-base.js")]); }
  catch { box.innerHTML = '<p class="empty">지도 파일을 열지 못했어요. 인터넷에 연결해 앱을 한 번 열면 다음부터 오프라인에서도 열려요.</p>'; return; }
  if (!$("#dayMap") || $("#dayMap") !== box) return; // 그사이 다른 화면으로 바뀌었어요
  const sid = wrap.dataset.sid, sec = mapSection(sid), P = mapPinsFor(sec), near = mapView.near !== false;
  if (dayMap) { try { dayMap.remove(); } catch { /* 이미 지워졌어요 */ } }
  const map = L.map(box, { zoomControl: true, maxZoom: 19, minZoom: 11, zoomSnap: .25, zoomAnimation: false, attributionControl: false, preferCanvas: true });
  dayMap = map;
  const pal = { water: ["#c6e4ec", 1], park: ["#dbe9dc", 1], waterline: ["#91c5d2", 2], road: ["#c5c7c2", 1.25], rail: ["#8794a3", 2] };
  for (const cat of ["park", "water", "road", "waterline", "rail"]) {
    const line = cat !== "park" && cat !== "water", style = { stroke: line, weight: pal[cat][1], color: pal[cat][0], fill: !line, fillColor: pal[cat][0], fillOpacity: 1, interactive: false };
    const arr = SG_MAP_BASE[cat].map(path => path.map(pt => [pt[1], pt[0]]));
    if (line) L.polyline(arr, style).addTo(map); else L.polygon(arr.map(p => [p]), style).addTo(map);
  }
  L.control.scale({ imperial: false, position: "bottomleft" }).addTo(map);
  // 순서선: 고르지 않은 자리(?)에서 끊어요
  const lines = []; let part = [];
  P.route.forEach(k => { if (!k) { if (part.length > 1) lines.push(part); part = []; return; } part.push([RP[k].lat, RP[k].lon]); });
  if (part.length > 1) lines.push(part);
  lines.forEach(ln => { L.polyline(ln, { color: "white", weight: 7, opacity: .95, interactive: false }).addTo(map); L.polyline(ln, { color: "#304cb2", weight: 3, dashArray: "6 6", interactive: false }).addTo(map); });
  // 고르기 전 두 갈래(선착장·온실)는 점선으로만
  if (near) {
    if (sid === "d1pm" && !routeNode("@cruise")) ["cruiseWaterB", "cruiseSRC"].forEach(k => L.polyline([[RP.jumbo.lat, RP.jumbo.lon], [RP[k].lat, RP[k].lon]], { color: "#956f22", weight: 2.7, dashArray: "2 7", interactive: false }).addTo(map));
    if (sid === "d2pm" && !routeNode("@dome")) ["cloud", "flower"].forEach(k => L.polyline([[RP.gallery.lat, RP.gallery.lon], [RP[k].lat, RP[k].lon], [RP.jurassic.lat, RP.jurassic.lon]], { color: "#956f22", weight: 2.7, dashArray: "2 7", interactive: false }).addTo(map));
  }
  const pins = [];
  P.rows.forEach(r => { if (!r.pending) pins.push([r.k, r.mark, true]); });
  if (near) P.near.forEach((k, i) => pins.push([k, String.fromCharCode(65 + i), false]));
  if (mapView.extra) P.extra.forEach(k => pins.push([k, "+", false]));
  const bounds = [], groups = new Map();
  pins.forEach(([k, mark, isRoute]) => { const a = RP[k], ll = [a.lat, a.lon], key = ll.join(","); if (!P.extra.includes(k)) bounds.push(ll); if (!groups.has(key)) groups.set(key, []); groups.get(key).push({ k, mark, isRoute, ll }); });
  for (const g of groups.values()) {
    const o = g[0], names = g.map(x => RP[x.k].label).join(" · ");
    const m = L.marker(o.ll, { title: names, alt: names, keyboard: true, zIndexOffset: o.isRoute ? 250 : 0, icon: L.divIcon({ className: "", html: '<span class="pin ' + (o.isRoute ? "" : "opt") + '">' + esc(o.mark) + (g.length > 1 ? "<i>" + g.length + "</i>" : "") + "</span>", iconSize: o.isRoute ? [30, 30] : [22, 22], iconAnchor: o.isRoute ? [15, 15] : [11, 11] }) }).addTo(map);
    m.on("click", () => { if (g.length === 1) mapPick(o.k); else { const w = document.createElement("div"); w.className = "pin-group"; w.innerHTML = "<b>같은 건물·구역</b>" + g.map(x => mapRow(x.k, x.mark, x.isRoute ? "route" : "near")).join(""); L.popup().setLatLng(o.ll).setContent(w).openOn(map); } });
  }
  // 숙소: 집 모양 기준점. 지도 화면 안에 있을 때만 보이고, 번호·연결선·처음 보이는 범위에는 넣지 않아요.
  const H = RD.referenceHotel, hp = L.latLng(H.lat, H.lon);
  const hm = L.marker(hp, { title: H.label, alt: H.label, zIndexOffset: 600, icon: L.divIcon({ className: "hotel-marker", html: '<span class="hotel-symbol">' + HOUSE_SVG.replace('width="18" height="18"', 'width="30" height="30"') + "</span>", iconSize: [30, 30], iconAnchor: [15, 26] }) });
  hm.on("click", () => { const w = document.createElement("div"); w.className = "hotel-popup"; w.innerHTML = "<b>" + esc(H.label) + "</b><small>" + esc(H.address) + "</small>"; const b = document.createElement("button"); b.type = "button"; b.className = "chip"; b.dataset.act = "funanGuide"; b.textContent = "숙소 안내 열기"; w.appendChild(b); L.popup({ autoPan: false }).setLatLng(hp).setContent(w).openOn(map); });
  const showHotel = () => { const v = map.getBounds().contains(hp); if (v && !map.hasLayer(hm)) hm.addTo(map); if (!v && map.hasLayer(hm)) hm.remove(); box.dataset.hotel = v ? "1" : "0"; };
  const saved = (mapView.views || {})[sid];
  let userMoved = !!saved; // 손으로 옮기거나 확대한 뒤에만 그 위치를 기억해요
  ["pointerdown", "wheel", "keydown"].forEach(ev => box.addEventListener(ev, () => { userMoved = true; }, { passive: true }));
  map.on("moveend zoomend resize", () => { showHotel(); if (!userMoved) return; const c = map.getCenter(); mapView.views = { ...(mapView.views || {}), [sid]: [c.lat, c.lng, map.getZoom()] }; store.set("mapView", mapView); });
  mountMap.fit = () => { const pts = bounds.slice(); if (mapView.extra) pts.push(...P.extra.map(k => [RP[k].lat, RP[k].lon])); if (pts.length) map.fitBounds(L.latLngBounds(pts), { padding: [36, 36], maxZoom: pts.length > 1 ? 17 : 16.5, animate: false }); };
  if (saved) map.setView([saved[0], saved[1]], saved[2], { animate: false }); else mountMap.fit();
  showHotel();
  setTimeout(() => { try { map.invalidateSize(); if (!saved) mountMap.fit(); showHotel(); } catch { /* 지도 화면이 닫혔어요 */ } }, 60);
  if (mapSel) mapPick(mapSel, true);
  window.addEventListener("orientationchange", () => setTimeout(() => { if (dayMap === map) { map.invalidateSize(); showHotel(); } }, 300), { once: true });
}
function mapPick(k, quiet) {
  const a = RP[k], box = $("#mapSel"); if (!a || !box) return;
  mapSel = k;
  const did = detailOf(k), p = place(did), url = "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(a.search);
  const dir = "https://www.google.com/maps/dir/?api=1&destination=" + encodeURIComponent(a.search);
  const official = k === "cruiseWaterB" && a.officialMap ? ext(a.officialMap, "운영사 지도 ↗", "chip") : "";
  box.innerHTML = '<div class="mapsel"><b>' + esc(a.label) + "</b>" + (a.note ? "<p>" + esc(a.note) + "</p>" : "") + (p.address ? '<p class="addr" lang="en">' + esc(p.address) + "</p>" : "") +
    '<div class="acts tight">' + btn("place", did, "장소 보기", "chip") + ext(dir, ICON.dir + "길찾기", "chip") + ext(url, ICON.place + "구글 지도", "chip") + official + '</div><p class="hint">길찾기는 인터넷이 필요해요. 핀을 보는 것만으로 방문·예약 상태는 바뀌지 않아요.</p></div>';
  if (!quiet && dayMap) { try { dayMap.closePopup(); dayMap.panTo([a.lat, a.lon], { animate: false }); } catch { /* 그대로 */ } box.scrollIntoView({ block: "nearest" }); }
}

/* ───────── 후속 01: 리틀인디아 선택 관광지 세 곳 · 무스타파 선물과 층별 안내 ─────────
   세 곳은 3일차 아침 아래 ‘리틀인디아의 다른 선택’과 오전 지도 주변 핀에서만 열려요. 시각·순번·다녀왔어요 표시는 없어요. */
const LI = Object.fromEntries(D.li.places.map(p => [p.id, p]));
function liHTML(id) {
  const p = LI[id]; if (!p) return "";
  const src = p.sources.map(k => D.li.officialSources[k]).filter(Boolean);
  return '<section class="li-detail"><p class="tag-opt">선택 관광지 · 시간은 정하지 않았어요</p>' +
    "<h3>역사</h3>" + p.history.map(x => "<p>" + esc(x) + "</p>").join("") +
    '<h3>눈여겨볼 점</h3><p class="look">' + esc(p.look) + "</p>" +
    "<h3>어느 동선에서 들를까요?</h3><p>" + esc(p.routeTip) + "</p>" +
    "<h3>방문할 때</h3><p>" + esc(p.visit) + "</p><p>" + esc(p.access) + "</p>" +
    '<details class="sources"><summary>출처 ' + src.length + "건 · 확인일 " + esc(D.li.asOf) + '</summary><ul class="srclist">' + src.map(([n, u]) => "<li>" + ext(u, esc(n), "textlink") + "</li>").join("") + '</ul><p class="hint">링크는 인터넷이 연결돼야 열려요.</p></details></section>';
}
function mustafaShopHTML() {
  const m = D.mustafaShop, S = m.sources;
  const main = ["작은 카야잼", "킨더 해피히포", "프리마 테이스트 칠리크랩 소스"];
  const item = x => '<li><b>' + esc(x.name) + "</b><span>" + esc(x.copy) + '</span><small>근거 ' + esc(x.evidence) + "</small></li>";
  const first = m.products.filter(x => main.includes(x.name)), rest = m.products.filter(x => !main.includes(x.name));
  return '<section class="mustafa-shop"><h3>' + esc(m.sectionTitle) + '</h3><p class="opinion"><b>' + esc(m.evidenceLabel) + "</b> " + esc(m.intro) + "</p>" +
    '<ul class="gifts">' + first.map(item).join("") + "</ul>" +
    '<details class="more-gifts"><summary>다른 후보 ' + rest.length + "가지 더 보기</summary><ul class=\"gifts\">" + rest.map(item).join("") + "</ul></details>" +
    '<p class="hint">' + esc(m.stockNote) + " 가격과 재고는 적지 않았어요.</p>" +
    "<h3>" + esc(m.floorTitle) + '</h3><p class="opinion"><b>[방문자 의견] 2026년 방문 후기 기준</b> ' + esc(m.floorNote) + "</p>" +
    '<table class="floors"><tbody>' + m.floors.map(f => '<tr class="' + (/^L[12]$/.test(f.floor) ? "key" : "") + '"><th>' + esc(f.floor) + "</th><td>" + esc(f.copy) + "<small>근거 " + esc(f.evidence) + "</small></td></tr>").join("") + "</tbody></table>" +
    '<h3>매장 안에서 찾기</h3><p><span class="asof">방문 당시 정보 · 2026년 9월</span> ' + esc(m.sectionHint) + ' <small class="ev">(' + esc(m.sectionHintEvidence) + ")</small></p>" +
    '<details class="sources"><summary>방문 후기 ' + Object.keys(S).length + "건 · 쪽수는 PDF 첫 페이지를 1쪽으로 셌어요</summary><ul class=\"srclist\">" +
    Object.entries(S).map(([k, s]) => "<li><b>" + esc(k) + "</b> " + esc(s.date) + " · " + esc(s.author) + " · " + esc(s.publisher) + " · 「" + esc(s.title) + "」 · " + s.pdfPages + "쪽</li>").join("") +
    (m.earlierSources || []).map(([n, u]) => "<li>" + ext(u, "이전 자료 · " + esc(n), "textlink") + "</li>").join("") + "</ul></details></section>";
}
