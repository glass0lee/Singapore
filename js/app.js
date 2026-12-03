/* 싱가포르 가족 여행수첩 — 화면. 홈(숙소·다음 일정·1A 하루 수첩) · 장소 · 식당 · 바우처 · 설정 */
"use strict";
const NAV = [["places", "장소"], ["food", "식당"], ["home", "홈"], ["wallet", "바우처"], ["settings", "설정"]];
const HOTEL_COPY = "lyf Funan Singapore, 67 Hill Street, #04-01, Singapore 179370";

/* ───────── 공통 조각 ───────── */
const btn = (act, id, label, cls, extra) => '<button type="button" class="' + (cls || "btn") + '" data-act="' + act + '" data-id="' + esc(id) + '"' + (extra || "") + ">" + label + "</button>";
const ext = (url, label, cls) => '<a class="' + (cls || "btn") + '" href="' + esc(url) + '" target="_blank" rel="noopener">' + label + "</a>";
let toastTimer;
function toast(m) { const a = $("#toast"), host = $("#sheet").open ? $("#sheet") : document.body; if (a.parentNode !== host) host.appendChild(a); a.textContent = m; a.classList.add("on"); clearTimeout(toastTimer); toastTimer = setTimeout(() => { a.classList.remove("on"); a.textContent = ""; }, 2600); }
async function copyText(text, done) {
  try { if (!navigator.clipboard) throw 0; await navigator.clipboard.writeText(text); toast(done); return; } catch { /* 아래 방법으로 다시 */ }
  const t = document.createElement("textarea"); t.value = text; t.setAttribute("readonly", ""); t.style.position = "fixed"; t.style.opacity = "0"; document.body.appendChild(t); t.select();
  let ok = false; try { ok = document.execCommand("copy"); } catch { /* 지원하지 않는 브라우저 */ } t.remove();
  if (ok) toast(done);
  else openSheet("주소", '<div class="pad"><h2>길게 눌러 복사하세요</h2><textarea class="copybox" rows="4" readonly>' + esc(text) + "</textarea></div>");
}
function photoBox(c, p, cls) {
  return c ? '<img class="' + (cls || "") + '" src="' + esc(c.src) + '" alt="">' : '<span class="nophoto ' + (cls || "") + '" aria-hidden="true">' + ICON[p.icon] + "</span>";
}
function creditHTML(c) {
  if (!c) return "";
  if (c.web) return '<p class="credit">' + esc(c.web.caption) + ' · <a href="' + esc(c.web.page) + '" target="_blank" rel="noopener">사진 · ' + esc(c.web.credit) + "</a>" + (c.web.license ? ' · <a href="' + esc(c.web.licenseUrl) + '" target="_blank" rel="noopener">' + esc(c.web.license) + "</a> · 크기 조정" : "") + "</p>";
  return '<p class="credit">' + esc(c.caption) + " · 가족 책 사진</p>";
}
const timeText = e => (e.date !== D.days[e.day].date ? T.shortDate(e.date) + " " : "") + T.clock(e);
const whenText = e => T.dateLabel(e.date) + " · " + T.clock(e) + " 예정";

/* ───────── 홈: 숙소 ───────── */
function hotelHTML() {
  return '<section class="hotel" aria-label="우리 숙소"><div class="hotel-main"><span class="hotel-ic" aria-hidden="true">' + ICON.hotel + '</span><div><b>우리 숙소 · 리프 푸난 싱가포르</b><address>67 Hill Street, #04-01, Singapore 179370</address></div></div>' +
    '<div class="hotel-act">' + btn("copyHotel", "", ICON.copy + "주소 복사", "chip") + ext(searchUrl(place("funan").map), ICON.place + "지도 열기", "chip") + "</div></section>";
}

/* ───────── 홈: 실제 시각에 맞는 다음 일정 ───────── */
function heroHTML() {
  const t = now(), st = T.status(EVENTS, t), w = T.wall(t);
  const clockLine = '<p class="clockline">' + ICON.clock + "<span>지금 싱가포르 " + w.m + "월 " + w.d + "일 " + T.DOW[w.dow] + "요일 " + w.time + (testNow !== null ? ' · <b class="teststamp">시험용 시각</b>' : "") + "</span></p>";
  if (st.kind === "done") {
    return clockLine + '<section class="hero done" id="hero" data-state="done"><div class="hero-head"><span>' + ICON.check + '여행 일정을 마쳤어요</span></div><div class="hero-sum"><p class="hero-desc">나흘 동안의 싱가포르 가족 여행을 모두 마쳤어요. 아래 날짜를 눌러 다녀온 곳을 다시 볼 수 있어요.</p></div></section>';
  }
  const e = st.next, v = eventView(e), c = cover(v.r.id), route = nextRoute(e);
  const head = st.kind === "before" ? "첫 일정" : st.kind === "rest" ? st.rest.restUntil + "까지 휴식" : state.kid ? "다음에 갈 곳" : "다음 일정";
  const badge = st.kind === "before" ? e.date.slice(0, 4) + "년 " + T.dateLabel(e.date) : st.kind === "rest" ? "휴식 " + st.minutes + "분 남음" : T.eta(st.minutes);
  const restLine = st.kind === "rest" ? '<p class="hero-rest">지금은 숙소에서 쉬는 시간이에요. ' + st.rest.restUntil + "까지 쉬고, 다음은 <b>" + esc(timeText(e) + " " + v.title) + "</b>이에요.</p>" : "";
  const sameDay = e.date === w.date;
  const big = (sameDay ? "" : T.shortDate(e.date) + " ") + T.clock(e);
  const go = route ? ext(route.url, ICON.dir + "다음 장소 길찾기", "btn primary wide") : btn("event", e.id, ICON.plane + "탑승권·터미널 안내 보기", "btn primary wide");
  return clockLine + '<section class="hero" id="hero" data-state="' + st.kind + '" data-next="' + e.id + '" data-place="' + v.r.id + '">' +
    '<div class="hero-head"><span>' + ICON.place + esc(head) + '</span><strong class="eta">' + esc(badge) + "</strong></div>" + restLine +
    '<button type="button" class="hero-face' + (c ? "" : " plain") + '" data-act="event" data-id="' + e.id + '" aria-label="' + esc(v.title) + ' 장소 안내 열기">' + photoBox(c, v.p, "hero-img") +
    '<span class="hero-shade"></span><span class="hero-hint">장소 안내 ›</span></button>' +
    '<div class="hero-sum"><p class="hero-time"><time id="heroTime">' + esc(big) + '</time><span>' + esc(whenText(e)) + "</span></p>" +
    '<h2 class="hero-name"><button type="button" data-act="event" data-id="' + e.id + '" id="heroName">' + esc(v.title) + "</button></h2>" +
    '<p class="hero-desc" id="heroDesc">' + esc(v.desc) + "</p>" + (v.r.choiceKey && !v.r.chosen ? '<p class="hero-note">' + esc(v.note) + " · 눌러서 가족이 갈 곳을 골라요.</p>" : "") + go +
    (route ? '<p class="hero-foot">현재 위치에서 출발해요 · ' + (route.mode ? MODE_KO[route.mode] + " 경로" : "구글 지도에서 이동수단을 골라요") + "</p>" : "") + "</div></section>";
}

