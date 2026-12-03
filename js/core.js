/* 싱가포르 가족 여행수첩 — 데이터 읽기·저장·사진·지도 주소.
   화면은 모두 window.SG(js/data.js = data/singapore-plan.json 등)를 읽어요. 일정의 원본은 하나예요. */
"use strict";
const D = window.SG, T = window.SGTime;
const $ = s => document.querySelector(s);
const esc = v => String(v == null ? "" : v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ───────── 기기 저장(싱가포르 전용 이름. 상하이 앱의 shTrip* 키와 섞이지 않아요) ───────── */
const KEY = "sgTrip2027.";
const store = {
  get(k, otherwise) { try { const x = localStorage.getItem(KEY + k); return x === null ? otherwise : JSON.parse(x); } catch { return otherwise; } },
  set(k, v) { try { localStorage.setItem(KEY + k, JSON.stringify(v)); } catch { /* 저장 공간이 없으면 이번 화면에서만 유지 */ } }
};
const state = {
  tab: "home", day: null, allDays: false,
  big: store.get("big", false), kid: store.get("kid", false),
  choice: store.get("choice", { dome: "", park: "" }),
  visited: store.get("visited", {}), legDone: store.get("legDone", {}), paint: store.get("paint", {}),
  memo: store.get("voucherMemo", {}), q: "", filter: 0
};

/* ───────── 시계. 실제 기기 시각만 써요. 시험용 시각은 localhost에서만 주소(?now=)로 넣을 수 있어요. ───────── */
const TEST_HOST = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname);
let testNow = null;
if (TEST_HOST) { const q = new URLSearchParams(location.search).get("now"); if (q && !isNaN(Date.parse(q))) testNow = Date.parse(q); }
const now = () => (testNow === null ? Date.now() : testNow);

const EVENTS = T.timeline(D.plan, D.copy);
const EV = Object.fromEntries(EVENTS.map(e => [e.id, e]));
const LEGS = D.plan.flatMap((d, di) => d.legs.map(l => ({ ...l, id: l.origin + ">" + l.destination, day: di })));
const LEG = Object.fromEntries(LEGS.map(l => [l.id, l]));
const CARD = Object.fromEntries(D.cards.map(c => [c.id, c]));

/* ───────── 장소: 책 카드 + 지도·주소 정보 ───────── */
function place(id) {
  const c = CARD[id] || {}, m = D.places[id] || {};
  return { id, title: m.title || c.title || id, english: m.english || c.english || "", adult: c.adult || m.adult || "", child: c.child || m.child || "",
    category: c.category || m.category || "여행 일정", imageIds: c.imageIds || [], address: m.address || "", map: m.map || "", icon: m.icon || "place",
    cover: m.cover || [], noMap: !!m.noMap, aliases: m.aliases || [], albums: m.albums || (CARD[id] ? ["stop:" + id] : []), searchOnly: !!m.searchOnly, hidden: !!m.hidden, isCard: !!CARD[id] || !!m.category };
}
/* 택1 자리(@dome·@park·@meal)를 가족이 고른 장소로 바꿔요. 안 골랐으면 공통 장소(온실 입구·만다이 동부)를 써요. */
function resolve(key) {
  const c = D.choices[key];
  if (!c) return { id: key, chosen: true, choiceKey: "" };
  const picked = state.choice[c.state] || "", v = c.follows ? (c.map[picked] || "") : (c.options.includes(picked) ? picked : "");
  return { id: v || c.fallback, chosen: !!v, choiceKey: key, picker: c.follows || key };
}
function eventView(e) {
  const r = resolve(e.place), p = place(r.id), copy = (r.choiceKey && r.chosen && D.copy.choice[r.id]) || D.copy[e.id] || {};
  return { e, r, p, title: r.choiceKey && r.chosen ? p.title : e.name, desc: (state.kid && copy.kid) || copy.adult || "", memo: copy.memo || "",
    question: copy.kid && copy.kid !== copy.adult ? copy.kid : "", note: r.choiceKey && !r.chosen ? (e.note || "두 곳 중 한 곳") : (r.choiceKey ? "가족이 고른 곳" : e.note) };
}
function setChoice(stateKey, id) { state.choice = { ...state.choice, [stateKey]: id }; store.set("choice", state.choice); }

