/* 손글씨 한 줄(즉석사진 아래 메모·날짜별 제목).
   확정 시안 1A의 펜 글씨와 같은 방식이에요: 자모 획(100×100 칸)을 음절 틀에 맞춰 놓고 조금씩 기울여요.
   글꼴 파일을 내려받지 않으므로 오프라인에서도 똑같이 보여요. 읽는 프로그램에는 aria-label로 글자를 알려 줘요.
   자모 획 가운데 ㄷ·ㅋ·ㅠ·ㅒ·ㅖ는 시안의 획에 맞춰 새로 그렸고, 나머지는 시안 1A에서 가져왔어요. */
(function () {
  const C = {
    "ㄱ": "M10 22 Q48 18 86 14 Q84 44 64 78",
    "ㄴ": "M18 15 Q15 49 14 79 Q45 82 87 73",
    "ㄷ": "M84 15 Q50 19 15 22 L12 78 Q49 78 87 70",
    "ㄹ": "M10 23 Q44 16 83 16 L76 43 L22 50 Q18 62 17 78 Q49 79 90 69",
    "ㅁ": "M14 21 Q10 48 12 82 M13 24 Q44 17 83 14 L77 77 Q44 77 13 82",
    "ㅂ": "M14 18 Q12 53 11 81 Q48 77 80 72 L85 13 M14 50 Q47 49 81 41",
    "ㅅ": "M56 15 Q49 46 12 79 M47 49 Q61 64 86 73",
    "ㅇ": "M52 19 C67 13 87 22 83 45 C78 68 56 83 32 79 C11 73 10 54 18 38 Q29 23 49 21",
    "ㅈ": "M11 23 Q48 19 84 15 M58 21 Q52 48 13 78 M49 51 Q70 68 85 70",
    "ㅊ": "M35 9 Q49 8 58 7 M10 30 Q49 26 88 22 M55 28 Q51 52 13 81 M48 53 Q68 68 86 73",
    "ㅋ": "M10 22 Q48 18 86 14 Q84 44 64 78 M15 50 Q46 46 78 41",
    "ㅌ": "M84 14 Q51 19 16 23 L11 79 Q49 77 86 70 M14 50 Q46 47 75 41",
    "ㅍ": "M9 26 Q47 21 90 17 M24 28 Q26 48 24 70 M65 24 L60 66 M7 77 Q51 74 90 65",
    "ㅎ": "M36 10 Q48 9 58 7 M9 32 Q49 29 86 23 M53 43 C72 37 83 48 75 63 C67 77 46 85 30 78 C13 70 18 55 31 48 Q38 43 49 42"
  };
  const DOUBLE = { "ㄲ": "ㄱㄱ", "ㄸ": "ㄷㄷ", "ㅃ": "ㅂㅂ", "ㅆ": "ㅅㅅ", "ㅉ": "ㅈㅈ", "ㄳ": "ㄱㅅ", "ㄵ": "ㄴㅈ", "ㄶ": "ㄴㅎ", "ㄺ": "ㄹㄱ", "ㄻ": "ㄹㅁ", "ㄼ": "ㄹㅂ", "ㄽ": "ㄹㅅ", "ㄾ": "ㄹㅌ", "ㄿ": "ㄹㅍ", "ㅀ": "ㄹㅎ", "ㅄ": "ㅂㅅ" };
  const V = { // 세로 모음
    "ㅏ": "M44 8 Q45 48 39 92 M44 45 Q56 45 79 40", "ㅐ": "M26 12 L20 87 M27 48 L66 43 M73 5 L64 93",
    "ㅑ": "M42 8 L38 92 M44 34 L79 28 M43 57 L76 51", "ㅒ": "M26 12 L20 87 M27 38 L66 33 M27 59 L65 54 M73 5 L64 93",
    "ㅓ": "M63 6 Q62 48 58 93 M15 52 Q39 49 60 45", "ㅔ": "M48 13 L41 87 M10 48 L44 43 M83 5 L76 92",
    "ㅕ": "M62 7 L56 93 M17 36 L60 30 M18 62 L58 54", "ㅖ": "M48 13 L41 87 M10 38 L45 33 M10 60 L43 55 M83 5 L76 92",
    "ㅣ": "M55 6 Q54 50 48 93"
  };
  const H = { // 가로 모음
    "ㅗ": "M51 14 L47 68 M6 78 Q49 72 93 70", "ㅛ": "M30 20 L28 66 M66 17 L62 63 M6 77 Q52 70 95 67",
    "ㅜ": "M6 30 Q50 24 92 23 M49 27 Q48 53 44 88", "ㅠ": "M6 30 Q50 24 92 23 M35 27 Q34 55 29 86 M65 25 Q64 54 60 88",
    "ㅡ": "M6 57 Q50 51 93 50"
  };
  const MIX = { "ㅘ": "ㅗㅏ", "ㅙ": "ㅗㅐ", "ㅚ": "ㅗㅣ", "ㅝ": "ㅜㅓ", "ㅞ": "ㅜㅔ", "ㅟ": "ㅜㅣ", "ㅢ": "ㅡㅣ" };
  const CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ", JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ";
  const JONG = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"];

  const path = (tx, ty, sx, sy, d) => '<path transform="translate(' + tx + " " + ty + ") scale(" + sx + " " + sy + ')" d="' + d + '" vector-effect="non-scaling-stroke"/>';
  /* 자음 하나(쌍자음·겹받침은 반씩 나눠) */
  function cons(j, tx, ty, sx, sy) {
    const pair = DOUBLE[j];
    if (!pair) return path(tx, ty, sx, sy, C[j] || C["ㅇ"]);
    const half = sx / 2, gap = sx * 47;
    return path(tx, ty, +(half * 1.02).toFixed(3), sy, C[pair[0]]) + path(+(tx + gap).toFixed(1), ty, +(half * 1.06).toFixed(3), sy, C[pair[1]]);
  }
  function syllable(ch) {
    const n = ch.charCodeAt(0) - 0xac00, c = CHO[Math.floor(n / 588)], v = JUNG[Math.floor((n % 588) / 28)], f = JONG[n % 28];
    let s = "";
    if (MIX[v]) {
      const [h, w] = MIX[v];
      s = f ? cons(c, 2, 3, .24, .18) + path(0, 18, .27, .12, H[h]) + path(22, 0, .21, .30, V[w])
            : cons(c, 2, 3, .24, .24) + path(0, 24, .27, .16, H[h]) + path(22, 0, .21, .43, V[w]);
    } else if (H[v]) {
      s = f ? cons(c, 8, 3, .25, .19) + path(1, 18, .39, .12, H[v]) : cons(c, 8, 2, .25, .27) + path(1, 26, .39, .16, H[v]);
    } else {
      s = f ? cons(c, 0, 4, .24, .23) + path(19, 0, .23, .30, V[v]) : cons(c, 0, 4, .24, .33) + path(19, 0, .23, .42, V[v]);
    }
    if (f) s += cons(f, 6, 29, .29, .15);
    return s;
  }
  /* 글자마다 살짝 다른 기울기(같은 글에는 늘 같은 모양) */
  function wobble(seed) { let x = Math.sin(seed * 12.9898) * 43758.5453; return x - Math.floor(x); }

  function pen(text, cls) {
    let x = 4, out = "", i = 0;
    for (const ch of String(text)) {
      i++;
      if (ch === " ") { x += 13; continue; }
      const code = ch.charCodeAt(0), r = (wobble(code + i * 7) * 6.5 - 5.2).toFixed(1), y = (3 + wobble(code * 3 + i) * 2.2).toFixed(1);
      if (ch >= "가" && ch <= "힣") {
        out += '<g transform="translate(' + x.toFixed(1) + " " + y + ") rotate(" + r + ' 20 25) skewX(-4)">' + syllable(ch) + "</g>";
        x += 36.5 + wobble(code + i) * 3;
      } else { // 숫자·영문·기호는 기울인 글자로
        out += '<text x="' + (x + 2).toFixed(1) + '" y="38" font-size="30" font-style="italic" fill="currentColor" stroke="none" transform="rotate(' + r + " " + x.toFixed(1) + ' 30)">' + ch.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c])) + "</text>";
        x += 20;
      }
    }
    const w = Math.round(x + 6);
    return '<svg role="img" aria-label="' + String(text).replace(/"/g, "&quot;") + '" class="pen ' + (cls || "") + '" viewBox="0 0 ' + w + ' 54" fill="none" stroke="currentColor" stroke-width="2.25" stroke-linecap="round" stroke-linejoin="round">' + out + "</svg>";
  }
  window.pen = pen;
})();
