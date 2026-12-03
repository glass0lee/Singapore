#!/usr/bin/env python3
"""data/*.json → js/data.js (앱이 읽는 단 하나의 일정 데이터).
일정·이동의 원본은 data/singapore-plan.json 하나예요. 이 스크립트는 값을 바꾸지 않고 묶기만 해요.
사용: python3 tools/build-data.py   (그다음 python3 tools/build-precache.py)"""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
J = lambda n: json.loads((root / "data" / n).read_text(encoding="utf-8"))

# 웹 사진 19장을 모두 기본 대표 사진으로 넣어요(가족 결정, 2026-12-03). 출처·크레디트는 화면에 함께 보여요.
# 라이선스가 적힌 것은 fire·flower 2장뿐이고 나머지는 이용 조건이 확인되지 않았어요. 빼려면 여기서 ID를 지우면 아이콘/책 사진으로 돌아가요.
WEB_OK = sorted(json.loads((root / "data" / "web-photo-sources.json").read_text(encoding="utf-8")))

plan, cards, fam = J("singapore-plan.json"), J("book-cards.json"), J("family-photo-links.json")
places, copy, food, web = J("places.json"), J("stop-copy.json"), J("food.json"), J("web-photo-sources.json")
copy.pop("_comment", None); food.pop("_comment", None); places.pop("_comment", None)

# ── 검사: 깨진 연결이 있으면 빌드를 멈춰요 ──
errors = []
stop_ids = [s["id"] for d in plan for s in d["stops"]]
if len(stop_ids) != len(set(stop_ids)): errors.append("행사 ID가 겹쳐요")
card_ids = {c["id"] for c in cards}
known = set(places["places"]) | card_ids | set(places["choices"])
for d in plan:
    ids = {s["id"] for s in d["stops"]}
    for s in d["stops"]:
        if s["place"] not in known: errors.append(f"{s['id']}: 모르는 장소 {s['place']}")
        if s["id"] not in copy: errors.append(f"{s['id']}: 문구가 없어요")
        if s["zone"] not in ("Asia/Seoul", "Asia/Singapore"): errors.append(f"{s['id']}: 시간대 {s['zone']}")
    for l in d["legs"]:
        if l["origin"] not in ids or l["destination"] not in ids: errors.append(f"이동 {l['origin']}→{l['destination']}: 같은 날 행사가 아니에요")
        for seg in l.get("segments", []):
            for p in seg[:2]:
                if p not in known: errors.append(f"이동 단계의 장소 {p}를 몰라요")
fam_ids = {r["id"] for r in fam}
for pid, p in places["places"].items():
    for c in p.get("cover", []):
        if c not in fam_ids: errors.append(f"{pid}: 대표 사진 {c}가 연결표에 없어요")
for c in cards:
    for i in c.get("imageIds", []):
        if i not in fam_ids: errors.append(f"카드 {c['id']}: 사진 {i}가 연결표에 없어요")
for r in fam:
    if not (root / "photos" / "book" / f"{r['id']}.webp").exists(): errors.append(f"책 사진 {r['id']}: 파일이 없어요")
for pid, p in places["places"].items():
    if p.get("web") and p["web"] not in WEB_OK: errors.append(f"{pid}: 웹 사진 {p['web']}가 없어요")
for w in WEB_OK:
    if w not in web or not web[w].get("credit"): errors.append(f"웹 사진 {w}: 출처 표기가 없어요")
    if not (root / "photos" / "web" / f"{w}.webp").exists(): errors.append(f"웹 사진 {w}: 파일이 없어요")
if errors:
    print("\n".join(errors)); sys.exit(1)

art = {}
for kind in ("places", "coloring", "menu"):
    art[kind] = {p.stem: p.read_text(encoding="utf-8") for p in sorted((root / "art" / kind).glob("*.svg"))}

data = {
    "trip": "singapore-family-2027-02-26",
    "plan": plan,
    "cards": [{k: v for k, v in c.items() if k != "sourceFiles"} for c in cards],
    "fam": [{k: r[k] for k in ("id", "targets", "caption", "width", "height", "attribution") if k in r} for r in fam],
    "web": {k: {**web[k], "file": f"photos/web/{k}.webp"} for k in WEB_OK},
    "copy": copy, "food": food, "art": art, **places,
}
out = "/* tools/build-data.py가 만든 파일이에요. 직접 고치지 말고 data/*.json을 고친 뒤 다시 만드세요. */\nwindow.SG=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
(root / "js" / "data.js").write_text(out, encoding="utf-8")
n = [len(d["stops"]) for d in plan]; m = [len(d["legs"]) for d in plan]
print(f"js/data.js {len(out.encode())} bytes · 일정 {n} = {sum(n)} · 이동 {m} = {sum(m)} · 카드 {len(cards)} · 가족 사진 연결 {len(fam)} · 웹 사진 {len(WEB_OK)}")