/* ───────── 홈: 1A 폴라로이드 하루 수첩 ───────── */
const ARROW = '<svg class="pen-arrow" viewBox="0 0 90 32" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M3 2q8 23 28 16t36-2l12 3m-5-6 6 6-9 3"/></svg>';
function sceneryHTML(di) {
  const keys = D.dayArt[di].map(k => (k === "@park" ? (state.choice.park === "zoo" ? "rhino" : state.choice.park === "river" ? "panda" : "") : k)).filter(Boolean);
  return keys.length ? '<div class="scenery" aria-hidden="true">' + keys.map(k => D.art.places[k].replace(/ role="img" aria-label="[^"]*"/, "")).join("") + "</div>" : "";
}
function legButtonHTML(l, stops, i) {
  const to = EV[l.destination], adjacent = stops[i + 1] && stops[i + 1].id === l.destination, k = KIND[l.kind];
  const label = legLabel(l) + (adjacent ? "" : " · " + timeText(to) + " " + eventView(to).title.split(" · ")[0]);
  return '<div class="album-leg">' + ARROW + '<button type="button" class="via' + (state.legDone[l.id] ? " done" : "") + '" data-act="leg" data-id="' + l.id + '" aria-label="' + esc(eventView(EV[l.origin]).title + "에서 " + eventView(to).title + "까지 " + legLabel(l) + " 이동 안내") + '">' +
    ICON[k[1]] + "<span>" + esc(label) + "</span>" + (state.legDone[l.id] ? '<i class="tick">✓ 확인</i>' : "") + '<b aria-hidden="true">›</b></button></div>';
}
function dayHTML(di, nextId) {
  const day = D.plan[di], info = D.days[di];
  const rows = day.stops.map((s, i) => {
    const e = EV[s.id], v = eventView(e), c = cover(v.r.id), isNext = s.id === nextId, opt = D.optional[s.id];
    const legs = day.legs.filter(l => l.origin === s.id).map(l => legButtonHTML(LEG[l.origin + ">" + l.destination], day.stops, i)).join("");
    return '<section class="snap-row' + (i % 2 ? " flip" : "") + (isNext ? " is-next" : "") + '" id="ev-' + s.id + '">' +
      '<button type="button" class="stop" data-act="event" data-id="' + s.id + '" aria-label="' + esc(timeText(e) + " " + v.title + (isNext ? " · 다음 일정" : "") + " · 장소 안내") + '">' +
      '<span class="instant"><span class="instant-photo">' + photoBox(c, v.p) + '</span><span class="instant-note">' + pen(v.memo, "note") + "</span></span>" +
      '<span class="album-caption">' + (isNext ? '<em class="nextflag">▶ 다음 일정</em>' : "") + "<time>" + esc(timeText(e)) + "</time><strong>" + esc(v.title) + "</strong>" +
      (v.note ? "<small>" + esc(v.note) + "</small>" : "") + (state.kid && v.question ? '<small class="kidq">' + esc(v.question) + "</small>" : "") +
      (state.visited[s.id] ? '<small class="visited">✓ 다녀왔어요</small>' : "") + '<span class="temp" aria-hidden="true">' + ICON[v.p.icon] + "</span></span></button>" +
      (opt ? '<div class="optional"><small>' + esc(opt.label) + "</small>" + opt.places.map(id => btn("place", id, esc(place(id).title), "optlink")).join("") + "</div>" : "") + legs + "</section>";
  }).join("");
  return '<article class="notebook instant-book" id="day-' + (di + 1) + '" aria-label="' + (di + 1) + "일차 " + esc(info.long) + '"><header><div class="date"><b>' + (di + 1) + "일차</b><span>" + esc(info.long) + " · " + esc(info.scene) + "</span></div>" +
    '<h2 class="daytitle">' + pen(info.title, "title") + "</h2>" + sceneryHTML(di) + "</header>" + rows + "</article>";
}
function activeDay() {
  const st = T.status(EVENTS, now());
  if (st.kind === "done") return 3;
  const today = T.wall(now()).date, i = D.days.findIndex(d => d.date === today);
  return i >= 0 ? i : Math.min(3, st.next.day);
}
function kidPlayHTML(di) {
  const k = D.dayArt[di][0], key = k === "@park" ? (state.choice.park === "zoo" ? "rhino" : state.choice.park === "river" ? "panda" : "") : k;
  if (!key) return '<p class="rule">4일차에 갈 공원을 고르면 그곳의 동물 색칠 그림이 열려요.</p>';
  return '<button type="button" class="play" data-act="color" data-id="' + key + '"><span aria-hidden="true">' + D.art.places[key] + "</span><b>" + esc(/aria-label="([^"]*)"/.exec(D.art.places[key])[1]) + "<small>눌러서 색칠하기</small></b><i aria-hidden=\"true\">›</i></button>";
}
const heroKey = () => { const st = T.status(EVENTS, now()); return st.kind + (st.next && st.kind !== "done" ? st.next.id : "") + "@" + T.wall(now()).time; };
function renderHome() {
  lastHeroKey = heroKey();
  const day = state.day === null ? activeDay() : state.day, st = T.status(EVENTS, now()), nextId = st.kind === "done" ? "" : st.next.id;
  const tabs = '<div class="daytabs" role="group" aria-label="날짜 선택">' + D.days.map((d, i) => '<button type="button" data-act="day" data-id="' + i + '" aria-pressed="' + (!state.allDays && day === i) + '">' + (i + 1) + "일차<small>" + d.tab + "</small></button>").join("") + "</div>";
  const books = state.allDays ? D.days.map((_, i) => dayHTML(i, nextId)).join("") : dayHTML(day, nextId);
  $("#content").innerHTML = hotelHTML() + '<div id="heroBox">' + heroHTML() + "</div>" +
    '<div class="sechead"><h2>' + (state.kid ? "우리 가족 여행" : "가족 여행 일정") + "</h2>" + btn("allDays", "", (state.allDays ? "✓ " : "") + "4일 전체 보기", "chip", ' aria-pressed="' + state.allDays + '"') + "</div>" + tabs +
    (state.kid && !state.allDays ? kidPlayHTML(day) : "") + '<div id="books">' + books + "</div>";
}