/* ───────── 가족 책 사진(기기에만 보관) — 상하이 v2.8의 famOpen·famLoad·famImportFile 구조를 그대로 옮겼어요 ───────── */
const FAM_DB = "sgTrip2027FamilyPhotos";
const famBlobs = new Map(), famUrlCache = new Map();
let famStatus = "", famBusy = false;
function famOpen() { return new Promise((ok, no) => { const r = indexedDB.open(FAM_DB, 1); r.onupgradeneeded = () => r.result.createObjectStore("photos"); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); }); }
async function famLoad() {
  try {
    const db = await famOpen();
    await new Promise((ok, no) => { const st = db.transaction("photos").objectStore("photos"), k = st.getAllKeys(), v = st.getAll(); v.onsuccess = () => { famBlobs.clear(); k.result.forEach((id, i) => { if (v.result[i] instanceof Blob) famBlobs.set(id, v.result[i]); }); ok(); }; v.onerror = () => no(v.error); });
    db.close();
  } catch { /* 저장소를 열 수 없으면 사진 없이 계속해요 */ }
  for (const u of famUrlCache.values()) URL.revokeObjectURL(u);
  famUrlCache.clear();
}
function famUrl(id) { if (!famUrlCache.has(id)) famUrlCache.set(id, URL.createObjectURL(famBlobs.get(id))); return famUrlCache.get(id); }
const FAM = Object.fromEntries(D.fam.map(r => [r.id, r]));
/* targets: "stop:카드ID" 또는 "id=사진ID" */
function famRows(targets) {
  const seen = new Set();
  return D.fam.filter(r => famBlobs.has(r.id) && (targets.includes("id=" + r.id) || r.targets.some(t => targets.includes(t))) && !seen.has(r.id) && seen.add(r.id));
}
async function sha256Hex(blob) { const d = new Uint8Array(await crypto.subtle.digest("SHA-256", await blob.arrayBuffer())); let s = ""; for (const b of d) s += b.toString(16).padStart(2, "0"); return s; }
async function famImportFile(file) {
  const fail = msg => { famStatus = msg + " 전에 저장한 사진은 그대로예요."; return false; };
  let d; try { d = JSON.parse(await file.text()); } catch { return fail("가족 책 사진 파일을 읽지 못했어요(JSON 형식이 아니에요)."); }
  if (!d || d.kind !== "family-book-photos" || d.format !== 1 || !Array.isArray(d.entries)) return fail("가족 책 사진 파일 형식이 아니에요.");
  if (d.trip !== D.trip) return fail("다른 여행의 사진 파일이에요.");
  const ids = d.entries.map(e => e && e.id), want = D.fam.map(r => r.id);
  if (new Set(ids).size !== ids.length) return fail("같은 사진 ID가 두 번 들어 있어요.");
  if (ids.some(id => !want.includes(id))) return fail("이 묶음에 없는 사진 ID가 들어 있어요.");
  if (ids.length !== want.length) return fail("사진 " + want.length + "장이 모두 들어 있어야 해요(파일에는 " + ids.length + "장).");
  const blobs = [];
  for (const row of D.fam) {
    const e = d.entries.find(x => x.id === row.id); let blob;
    try { const bin = atob(String(e.bytesBase64 || "")), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); blob = new Blob([u], { type: "image/webp" }); } catch { return fail("사진 ‘" + row.id + "’을 읽지 못했어요."); }
    if (await sha256Hex(blob) !== row.sha256) return fail("사진 ‘" + row.id + "’이 원본과 달라요(손상됐거나 다른 파일이에요).");
    try { const bm = await createImageBitmap(blob); const ok = bm.width === row.width && bm.height === row.height; bm.close(); if (!ok) return fail("사진 ‘" + row.id + "’의 크기가 연결표와 달라요."); } catch { return fail("사진 ‘" + row.id + "’을 열 수 없어요."); }
    blobs.push([row.id, blob]);
  }
  try { const db = await famOpen(); await new Promise((ok, no) => { const tx = db.transaction("photos", "readwrite"), st = tx.objectStore("photos"); for (const [id, b] of blobs) st.put(b, id); tx.oncomplete = ok; tx.onerror = () => no(tx.error); tx.onabort = () => no(tx.error); }); db.close(); } catch { return fail("저장하지 못했어요. 휴대폰 저장 공간을 확인해 주세요."); }
  await famLoad(); famStatus = "가족 책 사진 " + famBlobs.size + "장을 이 휴대폰에 저장했어요."; return true;
}

