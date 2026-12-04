/* 오프라인 목록 버전 sg1-600c4979a1 — tools/build-precache.py가 바꿔요. 이 줄이 바뀌어야 설치된 앱이 새 버전을 알아채요. */
/* 싱가포르 가족 여행수첩 서비스워커(상하이 v2.9.1 sw.js 구조 재사용) — 오프라인 준비 상태의 유일한 판정자
   - offline-files.js의 필수 파일을 버전별 캐시(sg-trip-<버전>)에 내려받고, 본문의 SHA-256을 목록과 대조해요.
   - 하나라도 못 받거나 내용이 다르면 설치를 멈춰요. 이전에 저장한 정상 버전은 그대로 열려요.
   - 화면이 물으면(status) 캐시를 다시 검증해 버전·필수 개수·누락/손상 파일을 알려줘요.
   - 같은 버전에서도(repair) 빠지거나 손상된 파일만 다시 받아 검증해요.
   - 바우처(IndexedDB)와 개인 설정(localStorage)은 건드리지 않아요. */
importScripts("offline-files.js");
const VERSION = self.PRECACHE.version;
const FILES = self.PRECACHE.files;
const PREFIX = "sg-trip-";
const CACHE = PREFIX + VERSION;
const urlOf = path => new URL(path, self.registration.scope).href;

async function tell(message) {
  const clients = await self.clients.matchAll({ includeUncontrolled: true, type: "window" });
  clients.forEach(c => c.postMessage(message));
}

async function sha256(buffer) {
  const d = new Uint8Array(await crypto.subtle.digest("SHA-256", buffer));
  let s = "";
  for (const b of d) s += b.toString(16).padStart(2, "0");
  return s;
}

/* 캐시에 든 응답이 목록의 해시와 같은지 확인 */
async function checkCached(cache, file) {
  const res = await cache.match(urlOf(file.path));
  if (!res) return "missing";
  const buf = await res.arrayBuffer();
  return buf.byteLength === file.size && (await sha256(buf)) === file.sha256 ? "ok" : "corrupt";
}

async function verifyAll() {
  const cache = await caches.open(CACHE);
  const missing = [], corrupt = [];
  for (const f of FILES) {
    const r = await checkCached(cache, f);
    if (r === "missing") missing.push(f.path); else if (r === "corrupt") corrupt.push(f.path);
  }
  return { version: VERSION, total: FILES.length, done: FILES.length - missing.length - corrupt.length, missing, corrupt, ok: !missing.length && !corrupt.length };
}

/* 한 파일을 받아 검증한 뒤에만 캐시에 넣어요. 다른 버전 캐시에 같은 내용이 있으면 그것을 써요. */
async function fetchVerified(cache, file) {
  const url = urlOf(file.path);
  for (const name of await caches.keys()) {
    if (!name.startsWith(PREFIX) || name === CACHE) continue;
    const old = await (await caches.open(name)).match(url);
    if (!old) continue;
    const buf = await old.clone().arrayBuffer();
    if (buf.byteLength === file.size && (await sha256(buf)) === file.sha256) { await cache.put(url, old); return; }
  }
  let res;
  try { res = await fetch(new Request(url, { cache: "no-store" })); }
  catch { throw new Error("연결 실패"); }
  if (!res.ok) throw new Error("HTTP " + res.status);
  const buf = await res.clone().arrayBuffer();
  if (buf.byteLength !== file.size || (await sha256(buf)) !== file.sha256) throw new Error("내용이 달라요(손상 또는 오류 페이지)");
  await cache.put(url, res);
}

/* 빠졌거나 손상된 파일을 모두 채워요. 실패하면 그 파일과 이유를 담아 던져요. */
async function fill(phase) {
  const cache = await caches.open(CACHE);
  let done = 0;
  for (const f of FILES) {
    if ((await checkCached(cache, f)) !== "ok") {
      await cache.delete(urlOf(f.path));
      try { await fetchVerified(cache, f); }
      catch (e) {
        await tell({ type: "sg-failed", phase, version: VERSION, file: f.path, reason: e.message, done, total: FILES.length });
        throw e;
      }
    }
    done++;
    await tell({ type: "sg-progress", phase, version: VERSION, done, total: FILES.length });
  }
}

self.addEventListener("install", event => {
  event.waitUntil(fill("install").then(() => self.skipWaiting()));
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    const names = await caches.keys();
    await Promise.all(names.filter(n => n.startsWith(PREFIX) && n !== CACHE).map(n => caches.delete(n)));
    await self.clients.claim();
    await tell({ type: "sg-activated", version: VERSION, total: FILES.length });
  })());
});

let repairing = null;
self.addEventListener("message", event => {
  const m = event.data || {}, port = event.ports && event.ports[0];
  const reply = data => { if (port) port.postMessage(data); };
  if (m.type === "sg-status") {
    event.waitUntil(verifyAll().then(reply, e => reply({ version: VERSION, total: FILES.length, done: 0, missing: [], corrupt: [], ok: false, error: String(e) })));
  } else if (m.type === "sg-repair") {
    if (!repairing) repairing = fill("repair").then(() => null, e => String(e.message || e)).finally(() => { repairing = null; });
    event.waitUntil(repairing.then(async error => reply({ ...(await verifyAll()), error })));
  }
});

self.addEventListener("fetch", event => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    if (req.mode === "navigate") {
      const page = await cache.match(urlOf("index.html"));
      if (page) return page;
    }
    const hit = await cache.match(req, { ignoreSearch: true });
    if (hit) {
      const range = req.headers.get("range");
      const m = range && /^bytes=(\d+)-(\d*)$/.exec(range);
      if (!m) return hit;
      const blob = await hit.blob();
      const start = Number(m[1]), end = m[2] ? Math.min(Number(m[2]), blob.size - 1) : blob.size - 1;
      return new Response(blob.slice(start, end + 1), { status: 206, headers: {
        "Content-Type": hit.headers.get("Content-Type") || "application/octet-stream",
        "Content-Range": "bytes " + start + "-" + end + "/" + blob.size,
        "Content-Length": String(end - start + 1), "Accept-Ranges": "bytes" } });
    }
    return fetch(req);
  })());
});
