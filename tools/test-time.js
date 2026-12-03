const T=require((process.argv[2]||__dirname+'/..')+'/js/time.js'),fs=require('fs');
const plan=JSON.parse(fs.readFileSync((process.argv[2]||__dirname+'/..')+'/data/singapore-plan.json')),copy=JSON.parse(fs.readFileSync((process.argv[2]||__dirname+'/..')+'/data/stop-copy.json'));
const ev=T.timeline(plan,copy);let fail=0;
function show(iso){const st=T.status(ev,Date.parse(iso));return st.kind+(st.rest?' ['+st.rest.restUntil+'까지 휴식]':'')+(st.next?' → '+(st.next.date.slice(5)+' '+T.clock(st.next)+' '+st.next.name):'')}
function expect(iso,want){const got=show(iso);const ok=got.includes(want);if(!ok)fail++;console.log(ok?'PASS':'FAIL',iso,'|',got,ok?'':'| want '+want)}
expect('2026-12-03T17:13:00+09:00','before → 02-26 한국 07:45 부산 김해공항 출발');
expect('2027-02-26T07:00:00+09:00','next → 02-26 한국 07:45');
expect('2027-02-26T08:00:00+09:00','한국 08:50 인천공항 출발');
expect('2027-02-26T12:00:00+08:00','13:35 창이공항 도착 · 부산');
expect('2027-02-27T08:45:00+08:00','next → 02-27 09:00 마리나베이 수변 산책');
expect('2027-02-27T09:45:00+09:00','next → 02-27 09:00 마리나베이 수변 산책'); // 같은 순간을 서울 시각으로
expect('2027-02-27T15:00:00+08:00','rest [16:30까지 휴식] → 02-27 17:00 지속가능 싱가포르 갤러리');
expect('2027-02-28T15:00:00+08:00','rest [16:30까지 휴식] → 02-28 16:30 비보시티로 출발');
expect('2027-02-28T23:00:00+08:00','next → 03-01 08:00 체크아웃');
expect('2027-03-01T23:20:00+08:00','23:25 부산행 출발');
expect('2027-03-01T23:50:00+08:00','next → 03-02 00:10 인천행 출발');
expect('2027-03-02T00:50:00+09:00','next → 03-02 00:10 인천행 출발'); // 서울 3/2 00:50 = 싱가포르 3/1 23:50
expect('2027-03-02T00:12:00+08:00','done');
// 시간대 독립성: TZ 환경변수를 바꿔도 같은 결과
console.log('TZ',process.env.TZ,'events',ev.length,fail?('FAILED '+fail):'ALL PASS');process.exit(fail?1:0);