/* 대표 사진: ① 기기에 가져온 가족 책 사진 ② 이용 조건이 확인된 웹 사진 ③ 없으면 선 아이콘(다른 장소 사진으로 채우지 않아요) */
function cover(placeId) {
  const p = place(placeId);
  for (const id of (D.places[placeId] && D.places[placeId].cover ? p.cover : p.imageIds)) if (famBlobs.has(id)) return { src: famUrl(id), caption: FAM[id].caption, fam: id };
  const w = D.web[placeId];
  if (w) return { src: w.file, caption: w.caption, web: w };
  return null;
}

/* ───────── 바우처(예약서·QR 원본은 이 기기 IndexedDB에만) — 상하이 app.js의 dbPromise·readFiles 구조 ───────── */
const VOUCHER_DB = "SingaporeTrip2027_v1";
let files = [];
const dbPromise = new Promise((resolve, reject) => { try { const req = indexedDB.open(VOUCHER_DB, 1); req.onupgradeneeded = () => req.result.createObjectStore("vouchers", { keyPath: "id" }); req.onsuccess = () => resolve(req.result); req.onerror = () => reject(req.error); } catch (e) { reject(e); } });
dbPromise.catch(() => {});
async function readFiles() { try { const db = await dbPromise; files = await new Promise((res, rej) => { const r = db.transaction("vouchers").objectStore("vouchers").getAll(); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); }); } catch { files = []; } }
async function voucherWrite(fn) { const db = await dbPromise; await new Promise((res, rej) => { const tr = db.transaction("vouchers", "readwrite"); tr.oncomplete = res; tr.onerror = () => rej(tr.error); tr.onabort = () => rej(tr.error); fn(tr.objectStore("vouchers")); }); await readFiles(); }

/* ───────── 이동 수단과 구글 지도 주소 ───────── */
const KIND = { walk: ["도보", "walk", "walking"], car: ["차량", "car", "driving"], rail: ["모노레일", "train", "transit"], inside: ["실내 이동", "walk", "walking"],
  flight: ["비행", "plane", ""], board: ["탑승", "plane", ""], meet: ["합류", "meet", ""], multi: ["모노레일 · 도보", "train", "transit"] };
