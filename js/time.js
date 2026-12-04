/* 실제 시각과 ‘다음 일정’ 계산. 화면(app.js)과 시험(tools/test-time.js)이 같은 함수를 써요.
   - 행사마다 현지 날짜·시각·시간대를 가진 채로 절대 시각(UTC 밀리초)으로 바꿔요.
   - 휴대폰 시간대가 서울이든 싱가포르든 Date.now()는 같은 순간이라 결과가 같아요.
   - 서울(UTC+9)과 싱가포르(UTC+8)는 서머타임이 없어 고정 차이를 써요. */
(function (root) {
  const OFFSET_MIN = { "Asia/Seoul": 540, "Asia/Singapore": 480 };
  const SG = 480;

  function instant(date, time, zone) {
    if (!(zone in OFFSET_MIN)) throw new Error("모르는 시간대: " + zone);
    const [y, m, d] = date.split("-").map(Number), [hh, mm] = time.split(":").map(Number);
    return Date.UTC(y, m - 1, d, hh, mm) - OFFSET_MIN[zone] * 60000;
  }
  /* 절대 시각을 어떤 시간대의 달력 값으로 */
  function wall(ms, zone) {
    const t = new Date(ms + OFFSET_MIN[zone || "Asia/Singapore"] * 60000);
    const p = n => String(n).padStart(2, "0");
    return { y: t.getUTCFullYear(), m: t.getUTCMonth() + 1, d: t.getUTCDate(), hh: t.getUTCHours(), mm: t.getUTCMinutes(),
      date: t.getUTCFullYear() + "-" + p(t.getUTCMonth() + 1) + "-" + p(t.getUTCDate()), time: p(t.getUTCHours()) + ":" + p(t.getUTCMinutes()), dow: t.getUTCDay() };
  }
  const DOW = ["일", "월", "화", "수", "목", "금", "토"];

  /* plan(날짜별 stops) → 시각 순 ‘앵커’ 목록.
     - 항공 카드(type: flights)는 팀별 출발·도착 네 시각이 각각 앵커가 돼요(한국 공항은 서울, 창이는 싱가포르 시각).
     - 시각이 정해지지 않은 경유지(time이 빈 값)는 앵커가 아니에요. 화면에서는 앞뒤 일정 사이에 순서대로 보여요.
     - copy의 restUntil이 있으면 휴식 종료 시각도 붙여요. */
  function timeline(plan, copy) {
    const out = [];
    plan.forEach((day, di) => day.stops.forEach((s, si) => {
      if (s.type === "flights") {
        s.rows.forEach((r, ri) => ["dep", "arr"].forEach(phase => { const p = r[phase];
          out.push({ id: s.id, sub: r.key + ":" + phase, flights: true, row: ri, phase, team: r.team, flight: r.flight, port: p.port, place: s.place, name: s.name, note: "",
            date: p.date, time: p.time, zone: p.zone, day: di, index: si, at: instant(p.date, p.time, p.zone), restEnd: null, restUntil: "" }); }));
        return;
      }
      if (!s.time) return;
      const at = instant(s.date, s.time, s.zone), c = (copy && copy[s.id]) || {};
      out.push({ id: s.id, sub: "", place: s.place, name: s.name, note: s.note || "", date: s.date, time: s.time, zone: s.zone, day: di, index: si, at,
        restEnd: c.restUntil ? instant(s.date, c.restUntil, s.zone) : null, restUntil: c.restUntil || "" });
    }));
    return out.sort((a, b) => a.at - b.at || a.day - b.day || a.index - b.index || a.row - b.row);
  }

  /* 지금 화면에 보일 상태.
     before : 여행 전 → 첫 일정과 실제 날짜
     next   : 일정 중 → 다음 예정 시각
     rest   : 숙소 휴식 중 → ‘16:30까지 휴식’ + 다음 목적지
     done   : 마지막 항공편 출발 뒤 */
  function status(events, now) {
    const GRACE = 60000; // 예정 시각이 지난 뒤 1분까지는 그 일정을 보여 줘요
    const first = events[0], last = events[events.length - 1];
    if (now > last.at + GRACE) return { kind: "done", last };
    const next = events.find(e => e.at + GRACE > now);
    const resting = events.find(e => e.restEnd && now >= e.at + GRACE && now < e.restEnd);
    if (resting) {
      const after = events.find(e => e.at >= resting.restEnd) || next;
      return { kind: "rest", rest: resting, next: after, minutes: Math.max(0, Math.ceil((resting.restEnd - now) / 60000)) };
    }
    const kind = now < first.at - GRACE && wall(now).date < first.date ? "before" : "next";
    return { kind, next, minutes: Math.ceil((next.at - now) / 60000) };
  }

  /* 화면 문구 */
  function clock(e) { return (e.zone === "Asia/Seoul" ? "한국 " : "") + e.time; }
  function dateLabel(date) {
    const [y, m, d] = date.split("-").map(Number);
    return m + "월 " + d + "일 " + DOW[new Date(Date.UTC(y, m - 1, d)).getUTCDay()] + "요일";
  }
  function shortDate(date) { const [, m, d] = date.split("-").map(Number); return m + "/" + d; }
  function eta(minutes) {
    if (minutes <= 0) return "지금 시작";
    if (minutes < 60) return minutes + "분 후";
    if (minutes < 1440) return Math.floor(minutes / 60) + "시간" + (minutes % 60 ? " " + (minutes % 60) + "분" : "") + " 후";
    return Math.floor(minutes / 1440) + "일 후";
  }

  const api = { instant, wall, timeline, status, clock, dateLabel, shortDate, eta, OFFSET_MIN, SG, DOW };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.SGTime = api;
})(typeof self !== "undefined" ? self : globalThis);