/* ───────── 장소·식당 탭 ───────── */
function listHTML() {
  const food = state.tab === "food", chips = food ? ["전체", "식사", "음료·간식"] : ["전체", "관광·탈것", "쇼핑·편의"];
  const hits = searchPlaces(state.q);
  let ids = (hits || LISTED).filter(id => (categoryOf(id) === 2) === food);
  if (!hits) ids = ids.filter(id => !place(id).searchOnly);
  if (state.filter) ids = ids.filter(id => (food ? (isSnack(id) ? 2 : 1) : categoryOf(id) === 3 ? 2 : 1) === state.filter);
  const other = hits ? hits.filter(id => (categoryOf(id) === 2) !== food) : [];
  const card = id => { const p = place(id), c = cover(id); return '<button type="button" class="card" data-act="place" data-id="' + id + '">' + photoBox(c, p, "card-img") + "<span><small>" + esc(p.category) + "</small><b>" + esc(p.title) + "</b><i>" + esc(p.english) + "</i></span></button>"; };
  return (ids.map(card).join("") || '<p class="empty">찾는 곳이 없어요. 한글·영문 이름이나 주소로 다시 찾아보세요.</p>') +
    (other.length ? '<h3 class="sub">' + (food ? "장소" : "식당") + " 탭에서 찾은 곳</h3>" + other.map(card).join("") : "");
}
function renderList() {
  const food = state.tab === "food", chips = food ? ["전체", "식사", "음료·간식"] : ["전체", "관광·탈것", "쇼핑·편의"];
  $("#content").innerHTML = '<h1 class="pagetitle">' + (food ? "식당" : "장소") + '</h1><label class="search"><span class="sr">' + (food ? "식당" : "장소") + ' 찾기</span><input id="q" type="search" inputmode="search" autocomplete="off" placeholder="' + (food ? "예: 사테, Chilli Crab, 밀크티" : "예: 모노레일, Bugis, 토끼, 179370") + '" value="' + esc(state.q) + '"></label>' +
    '<div class="chips" role="group" aria-label="분류">' + chips.map((c, i) => btn("filter", i, (state.filter === i ? "✓ " : "") + c, "chip", ' aria-pressed="' + (state.filter === i) + '"')).join("") + '</div><div id="list" class="cards">' + listHTML() + "</div>";
}