const MODE_KO = { walking: "도보", driving: "차량", transit: "모노레일" };
const MODE_ICON = { walking: "walk", driving: "car", transit: "train" };
const legLabel = l => KIND[l.kind][0] + (l.duration ? " " + l.duration : "");
const mapPoint = key => place(resolve(key).id).map;
function dirUrl(origin, destination, mode) {
  const q = new URLSearchParams({ api: "1" });
  if (origin) q.set("origin", origin);
  q.set("destination", destination);
  if (mode) q.set("travelmode", mode);
  return "https://www.google.com/maps/dir/?" + q;
}
const searchUrl = query => "https://www.google.com/maps/search/?" + new URLSearchParams({ api: "1", query });
/* 수첩의 이동 버튼: 예정 출발지 → 예정 도착지. 비행·탑승·합류·공항 안 이동은 지도 대신 안내문을 보여요. */
function legRoute(l) {
  const from = EV[l.origin], to = EV[l.destination], mode = KIND[l.kind][2];
  if (!mode || l.skipMap) return { steps: [], url: "", from, to };
  if (l.segments) {
    const steps = l.segments.map(([a, b, m, label]) => ({ label, mode: m, url: dirUrl(mapPoint(a), mapPoint(b), m) }));
    return { steps, url: "", from, to };
  }
  const a = mapPoint(from.place), b = mapPoint(to.place);
  if (!a || !b || a === b) return { steps: [], url: "", from, to, same: a === b };
  return { steps: [], url: dirUrl(a, b, mode), from, to };
}
/* 홈의 길찾기: 현재 위치 → 다음 목적지(출발지를 비우면 구글 지도가 현재 위치에서 시작해요) */
function nextRoute(e) {
  const p = place(resolve(e.place).id);
  if (p.noMap || !p.map) return null;
  const l = LEGS.find(x => x.destination === e.id);
  let mode = l ? KIND[l.kind][2] : "";
  if (l && l.segments && mapPoint(l.segments[0][1]) === p.map) mode = l.segments[0][2];
  return { url: dirUrl("", p.map, mode), mode, destination: p.map };
}

/* ───────── 선 아이콘 한 벌(이동·장소 표식) ───────── */
const ICON = (() => {
  const s = d => '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d + "</svg>";
  return {
    place: s('<path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 0 1 16 0z"/><circle cx="12" cy="10" r="3"/>'),
    hotel: s('<path d="M3 20V7"/><path d="M3 15h18v5"/><path d="M7 15v-3a2 2 0 0 1 2-2h8a4 4 0 0 1 4 4v1"/><circle cx="7.5" cy="9.5" r="1.5"/>'),
    meal: s('<path d="M6 3v8a2 2 0 0 0 4 0V3"/><path d="M8 3v18"/><path d="M17 3c-2 2-3 5-3 9h3z"/><path d="M17 3v18"/>'),
    airport: s('<path d="M2 20h20"/><path d="M4 14l4 1 11-5a2 2 0 0 0-2-3l-4 2-6-3-2 1 4 4-3 1-2-2z"/>'),
    park: s('<path d="M4 21V10l3-2 2 3 3-8 3 8 2-3 3 2v11z"/><path d="M10 21v-4a2 2 0 0 1 4 0v4"/>'),
    plane: s('<path d="M21 4c-1.500-1-3 0-4 1l-3 3-9-2-2 2 7 4-3 3-3-.500L3 16l4 1.500L8.500 21l1.500-1-.500-3 3-3 4 7 2-2-2-9 3-3c1-1 2-2.500 1.500-3z"/>'),
    train: s('<path d="M3 16l1-6a4 4 0 0 1 4-3h6c4 0 7 4 7 9z"/><path d="M3.500 13H20"/><path d="M8 7v6"/><path d="M13 7v6"/><path d="M2 20h20"/>'),
    car: s('<path d="M4 17h16v-4l-2-5a2 2 0 0 0-2-1H8a2 2 0 0 0-2 1l-2 5z"/><path d="M4 13h16"/><circle cx="7.500" cy="17.500" r="1.500"/><circle cx="16.500" cy="17.500" r="1.500"/>'),
    boat: s('<path d="M3 14h18l-3 5H6z"/><path d="M12 14V4"/><path d="M12 5l6 6h-6"/><path d="M2 22c2-1 3-1 5 0s3 1 5 0 3-1 5 0 3 1 5 0"/>'),
    walk: s('<circle cx="13" cy="4" r="2"/><path d="M10 22l2-7-3-3 1-5 4 2 3 2"/><path d="M7 12l2-5"/><path d="M15 22l-2-5"/>'),
    meet: s('<circle cx="9" cy="8" r="3"/><path d="M3 20a6 6 0 0 1 12 0"/><circle cx="17" cy="9" r="2.500"/><path d="M16 14a5 5 0 0 1 5 5"/>'),
    dir: s('<path d="m20 3-6 17-3-7-7-3z"/>'), clock: s('<path d="M12 7v5l3 2"/><circle cx="12" cy="12" r="9"/>'),
    copy: s('<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>'),
    check: s('<path d="m5 12 5 5 9-10"/>'), back: s('<path d="m14 5-7 7 7 7"/>'), brush: s('<path d="M14 4l6 6-9 9H5v-6z"/><path d="M12 6l6 6"/>')
  };
})();

