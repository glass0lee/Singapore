/* 다음 일정 계산 시험(지시서 8절 장면 1·2·3·5와 3일차 오전). 사용: TZ=Asia/Seoul node tools/test-time.js */
const dir = process.argv[2] || __dirname + "/..";
const T = require(dir + "/js/time.js"), fs = require("fs");
const plan = JSON.parse(fs.readFileSync(dir + "/data/singapore-plan.json")), copy = JSON.parse(fs.readFileSync(dir + "/data/stop-copy.json"));
const ev = T.timeline(plan, copy); let fail = 0;
function show(iso) { const st = T.status(ev, Date.parse(iso)), n = st.next; return st.kind + (st.rest ? " [" + st.rest.restUntil + "까지 휴식]" : "") + (n ? " → " + n.date.slice(5) + " " + T.clock(n) + " " + (n.flights ? n.team + " " + n.flight + " " + n.port + (n.phase === "dep" ? " 출발" : " 도착") : n.name) : ""); }
function expect(iso, want) { const got = show(iso), ok = got.includes(want); if (!ok) fail++; console.log(ok ? "PASS" : "FAIL", iso, "|", got, ok ? "" : "| want " + want); }
expect("2026-12-04T12:00:00+09:00", "before → 02-26 한국 07:45 부산팀 SQ615 부산 김해 출발");
expect("2027-02-26T08:00:00+09:00", "next → 02-26 한국 08:50 인천팀 SQ607 인천 출발");
expect("2027-02-26T12:00:00+08:00", "13:35 부산팀 SQ615 싱가포르 창이 도착");
expect("2027-02-26T14:00:00+08:00", "14:25 인천팀 SQ607 싱가포르 창이 도착");
expect("2027-02-26T14:40:00+08:00", "next → 02-26 15:10 창이공항에서 온 가족이 만나요");
expect("2027-02-27T08:45:00+08:00", "next → 02-27 09:00 머라이언 파크에서 가족사진");
expect("2027-02-27T09:45:00+09:00", "next → 02-27 09:00 머라이언 파크에서 가족사진");
expect("2027-02-27T15:59:00+08:00", "rest [16:00까지 휴식] → 02-27 16:30 지속가능 싱가포르 갤러리");
expect("2027-02-27T16:00:30+08:00", "next → 02-27 16:30 지속가능 싱가포르 갤러리");
expect("2027-02-27T16:30:00+08:00", "next → 02-27 16:30 지속가능 싱가포르 갤러리");
expect("2027-02-27T16:32:00+08:00", "next → 02-27 18:00 가든스 바이 더 베이 온실");
expect("2027-02-28T07:40:00+08:00", "next → 02-28 08:00 리틀인디아에서 아침 식사");
expect("2027-02-28T08:30:00+08:00", "next → 02-28 10:00 하지 레인 소품 쇼핑");
expect("2027-02-28T11:10:00+08:00", "next → 02-28 12:00 블랑코 코트 새우국수");
expect("2027-02-28T15:59:00+08:00", "rest [16:00까지 휴식] → 02-28 16:00 비보시티로 출발");
expect("2027-02-28T16:00:00+08:00", "next → 02-28 16:00 비보시티로 출발");
expect("2027-02-28T16:01:00+08:00", "next → 02-28 17:10 센토사 모노레일 탑승");
expect("2027-02-27T09:31:00+08:00", "next → 02-27 12:00 엠부 뷔페");
expect("2027-03-01T23:20:00+08:00", "23:25 부산팀 SQ616 싱가포르 창이 출발");
expect("2027-03-01T23:50:00+08:00", "next → 03-02 00:10 인천팀 SQ608 싱가포르 창이 출발");
expect("2027-03-02T00:50:00+09:00", "next → 03-02 00:10 인천팀 SQ608 싱가포르 창이 출발");
expect("2027-03-02T00:20:00+08:00", "next → 03-02 한국 06:45 부산팀 SQ616 부산 김해 도착");
expect("2027-03-02T07:00:00+09:00", "next → 03-02 한국 07:25 인천팀 SQ608 인천 도착");
expect("2027-03-02T07:30:00+09:00", "done");
const days = new Set(ev.map(e => e.day)); if (days.size !== 4) { fail++; console.log("FAIL 날짜 수", [...days]); }
console.log("TZ", process.env.TZ, "anchors", ev.length, fail ? "FAILED " + fail : "ALL PASS"); process.exit(fail ? 1 : 0);
