/* 오프라인 준비 — 상하이 v2.9.1 js/offline.js의 판정 구조를 그대로 옮겼어요(메시지 이름만 sg-).
   판정은 활성 서비스워커(sw.js)가 해요. 화면은 워커에게 버전·필수 개수·검증 결과를 물어 그대로 보여 줘요.
   개인 자료(바우처·가족 사진 = IndexedDB, 선택·표시 = localStorage)는 캐시와 따로 보관돼요. */
"use strict";
const offline = { supported: "serviceWorker" in navigator && "caches" in window, checking: true, active: null, pending: null, busy: false, error: "", updateError: "", pageVersion: null, updated: false, persistNote: "" };
function offlineState() {
  const o = offline, a = o.active, p = o.pending;
  if (!o.supported) return "unsupported";
  if (o.busy) return a ? "repairing" : "downloading";
  if (a && a.ok) return p ? (p.failed ? "ready-update-failed" : "ready-updating") : (o.updated ? "ready-reload" : "ready");
  if (a) return "missing";
  if (p) return p.failed ? "failed" : "downloading";
  return o.checking ? "checking" : (o.error ? "failed" : "missing");
}
function offlineLabel() {
  const o = offline, a = o.active, p = o.pending, n = x => (x ? x.done + " / " + x.total : "");
  return ({ unsupported: "이 브라우저는 오프라인 저장 불가", checking: "오프라인 준비 확인 중…", downloading: "자료 내려받는 중 " + n(p || a), repairing: "빠진 자료 다시 받는 중 " + n(a),
    ready: "오프라인 준비 완료", "ready-reload": "오프라인 준비 완료 · 다시 열면 새 버전", "ready-updating": "기존 버전 사용 가능 · 새 버전 받는 중 " + n(p),
    "ready-update-failed": "기존 버전 사용 가능 · 새 버전 받기 실패", missing: "오프라인 준비 필요" + (a ? " " + n(a) : ""), failed: "내려받기 실패 · 다시 시도" })[offlineState()];
}
function offlinePanel() {
  const o = offline, a = o.active, p = o.pending, st = offlineState();
  const shown = (st === "downloading" || st === "failed") && p ? p : (a || p || { done: 0, total: 0 });
  const lead = ({
    ready: "일정, 장소·식당 안내, 주소, 주문문, 색칠 그림을 이 휴대폰에 모두 저장하고 내용까지 확인했어요. 연결이 끊겨도 열 수 있어요.",
    "ready-reload": "새 버전을 모두 받았어요. ‘새 버전으로 다시 열기’를 누르면 적용돼요.",
    "ready-updating": "지금 쓰는 버전은 오프라인에서 열 수 있어요. 새 버전을 받는 중이에요.",
    "ready-update-failed": "새 버전을 받다가 멈췄어요. 지금 쓰는 버전은 그대로 오프라인에서 열 수 있어요.",
    downloading: "자료를 이 휴대폰에 저장하고 있어요. 끝날 때까지 이 화면을 열어 두세요.", repairing: "빠지거나 손상된 자료를 다시 받고 있어요.",
    missing: "저장되지 않았거나 손상된 자료가 있어요. 인터넷에 연결한 상태에서 ‘자료 내려받기’를 눌러 주세요.",
    failed: "자료를 끝까지 받지 못했어요. 연결을 확인하고 ‘자료 내려받기’를 다시 눌러 주세요.", checking: "저장된 자료를 확인하고 있어요.",
    unsupported: location.protocol === "file:" ? "파일을 직접 연 상태예요. https 주소(또는 localhost)로 열어야 설치와 오프라인 저장이 돼요." : "이 브라우저에서는 오프라인 저장을 쓸 수 없어요. 안드로이드 크롬에서 https 주소로 열어 주세요."
  })[st];
  const bad = a ? [...a.missing.map(f => "빠짐: " + f), ...a.corrupt.map(f => "손상: " + f)] : [];
  if (p && p.failed) bad.push("받지 못함: " + p.file + (p.reason ? " (" + p.reason + ")" : ""));
  const b = (act, label, cls) => '<button type="button" class="' + (cls || "btn") + '" data-act="' + act + '" data-id="">' + label + "</button>";
  return '<p class="offstate" id="offlineState" data-state="' + st + '"><b>' + esc(offlineLabel()) + "</b></p><p>" + esc(lead) + "</p>" +
    '<p class="hint">저장을 확인한 앱 파일 <b id="offlineCount">' + shown.done + " / " + shown.total + '</b> · 사용 중인 버전 <b id="offlineActive">' + esc(a ? a.version : "없음") + "</b></p>" +
    (bad.length ? '<ul class="lines" id="offlineBad">' + bad.map(x => "<li>" + esc(x) + "</li>").join("") + "</ul>" : "") + (o.error ? '<p class="rule">' + esc(o.error) + "</p>" : "") + (o.updateError ? '<p class="hint">' + esc(o.updateError) + "</p>" : "") +
    '<div class="acts">' + (st === "ready" || st === "ready-reload" ? b("offlineCheck", "다시 확인") : st === "unsupported" ? "" : b("offlineGet", o.busy ? "받는 중…" : "자료 내려받기", "btn primary")) + (o.updated ? b("reload", "새 버전으로 다시 열기", "btn primary") : "") + "</div>" +
    '<ol class="lines"><li>크롬 메뉴(⋮) → ‘앱 설치’ 또는 ‘홈 화면에 추가’를 눌러요.</li><li>이 화면에 ‘오프라인 준비 완료’가 보이는지 확인해요.</li><li>비행기 모드로 바꾸고 앱을 완전히 닫았다가 다시 열어 봐요.</li><li>바우처와 가족 책 사진은 각자 자기 휴대폰에서 넣어요.</li></ol>' +
    (o.persistNote ? '<p class="hint">' + esc(o.persistNote) + "</p>" : "");
}
function offlineUI() { const box = document.querySelector("#setOfflineBox"); if (box) box.innerHTML = offlinePanel(); }
function askWorker(worker, type, timeout) {
  return new Promise(resolve => { const ch = new MessageChannel(); const timer = setTimeout(() => resolve(null), timeout); ch.port1.onmessage = e => { clearTimeout(timer); resolve(e.data); }; try { worker.postMessage({ type }, [ch.port2]); } catch { clearTimeout(timer); resolve(null); } });
}
async function verifyOffline() {
  const o = offline;
  if (!o.supported) { o.checking = false; offlineUI(); return false; }
  const reg = await navigator.serviceWorker.getRegistration().catch(() => null);
  const status = reg && reg.active ? await askWorker(reg.active, "sg-status", 20000) : null;
  o.active = status && status.version ? status : null;
  if (o.active) {
    if (!o.pageVersion) o.pageVersion = o.active.version; else if (o.pageVersion !== o.active.version) o.updated = true;
    if (o.pending && o.pending.version === o.active.version) o.pending = null;
    if (o.active.ok) o.error = "";
  }
  o.checking = false; offlineUI();
  return !!(o.active && o.active.ok);
}
function watchWorker(sw) {
  if (!sw) return;
  sw.addEventListener("statechange", () => {
    if (sw.state === "redundant" && offline.pending && !offline.pending.failed) { offline.pending.failed = true; offline.pending.file = offline.pending.file || "(알 수 없음)"; offlineUI(); }
    if (sw.state === "activated") verifyOffline();
  });
}
async function startOffline() {
  const o = offline;
  if (!o.supported) { o.checking = false; offlineUI(); return; }
  navigator.serviceWorker.addEventListener("message", e => {
    const m = e.data || {};
    if (m.type === "sg-progress" && m.phase === "install") { o.pending = { version: m.version, done: m.done, total: m.total }; offlineUI(); }
    else if (m.type === "sg-failed") { o.pending = { version: m.version, done: m.done, total: m.total, failed: true, file: m.file, reason: m.reason }; offlineUI(); }
    else if (m.type === "sg-activated") verifyOffline();
  });
  await verifyOffline();
  try {
    const reg = await navigator.serviceWorker.register("sw.js", { updateViaCache: "none" });
    o.updateError = ""; watchWorker(reg.installing); reg.addEventListener("updatefound", () => watchWorker(reg.installing));
    if (!o.active) await verifyOffline();
  } catch {
    if (o.active) o.updateError = "새 버전이 있는지는 확인하지 못했어요. 인터넷에 연결된 상태로 다시 열면 확인해요."; else o.error = "오프라인 저장을 시작하지 못했어요. 연결을 확인해 주세요.";
    o.checking = false; offlineUI();
  }
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().then(p => { o.persistNote = p ? "이 휴대폰의 바우처와 사진은 브라우저가 자동으로 지우지 않도록 보호돼요." : "저장 공간이 부족하면 브라우저가 자료를 지울 수 있어요. 앱으로 설치하면 더 안전하게 보관돼요."; offlineUI(); }).catch(() => {});
}
async function retryOffline() {
  const o = offline;
  if (o.busy || !o.supported) return;
  o.busy = true; o.error = ""; offlineUI();
  try {
    let reg = await navigator.serviceWorker.getRegistration().catch(() => null);
    if (reg && reg.active) { const r = await askWorker(reg.active, "sg-repair", 120000); if (r && r.error) o.error = "받지 못한 자료가 있어요: " + r.error; }
    else { reg = await navigator.serviceWorker.register("sw.js", { updateViaCache: "none" }); watchWorker(reg.installing); await new Promise(r => setTimeout(r, 1500)); }
    if (reg && reg.update) await reg.update().catch(() => {});
  } catch { o.error = "자료를 받지 못했어요. 연결을 확인해 주세요."; }
  o.busy = false; await verifyOffline();
}