/* ───────── 상세 화면(시트) ───────── */
let sheetStack = [], pageScroll = 0; // [종류, 내용, 꼬리표] — 같은 꼬리표를 다시 열면 그 자리에서 바꿔 그려요
function openSheet(kind, html, tag) {
  const dlg = $("#sheet");
  if (!dlg.open) { pageScroll = window.scrollY; sheetStack = []; }
  const top = sheetStack[sheetStack.length - 1], same = tag && top && top[2] === tag;
  const keep = same ? $("#sheetBody").scrollTop : 0;
  if (same) sheetStack[sheetStack.length - 1] = [kind, html, tag]; else if (tag !== false) sheetStack.push([kind, html, tag || ""]);
  $("#sheetKind").textContent = kind; $("#sheetBody").innerHTML = html;
  if (!dlg.open) dlg.showModal();
  $("#sheetBody").scrollTop = keep;
}
/* 선택·확인 표시가 바뀌면 맨 위 상세를 꼬리표로 다시 그려요 */
function reopenTop() {
  const top = sheetStack[sheetStack.length - 1]; if (!top || !top[2]) return;
  const [type, ...rest] = top[2].split(":"), id = rest.join(":");
  ({ event: openEvent, place: openPlace, leg: openLeg, slot: openSlot })[type]?.(id);
}
function closeSheet() { const dlg = $("#sheet"); if (dlg.open) dlg.close(); }
function backSheet() {
  sheetStack.pop();
  if (!sheetStack.length) return closeSheet();
  const [kind, html] = sheetStack[sheetStack.length - 1];
  openSheet(kind, html, false);
}
function albumHTML(targets, title) {
  const rows = famRows(targets); if (!rows.length) return "";
  const key = targets.join(",");
  return '<section class="album"><h3>' + esc(title || "책에서 본 모습") + " <small>" + rows.length + "장 · 이 휴대폰에만 있어요</small></h3><div class=\"album-row\">" +
    rows.map((r, i) => '<button type="button" class="thumb" data-act="photo" data-id="' + esc(key + "#" + i) + '" aria-label="' + esc(r.caption) + ' 크게 보기"><img src="' + famUrl(r.id) + '" alt="" width="' + r.width + '" height="' + r.height + '" loading="lazy"><span>' + esc(r.caption) + "</span></button>").join("") + "</div></section>";
}
function foodHTML(id) {
  const f = D.food[id], cm = D.food.common; if (!f) return "";
  return '<section class="food"><h3>대표 메뉴</h3><ul class="menu">' + f.menu.map(([ko, en]) => "<li><b>" + esc(ko) + '</b><span lang="en">' + esc(en) + "</span></li>").join("") + "</ul>" +
    (f.easy ? "<h3>부모님과 아이가 먹기 쉬운 음식</h3><p>" + esc(f.easy) + "</p>" : "") +
    '<h3>직원에게 보여 줄 영어 주문문</h3><div class="says">' + [...f.say, ...cm.say.filter(s => !f.say.includes(s))].map(s => '<button type="button" class="say" lang="en" data-act="say" data-id="' + esc(s) + '">' + esc(s) + "</button>").join("") + '</div><p class="hint">' + esc(cm.tip) + " 문장을 누르면 화면 가득 크게 보여요.</p></section>";
}
function shopsHTML(id) {
  const pet = D.petShops.filter(s => id === "pets" || s.where === id);
  let h = "";
  if (pet.length) h += '<section class="shops"><h3>토끼용품점</h3>' + pet.map(s => '<div class="shop"><b>' + esc(s.label) + '</b><span lang="en">' + esc(s.english) + "</span>" + ext(searchUrl(s.map), "지도", "chip") + "</div>").join("") + '<p class="say-inline" lang="en">Do you have toys for rabbits?</p></section>';
  if (id === "massage") h += '<section class="shops"><h3>동선 주변 매장</h3>' + D.massageShops.map(s => '<div class="shop"><b>' + esc(s.label) + "</b>" + ext(searchUrl(s.map), "지도", "chip") + "</div>").join("") + '<p class="hint">위치만 안내해요. 가족 일정이나 예약에는 넣지 않았어요.</p></section>';
  return h;
}
function placeBody(id, e) {
  const p = place(id), kidKey = D.coloring[id];
  const actions = p.map ? '<div class="acts">' + (p.noMap ? "" : ext(dirUrl("", p.map, ""), ICON.dir + "여기로 길찾기", "btn primary")) + ext(searchUrl(p.map), ICON.place + "지도에서 보기") +
    btn("copy", (p.english ? p.english.split(" / ")[0] : p.title) + (p.address ? ", " + p.address : ""), ICON.copy + "영문 이름·주소 복사") + "</div>" : "";
  return (p.english ? '<p class="english" lang="en">' + esc(p.english) + "</p>" : "") + (p.address ? '<p class="addr" lang="en">' + esc(p.address) + "</p>" : "") + actions +
    foodHTML(id) + shopsHTML(id) + (kidKey && state.kid ? '<button type="button" class="play" data-act="color" data-id="' + kidKey + '"><span aria-hidden="true">' + D.art.places[kidKey] + "</span><b>색칠하기<small>눌러서 색을 칠해요</small></b><i aria-hidden=\"true\">›</i></button>" : "") +
    albumHTML(p.albums);
}
function choiceHTML(r) {
  if (!r.choiceKey) return "";
  const c = D.choices[r.picker], cur = state.choice[c.state] || "";
  return '<section class="choose" aria-label="' + esc(c.label) + '"><h3>' + esc(c.label) + "</h3><p class=\"hint\">" + (cur ? "가족이 고른 곳이에요. 바꾸면 사진·길찾기·" + (c.state === "park" ? "점심 식당" : "이동") + "이 함께 바뀌어요." : "아직 고르지 않았어요. 두 곳 중 한 곳을 고르면 사진·길찾기가 함께 바뀌어요.") + "</p><div class=\"choose-row\">" +
    c.options.map(id => btn("choose", c.state + ":" + id, (cur === id ? "✓ " : "") + esc(place(id).title) + (cur === id ? " · 선택됨" : ""), "pick", ' aria-pressed="' + (cur === id) + '"')).join("") + "</div>" +
    (cur ? btn("choose", c.state + ":", "선택 취소", "textlink") : "") + "</section>";
}
function openEvent(id) {
  const e = EV[id], v = eventView(e), c = cover(v.r.id), p = v.p, flight = p.noMap && /plane|airport/.test(p.icon);
  const cardText = p.adult && !v.r.choiceKey && place(e.place).adult !== v.desc ? (state.kid && p.child ? p.child : p.adult) : "";
  const html = (c ? '<button type="button" class="detail-photo" data-act="photo" data-id="' + esc(p.albums.join(",") + "#0") + '" aria-label="사진 크게 보기"' + (c.fam ? "" : " disabled") + '><img src="' + esc(c.src) + '" alt="' + esc(c.caption) + '"></button>' : '<div class="detail-icon" aria-hidden="true">' + ICON[p.icon] + "</div>") +
    '<div class="pad"><p class="when">' + esc(whenText(e)) + (v.note ? " · " + esc(v.note) : "") + "</p><h2 id=\"sheetTitle\">" + esc(v.title) + "</h2>" + creditHTML(c) +
    '<p class="lead" id="sheetDesc">' + esc(v.desc) + "</p>" + (cardText && cardText !== v.desc ? '<p class="more">' + esc(cardText) + "</p>" : "") +
    choiceHTML(v.r) +
    (flight ? '<p class="rule">공항 안 이동과 탑승은 지도 대신 탑승권의 터미널·탑승구 안내를 따라요.</p><div class="acts">' + btn("tab", "wallet", "바우처에서 탑승권 보기", "btn primary") + "</div>" : "") +
    placeBody(v.r.id, e) +
    '<div class="acts">' + btn("visited", id, (state.visited[id] ? "✓ 다녀왔어요 · 다시 누르면 취소" : "다녀온 곳으로 표시"), "btn" + (state.visited[id] ? " on" : ""), ' aria-pressed="' + !!state.visited[id] + '"') + "</div></div>";
  openSheet("장소 안내", html, "event:" + id);
}
function openPlace(id) {
  const p = place(id), c = cover(id);
  const isChoice = Object.values(D.choices).find(ch => ch.options && ch.options.includes(id));
  const html = (c ? '<button type="button" class="detail-photo" data-act="photo" data-id="' + esc(p.albums.join(",") + "#0") + '" aria-label="사진 크게 보기"' + (c.fam ? "" : " disabled") + '><img src="' + esc(c.src) + '" alt="' + esc(c.caption) + '"></button>' : '<div class="detail-icon" aria-hidden="true">' + ICON[p.icon] + "</div>") +
    '<div class="pad"><p class="when">' + esc(p.category) + "</p><h2 id=\"sheetTitle\">" + esc(p.title) + "</h2>" + creditHTML(c) + '<p class="lead" id="sheetDesc">' + esc(state.kid && p.child ? p.child : p.adult) + "</p>" +
    (isChoice ? choiceHTML({ choiceKey: "x", picker: Object.keys(D.choices).find(k => D.choices[k] === isChoice) }) : "") + placeBody(id) + "</div>";
  openSheet("장소 안내", html, "place:" + id);
}
function openLeg(id) {
  const l = LEG[id], r = legRoute(l), a = eventView(r.from), b = eventView(r.to), k = KIND[l.kind], done = !!state.legDone[id];
  const steps = r.steps.length ? '<ol class="steps">' + r.steps.map((s, i) => '<li><span class="step-ic" aria-hidden="true">' + ICON[MODE_ICON[s.mode]] + "</span><div><b>" + (i + 1) + "단계 · " + MODE_KO[s.mode] + "</b><span>" + esc(s.label) + "</span></div>" + ext(s.url, "지도", "chip") + "</li>").join("") + "</ol>" :
    '<ol class="steps"><li><span class="step-ic" aria-hidden="true">' + ICON[k[1]] + "</span><div><b>" + esc(legLabel(l)) + "</b><span>" + esc(a.title + " → " + b.title) + "</span></div></li></ol>";
  const noMapNote = !r.url && !r.steps.length ? (r.same ? '<p class="rule">가족이 갈 공원을 고르면 공원 안 식당까지의 길이 정해져요.</p>' : '<p class="rule">이 구간은 지도 경로가 정확하지 않아요. 탑승권과 공항·터미널 안내 표지를 따라가세요.</p>' + (/flight|board/.test(l.kind) || l.skipMap ? '<div class="acts">' + btn("tab", "wallet", "바우처에서 탑승권 보기") + "</div>" : "")) : "";
  const html = '<div class="pad leg"><p class="when">' + ICON[k[1]] + esc(legLabel(l)) + (l.duration ? " · 가족 걸음 기준 예상" : "") + "</p>" +
    '<h2 id="sheetTitle" class="fromto"><span><small>출발 · ' + esc(timeText(r.from)) + "</small>" + esc(a.title) + '</span><i aria-hidden="true">↓</i><span><small>도착 · ' + esc(timeText(r.to)) + "</small>" + esc(b.title) + "</span></h2>" +
    '<p class="lead">' + esc(l.note) + "</p><h3>이동 단계</h3>" + steps + noMapNote +
    (r.url ? '<div class="acts">' + ext(r.url, ICON.dir + "구글 지도로 길찾기", "btn primary wide") + "</div>" : "") +
    '<div class="acts">' + btn("legDone", id, done ? "✓ 이동 확인했어요 · 다시 누르면 취소" : "이동 확인 표시하기", "btn" + (done ? " on" : ""), ' aria-pressed="' + done + '"') + "</div></div>";
  openSheet("이동 안내", html, "leg:" + id);
}
/* 사진 넘김·확대(상하이 famViewer 구조) */
function openPhoto(id) {
  const [key, idx] = String(id).split("#"), rows = famRows(key.split(","));
  if (!rows.length) return;
  let i = Math.min(Number(idx) || 0, rows.length - 1);
  const draw = () => { const r = rows[i]; $("#sheetBody").innerHTML = '<div class="viewer"><div class="viewer-scroll" id="viewerScroll"><img id="viewerImg" src="' + famUrl(r.id) + '" alt="' + esc(r.caption) + '" width="' + r.width + '" height="' + r.height + '"></div><p class="viewer-cap"><b>' + esc(r.caption) + "</b> 가족이 가져온 여행책 사진이에요.</p><div class=\"viewer-row\">" +
    btn("photoGo", -1, "◀ 이전", "btn", rows.length > 1 ? "" : " disabled") + '<b aria-live="polite">' + (i + 1) + " / " + rows.length + "</b>" + btn("photoGo", 1, "다음 ▶", "btn", rows.length > 1 ? "" : " disabled") + btn("photoZoom", "", "크게 · 작게", "btn") + "</div></div>"; };
  sheetStack.push(["사진", ""]); $("#sheetKind").textContent = "사진"; draw();
  openPhoto.go = d => { i = (i + d + rows.length) % rows.length; draw(); };
}
/* 색칠(작동 시안의 paintView 구조, 색은 기기에 보관) */
const PALETTE = [["빨강", "#C54839"], ["주황", "#EB8142"], ["노랑", "#F7C94D"], ["연두", "#B1C969"], ["초록", "#43896A"], ["민트", "#80D1BD"], ["하늘", "#8BCBE9"], ["파랑", "#4778BA"], ["남색", "#1B3D65"], ["보라", "#9172BC"], ["분홍", "#E99CA8"], ["갈색", "#98694C"], ["연분홍", "#F4C8CD"], ["살구", "#FFCEA3"], ["레몬", "#FCECA2"], ["연보라", "#CFB9EB"], ["청록", "#328C91"], ["회색", "#9BA8AB"], ["검정", "#30343C"], ["흰색", "#FFFFFF"]];
let paintKey = "", paintColor = 3;
function paintHTML() {
  const mine = state.paint[paintKey] || {}, src = D.art.coloring[paintKey], title = /aria-label="([^"]*)"/.exec(src)[1];
  const svg = src.replace(/<path data-zone="(\d+)" aria-label="([^"]*)" d="([^"]*)" fill="[^"]*"\/>/g, (_, zone, label, d) => '<path tabindex="0" role="button" data-act="paint" data-id="' + zone + '" aria-label="' + label + ' 색칠" d="' + d + '" fill="' + (mine[zone] || "#FFFFFF") + '"/>').replace('role="img"', 'role="group"');
  return '<div class="pad"><h2 id="sheetTitle">' + esc(title) + '</h2><p class="lead">색을 고르고 칠하고 싶은 곳을 톡 눌러요.</p><div class="paint-art">' + svg + '</div><div class="swatches" role="group" aria-label="색 고르기">' +
    PALETTE.map(([name, color], i) => '<button type="button" data-act="swatch" data-id="' + i + '" style="--paint:' + color + '" aria-label="' + name + (i === paintColor ? " · 고른 색" : "") + '" aria-pressed="' + (i === paintColor) + '"><span></span>' + (i === paintColor ? "<i>✓</i>" : "") + "</button>").join("") + '</div><div class="acts">' + btn("paintClear", "", "처음부터 다시 칠하기") + "</div></div>";
}
function openColoring(key) { paintKey = key; openSheet("색칠하기", paintHTML(), "paint:" + key); }