/* ───────── 검색 — 상하이 js/search.js의 searchNorm·matchAt·matchRank를 그대로 쓰고, 키만 싱가포르 장소 ID·한글·영문·별칭·주소로 바꿨어요 ───────── */
const CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ";
function searchNorm(s) {
  return String(s || "").normalize("NFC").toLowerCase()
    .replace(/[ᄀ-ᄒ]/g, c => CHO[c.charCodeAt(0) - 0x1100])
    .replace(/[\s·・.,，、()（）\[\]［］\-–—_/'’"“”:：#&]/g, "");
}
const isHangul = c => c >= "가" && c <= "힣";
const choOf = c => (isHangul(c) ? CHO[Math.floor((c.charCodeAt(0) - 0xac00) / 588)] : c);
const isCho = c => CHO.includes(c);
function matchAt(name, q, pos) {
  if (pos + q.length > name.length) return false;
  for (let i = 0; i < q.length; i++) {
    const a = q[i], b = name[pos + i];
    if (a === b) continue;
    if (isCho(a) && choOf(b) === a) continue;
    if (i === q.length - 1 && isHangul(a) && isHangul(b) && (a.charCodeAt(0) - 0xac00) % 28 === 0 && Math.floor((a.charCodeAt(0) - 0xac00) / 28) === Math.floor((b.charCodeAt(0) - 0xac00) / 28)) continue;
    return false;
  }
  return true;
}
function matchRank(alias, q) {
  if (matchAt(alias, q, 0)) return alias.length === q.length ? 0 : 1;
  for (let p = 1; p + q.length <= alias.length; p++) if (matchAt(alias, q, p)) return 2;
  return -1;
}
/* 목록에 실리는 장소: 책 카드 43개 + 일정에만 있는 수변 산책·공원 식당 */
const LISTED = [...D.cards.map(c => c.id), ...Object.keys(D.places).filter(id => !CARD[id] && D.places[id].category)];
const searchIndex = LISTED.map(id => {
  const p = place(id), set = new Set();
  for (const t of [id, p.title, p.english, p.address, ...p.aliases]) {
    if (!t) continue;
    set.add(searchNorm(t));
    String(t).split(/[·/()（）,]/).forEach(part => set.add(searchNorm(part)));
  }
  set.delete("");
  return { id, aliases: [...set], body: searchNorm(p.adult) };
});
function searchPlaces(query) {
  const q = searchNorm(query);
  if (!q) return null;
  const hits = [];
  for (const row of searchIndex) {
    let best = -1;
    for (const a of row.aliases) { const r = matchRank(a, q); if (r >= 0 && (best < 0 || r < best)) best = r; }
    if (best < 0 && q.length >= 2 && row.body.includes(q)) best = 3;
    if (best >= 0) hits.push([best, row.id]);
  }
  return hits.sort((a, b) => a[0] - b[0]).map(h => h[1]);
}
/* 목록 분류(작동 시안과 같은 기준): 1 관광·탈것 · 2 식당 · 3 쇼핑·편의 */
function categoryOf(id) {
  const c = place(id).category;
  if (["쇼핑", "환승·쇼핑", "쇼핑 도감", "편의 안내", "실내 쉼터"].includes(c)) return 3;
  if (/식당|간식|음료|저녁|야식|점심|조식|디저트|음식/.test(c)) return 2;
  return 1;
}
const isSnack = id => /간식|디저트|음료/.test(place(id).category);