/* ───────── 바우처 ───────── */
const SLOTS = [
  { id: "air-pus", title: "항공 · 부산 왕복 3인", lines: ["가는 편 SQ615 · 2/26(금) 한국 07:45 김해 → 13:35 창이", "오는 편 SQ616 · 3/1(월) 23:25 창이 → 3/2(화) 06:45 김해"], basis: true, tip: "3/1에는 짐 찾기 → 주얼 창이 → 탑승 터미널 순서로 움직여요. 터미널과 탑승구는 탑승권에서 확인해요." },
  { id: "air-icn", title: "항공 · 인천 왕복 4인", lines: ["가는 편 SQ607 · 2/26(금) 한국 08:50 인천 T1 → 14:25 창이", "오는 편 SQ608 · 3/2(화) 00:10 창이 → 07:25 인천 T1"], basis: true, tip: "자정을 넘겨 3월 2일에 출발해요. 3/1에는 짐 찾기 → 주얼 창이 → 탑승 터미널 순서로 움직여요." },
  { id: "hotel", title: "숙소 · 리프 푸난 싱가포르", lines: ["All Together (4 Bedroom) · 3박", "체크인 2/26(금) 15:00부터 · 체크아웃 3/1(월) 12:00까지", "67 Hill Street, #04-01, Singapore 179370"], basis: true, tip: "침대 안전가드는 제공되지 않아요. 체크인할 때 아기용 플레이펜(Playpen)을 요청해요." },
  { id: "jumbo", title: "점보 시푸드 · 2/26(금) 저녁", lines: ["리버사이드 포인트 · 7인"], plan: "예약 예정" },
  { id: "cruise", title: "클락키 리버크루즈 · 2/26(금)", lines: ["포트캐닝 선착장 · 워터비"], plan: "현장 선택" },
  { id: "embu", title: "엠부 뷔페 · 2/27(토) 12:00", lines: ["만다린 오리엔탈 · 7인 좌석·유아 의자 요청"], plan: "예약 예정" },
  { id: "dome", title: "가든스 바이 더 베이 온실 · 2/27(토)", lines: ["클라우드 포레스트 또는 플라워 돔 중 한 곳"], plan: "현장 선택" },
  { id: "wings", title: "윙즈 오브 타임 · 2/28(일) 19:40", lines: ["센토사 비치역 인근 공연장"], plan: "예약 예정" },
  { id: "park", title: "만다이 공원 · 3/1(월)", lines: ["싱가포르 동물원 또는 리버 원더스 중 한 곳"], plan: "현장 선택" },
  { id: "cab", title: "맥시캡 · 3/1(월) 푸난 → 주얼 창이", lines: ["7인·짐·유모차"], plan: "예약 예정" }
];
const slotFiles = id => files.filter(f => f.slot === id);
function slotStatus(s) { const n = slotFiles(s.id).length; return n ? "예약 완료 · 예약서 파일 " + n + "개 보관" : s.basis ? "예약 근거 있음 · 예약서 파일 미등록" : s.plan + " · 예약서 파일 미등록"; }
function renderWallet() {
  $("#content").innerHTML = '<h1 class="pagetitle">바우처</h1><p class="lead">예약서·QR·탑승권 파일은 이 휴대폰 안에만 보관해요. 한 번 넣으면 인터넷 없이 열 수 있어요. <b>저장한 파일 ' + files.length + "개</b></p>" +
    SLOTS.map(s => '<button type="button" class="slot" data-act="slot" data-id="' + s.id + '"><b>' + esc(s.title) + '</b><span class="slot-state" data-has="' + (slotFiles(s.id).length ? 1 : 0) + '">' + (slotFiles(s.id).length ? "✓ " : "") + esc(slotStatus(s)) + "</span><i aria-hidden=\"true\">›</i></button>").join("") +
    '<p class="hint">‘예약 근거 있음’은 가족 인수인계서에 예약이 적혀 있다는 뜻이에요. 예약번호와 예약서 원본은 앱 파일에 들어 있지 않고, 각자 자기 휴대폰에 넣어요.</p>';
}
let pendingDelete = "";
function openSlot(id) {
  const s = SLOTS.find(x => x.id === id), fs = slotFiles(id);
  const html = '<div class="pad"><p class="when">' + esc(slotStatus(s)) + '</p><h2 id="sheetTitle">' + esc(s.title) + "</h2><ul class=\"lines\">" + s.lines.map(l => "<li>" + esc(l) + "</li>").join("") + "</ul>" + (s.tip ? '<p class="rule">' + esc(s.tip) + "</p>" : "") +
    (s.basis ? '<p class="hint">예약 근거: 가족 인수인계서(2026.12.03 개정). 예약번호는 아래 메모에 직접 적어 두세요.</p>' : '<p class="hint">예약 확인서를 아직 확인하지 못한 일정이에요. 예약서를 넣으면 ‘예약 완료’로 바뀌어요.</p>') +
    '<h3>이 휴대폰에 보관한 파일</h3>' + (fs.length ? '<ul class="files">' + fs.map(f => "<li><b>" + esc(f.name) + "</b><span>" + btn("fileOpen", f.id, "열기", "chip") + (pendingDelete === f.id ? btn("fileDelete", f.id, "정말 지우기", "chip danger") : btn("fileAsk", f.id, "지우기", "chip")) + "</span></li>").join("") + "</ul>" : '<p class="empty">아직 넣은 파일이 없어요.</p>') +
    '<div class="acts"><label class="btn primary filebtn">예약서·QR 파일 넣기<input type="file" id="voucherFile" data-slot="' + id + '" accept="application/pdf,image/*" multiple></label></div>' +
    '<h3><label for="memo">메모 (예약번호 등 · 이 휴대폰에만 저장)</label></h3><textarea id="memo" class="copybox" rows="3" data-slot="' + id + '">' + esc(state.memo[id] || "") + "</textarea></div>";
  openSheet("예약 상세", html, "slot:" + id);
}
function openFile(id) {
  const f = files.find(x => x.id === id); if (!f) return;
  const url = URL.createObjectURL(f.blob);
  const body = /^image\//.test(f.type) ? '<div class="viewer"><div class="viewer-scroll zoom-free"><img src="' + url + '" alt="' + esc(f.name) + '"></div></div>' : '<div class="pad"><h2>' + esc(f.name) + '</h2><p class="lead">PDF는 휴대폰의 PDF 보기 앱으로 열어요.</p><div class="acts"><a class="btn primary" href="' + url + '" target="_blank" rel="noopener">파일 열기</a><a class="btn" href="' + url + '" download="' + esc(f.name) + '">내려받기</a></div></div>';
  openSheet("보관한 파일", body);
}

/* ───────── 설정 ───────── */
function renderSettings() {
  const dome = state.choice.dome, park = state.choice.park;
  $("#content").innerHTML = '<h1 class="pagetitle">설정</h1>' +
    '<section class="set"><h2>보기</h2><div class="acts">' + btn("big", "", (state.big ? "✓ 큰 글씨 켜짐" : "큰 글씨 켜기"), "btn" + (state.big ? " on" : ""), ' aria-pressed="' + state.big + '"') + btn("kid", "", (state.kid ? "✓ 아이 보기 켜짐" : "아이 보기 켜기"), "btn" + (state.kid ? " on" : ""), ' aria-pressed="' + state.kid + '"') + '</div><p class="hint">기본·큰 글씨·아이 보기는 모두 같은 일정을 읽어요.</p></section>' +
    '<section class="set"><h2>가족이 고른 곳</h2><ul class="lines"><li>2/27 온실: <b id="setDome">' + (dome ? esc(place(dome).title) : "아직 고르지 않았어요 (두 곳 중 한 곳)") + "</b></li><li>3/1 공원: <b id=\"setPark\">" + (park ? esc(place(park).title) + " · 점심 " + esc(place(D.choices["@meal"].map[park]).title) : "아직 고르지 않았어요 (두 곳 중 한 곳)") + '</b></li></ul><div class="acts">' + btn("event", "d2-07", "온실 고르기") + btn("event", "d4-02", "공원 고르기") + "</div></section>" +
    '<section class="set" id="setOffline"><h2>오프라인 준비</h2><div id="setOfflineBox">' + offlinePanel() + "</div></section>" +
    '<section class="set" id="setFam"><h2>가족 책 사진</h2><p id="famCount"><b>' + (famBlobs.size ? "이 휴대폰에 가져온 가족 책 사진 " + famBlobs.size + "장" : "이 휴대폰에 가져온 가족 책 사진이 없어요.") + '</b></p><div class="acts"><label class="btn primary filebtn' + (famBusy ? " busy" : "") + '">가족 책 사진 가져오기<input type="file" id="famFile" accept="application/json,.json"' + (famBusy ? " disabled" : "") + '></label></div><p class="rule" id="famStatus"' + (famStatus ? "" : " hidden") + ">" + esc(famStatus) + '</p><p class="hint">가족이 받은 ‘singapore-family-photos.json’ 파일을 한 번 고르면 사진 78장이 이 휴대폰에만 저장돼요. 앱 파일(오프라인 준비)의 개수에는 들어가지 않아요.</p></section>' +
    '<section class="set"><h2>이 휴대폰에만 보관하는 것</h2><ul class="lines"><li>바우처 파일 ' + files.length + "개와 예약 메모</li><li>가족 책 사진 " + famBlobs.size + "장</li><li>온실·공원 선택, 다녀온 곳·이동 확인 표시, 색칠, 글씨 크기</li></ul><p class=\"hint\">위치는 추적하지 않아요. 길찾기를 누를 때만 구글 지도가 현재 위치를 써요. 구글 지도 길찾기에는 인터넷이 필요해요.</p></section>" +
    '<section class="set"><h2>사진 출처</h2>' + Object.values(D.web).map(w => '<p class="credit">' + esc(w.caption) + ' · <a href="' + esc(w.page) + '" target="_blank" rel="noopener">' + esc(w.credit) + '</a> · <a href="' + esc(w.licenseUrl) + '" target="_blank" rel="noopener">' + esc(w.license) + "</a> · 크기 조정</p>").join("") + '<p class="hint">그 밖의 장소 사진은 가족 책 사진을 가져오면 보여요. 사진이 없는 곳은 선 아이콘으로 보여요.</p></section>' +
    '<section class="set"><h2>공식 안내 링크</h2><p class="hint">운영 시간·공연·가격은 여행 직전에 운영기관 안내로 다시 확인해요.</p><ul class="links">' + D.officialLinks.map(([n, u]) => "<li>" + ext(u, esc(n) + " ↗", "textlink") + "</li>").join("") + "</ul></section>" +
    '<section class="set"><h2>앱 정보</h2><p class="hint">싱가포르 가족 여행수첩 · 2027. 2. 26.~3. 1. · 디자인 1A 폴라로이드 산책<br>앱 식별자 ' + esc(D.trip) + "</p></section>";
}

/* ───────── 그리기 ───────── */
function applyModes() {
  const h = document.documentElement;
  h.classList.toggle("big", state.big); h.classList.toggle("kid", state.kid);
  const fs = parseFloat(getComputedStyle(h).fontSize) || 16;
  h.classList.toggle("stack", h.clientWidth / fs < 20.5); // 좁은 화면·큰 글씨에서는 사진과 글을 위아래로
  $("#bigBtn").setAttribute("aria-pressed", state.big); $("#bigBtn").textContent = (state.big ? "✓ " : "") + "큰 글씨";
  $("#kidBtn").setAttribute("aria-pressed", state.kid); $("#kidBtn").textContent = (state.kid ? "✓ " : "") + "아이 보기";
}
function render() {
  applyModes();
  ({ home: renderHome, places: renderList, food: renderList, wallet: renderWallet, settings: renderSettings })[state.tab]();
  $("#nav").innerHTML = NAV.map(([k, n]) => '<button type="button" data-act="tab" data-id="' + k + '"' + (state.tab === k ? ' aria-current="page"' : "") + ">" + D.art.menu[{ places: "places", food: "food", home: "home", wallet: "wallet", settings: "settings" }[k]] + "<span>" + n + "</span></button>").join("");
}
/* 시계가 바뀌면 ‘다음 일정’만 다시 그려요(보고 있는 날짜·스크롤은 그대로) */
let lastHeroKey = "";
function tick() {
  if (state.tab !== "home" || !$("#heroBox")) return;
  const key = heroKey();
  if (key === lastHeroKey) return;
  const id = k => (k.match(/d\d-\d\d/) || [""])[0], changed = id(key) !== id(lastHeroKey) || key.split("@")[0] !== lastHeroKey.split("@")[0];
  if (changed) { const y = window.scrollY; renderHome(); window.scrollTo(0, y); } // ‘다음 일정’ 표시가 다른 줄로 옮겨 가요
  else { lastHeroKey = key; $("#heroBox").innerHTML = heroHTML(); }
}

/* ───────── 누르기 ───────── */
const ACT = {
  tab(id) { pageScroll = 0; closeSheet(); state.tab = id; state.q = ""; state.filter = 0; render(); window.scrollTo(0, 0); },
  day(id) { state.day = Number(id); state.allDays = false; render(); },
  allDays() { state.allDays = !state.allDays; render(); },
  big() { state.big = !state.big; store.set("big", state.big); render(); },
  kid() { state.kid = !state.kid; store.set("kid", state.kid); render(); },
  copyHotel() { copyText(HOTEL_COPY, "숙소 영문 주소를 복사했어요."); },
  copy(id) { copyText(id, "영문 이름과 주소를 복사했어요."); },
  event(id) { openEvent(id); }, place(id) { openPlace(id); }, leg(id) { openLeg(id); },
  back() { backSheet(); }, close() { closeSheet(); },
  filter(id) { state.filter = Number(id); renderList(); },
  choose(id) { const [k, v] = id.split(":"); setChoice(k, v); render(); window.scrollTo(0, pageScroll); reopenTop(); toast(v ? place(v).title + "(으)로 골랐어요." : "선택을 취소했어요."); },
  visited(id) { state.visited = { ...state.visited, [id]: !state.visited[id] }; store.set("visited", state.visited); render(); window.scrollTo(0, pageScroll); openEvent(id); },
  legDone(id) { state.legDone = { ...state.legDone, [id]: !state.legDone[id] }; store.set("legDone", state.legDone); render(); window.scrollTo(0, pageScroll); openLeg(id); },
  photo(id) { openPhoto(id); }, photoGo(id) { openPhoto.go(Number(id)); }, photoZoom() { $("#viewerScroll").classList.toggle("zoomed"); },
  say(id) { openSheet("영어 주문문", '<div class="pad bigsay"><p lang="en">' + esc(id) + '</p><p class="hint">직원에게 이 화면을 보여 주세요.</p></div>'); },
  color(id) { openColoring(id); },
  swatch(id) { paintColor = Number(id); openSheet("색칠하기", paintHTML(), "paint:" + paintKey); },
  paint(id, el) { const c = PALETTE[paintColor][1]; state.paint = { ...state.paint, [paintKey]: { ...(state.paint[paintKey] || {}), [id]: c } }; store.set("paint", state.paint); el.setAttribute("fill", c); },
  paintClear() { state.paint = { ...state.paint, [paintKey]: {} }; store.set("paint", state.paint); openSheet("색칠하기", paintHTML(), "paint:" + paintKey); },
  slot(id) { pendingDelete = ""; openSlot(id); },
  fileOpen(id) { openFile(id); },
  fileAsk(id) { pendingDelete = id; reopenTop(); },
  async fileDelete(id) { pendingDelete = ""; try { await voucherWrite(st => st.delete(id)); toast("파일을 지웠어요."); } catch { toast("지우지 못했어요."); } render(); reopenTop(); },
  offlineGet() { retryOffline(); }, offlineCheck() { verifyOffline(); }, reload() { location.reload(); }
};
document.addEventListener("click", e => {
  const el = e.target.closest("[data-act]"); if (!el || el.disabled) return;
  const fn = ACT[el.dataset.act]; if (fn) fn(el.dataset.id || "", el);
});
document.addEventListener("keydown", e => { if ((e.key === "Enter" || e.key === " ") && e.target.matches && e.target.matches('path[data-act="paint"]')) { e.preventDefault(); ACT.paint(e.target.dataset.id, e.target); } });
document.addEventListener("input", e => {
  if (e.target.id === "q") { state.q = e.target.value; $("#list").innerHTML = listHTML(); }
  if (e.target.id === "memo") { state.memo = { ...state.memo, [e.target.dataset.slot]: e.target.value }; store.set("voucherMemo", state.memo); }
});
document.addEventListener("change", async e => {
  const t = e.target;
  if (t.id === "famFile") {
    const f = t.files[0]; t.value = ""; if (!f) return;
    famBusy = true; famStatus = "사진을 확인하고 있어요…"; renderSettings();
    await famImportFile(f); famBusy = false; render();
  }
  if (t.id === "voucherFile") {
    const slot = t.dataset.slot, list = [...t.files]; t.value = ""; if (!list.length) return;
    try {
      await voucherWrite(st => list.forEach(f => st.add({ id: Date.now() + "-" + Math.random().toString(36).slice(2), slot, name: f.name, type: f.type, blob: f })));
      toast("이 휴대폰에 저장했어요.");
    } catch { toast("저장하지 못했어요. 저장 공간을 확인해 주세요."); }
    render(); openSlot(slot);
  }
});
$("#sheet").addEventListener("close", () => { sheetStack = []; window.scrollTo(0, pageScroll); });
$("#sheet").addEventListener("click", e => { if (e.target === $("#sheet")) closeSheet(); });
window.addEventListener("resize", applyModes);
document.addEventListener("visibilitychange", () => { if (!document.hidden) tick(); });
setInterval(tick, 15000);

/* ───────── 시작 ───────── */
render();
Promise.all([famLoad(), readFiles()]).then(() => { if (!$("#sheet").open) { const y = window.scrollY; render(); window.scrollTo(0, y); } });
startOffline();
