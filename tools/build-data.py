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
fam = fam + J("family-photos.json")["photos"]  # 2026-12-05 업로드 50장·공개 자료(파일 경로는 각 행의 file)
places, copy, food, web = J("places.json"), J("stop-copy.json"), J("food.json"), J("web-photo-sources.json")
copy.pop("_comment", None); food.pop("_comment", None); places.pop("_comment", None)

# ── 검사: 깨진 연결이 있으면 빌드를 멈춰요 ──
errors = []
stop_ids = [s["id"] for d in plan for s in d["stops"]]
if len(stop_ids) != len(set(stop_ids)): errors.append("행사 ID가 겹쳐요")
card_ids = {c["id"] for c in cards}
known = set(places["places"]) | card_ids | set(places["choices"])
ZONES = ("Asia/Seoul", "Asia/Singapore")
for d in plan:
    ids = {s["id"] for s in d["stops"]}
    for s in d["stops"]:
        if s["place"] not in known: errors.append(f"{s['id']}: 모르는 장소 {s['place']}")
        if s["id"] not in copy: errors.append(f"{s['id']}: 문구가 없어요")
        if s.get("type") == "flights":
            for r in s["rows"]:
                for ph in ("dep", "arr"):
                    if r[ph]["zone"] not in ZONES: errors.append(f"{s['id']} {r['flight']}: 시간대 {r[ph]['zone']}")
        else:
            if s["zone"] not in ZONES: errors.append(f"{s['id']}: 시간대 {s['zone']}")
            if not s["time"] and not s.get("when"): errors.append(f"{s['id']}: 시각이 없으면 when(순서 안내)이 있어야 해요")
    for l in d["legs"]:
        if l["destination"] not in ids or (l.get("origin") and l["origin"] not in ids): errors.append(f"이동 {l.get('origin') or l.get('from')}→{l['destination']}: 같은 날 행사가 아니에요")
        if not l.get("origin") and l.get("from") not in known: errors.append(f"이동 출발 장소 {l.get('from')}를 몰라요")
        for seg in l.get("segments", []):
            for p in seg[:2]:
                if p not in known: errors.append(f"이동 단계의 장소 {p}를 몰라요")
        for v in l.get("via", []):
            if v not in known: errors.append(f"경유지 {v}를 몰라요")
for key, c in places["choices"].items():
    for o in c.get("options", []) + list(c.get("map", {}).values()) + [c["fallback"]]:
        if o not in known: errors.append(f"{key}: 후보 {o}를 몰라요")
        if o != c["fallback"] and o not in copy["choice"]: errors.append(f"{key}: 후보 {o}의 문구가 없어요")
for sid, o in places["optional"].items():
    if sid not in stop_ids: errors.append(f"optional {sid}: 없는 행사예요")
    for x in o.get("places", []):
        if (x[0] if isinstance(x, list) else x) not in known: errors.append(f"optional {sid}: 장소 {x}를 몰라요")
research = J("research.json")
for rid, n in research["notes"].items():
    if rid not in known: errors.append(f"조사표 ID {rid}에 해당하는 장소가 없어요")
    for num in n["reviews"] + n["official"]:
        if num not in research["sources"] or not research["sources"][num]["url"].startswith("http"): errors.append(f"조사표 {rid}: 출처 {num}의 주소가 없어요")
fam_ids = {r["id"] for r in fam}
for pid, p in places["places"].items():
    for c in p.get("cover", []):
        if c not in fam_ids: errors.append(f"{pid}: 대표 사진 {c}가 연결표에 없어요")
for c in cards:
    for i in c.get("imageIds", []):
        if i not in fam_ids: errors.append(f"카드 {c['id']}: 사진 {i}가 연결표에 없어요")
for r in fam:
    if not (root / (r.get("file") or f"photos/book/{r['id']}.webp")).exists(): errors.append(f"사진 {r['id']}: 파일이 없어요")
for pid, p in places["places"].items():
    if p.get("famCover") and p["famCover"] not in fam_ids: errors.append(f"{pid}: 대표 사진 {p['famCover']}가 없어요")
    for t in p.get("albums", []):  # 앨범 순서: "id=사진ID"(그 순서대로 먼저) 또는 "id=web:웹사진키", "stop:장소ID"
        if t.startswith("id=web:"):
            if t[7:] not in WEB_OK: errors.append(f"{pid}: 앨범의 웹 사진 {t[7:]}가 없어요")
        elif t.startswith("id=") and t[3:] not in fam_ids: errors.append(f"{pid}: 앨범 사진 {t[3:]}가 없어요")
catalog = J("catalog-groups.json")
for g in catalog["groups"]:
    for sid in g["whenPlanStops"]:
        if sid not in stop_ids: errors.append(f"목록 묶음 {g['key']}: 없는 행사 {sid}")
    for cid in g["catalogIds"]:
        if cid not in known: errors.append(f"목록 묶음 {g['key']}: 모르는 장소 {cid}")
grouped = [s for g in catalog["groups"] for s in g["whenPlanStops"]]
for sid in stop_ids:
    if sid not in grouped: errors.append(f"목록 묶음: 행사 {sid}의 날짜·시간대가 없어요")
phr, air = J("phrasebook.json"), J("inflight.json")
air_ids = {c["id"] for c in air["cards"]}
for cat in phr["categories"]:
    for pid in cat["ids"]:
        if pid not in phr["phrases"] and pid not in air_ids: errors.append(f"회화 {cat['label']}: 문장 {pid}가 없어요")
if len(air["cards"]) != 18 or sum(len(c["variants"]) for c in air["cards"]) != 21: errors.append("기내 카드는 18개·21문장이어야 해요")
stories = J("place-stories.json")
for st in stories["stories"]:
    for k in st.get("sourceKeys", []):
        if k not in stories["sources"]: errors.append(f"이야기 {st['id']}: 출처 {k}가 없어요")
route = J("route-data.json")
for sec in route["sections"]:
    for k in sec["route"] + sec["near"] + sec["extra"]:
        if k[0] != "@" and k not in route["places"]: errors.append(f"지도 {sec['id']}: 장소 {k}의 좌표가 없어요")
for p in J("little-india.json")["places"]:
    if p["id"] not in places["places"]: errors.append(f"리틀인디아 {p['id']}: 장소가 없어요")
waiting = []
for pid, p in places["places"].items():
    if p.get("web") and p["web"] not in WEB_OK: waiting.append(f"{pid}→{p['web']}")  # 사진이 들어오기 전에는 선 아이콘으로 보여요
for w in WEB_OK:
    if w not in web or not web[w].get("credit"): errors.append(f"웹 사진 {w}: 출처 표기가 없어요")
    if not (root / "photos" / "web" / f"{w}.webp").exists(): errors.append(f"웹 사진 {w}: 파일이 없어요")
if errors:
    print("\n".join(errors)); sys.exit(1)

def web_size(k):  # 크게 보기에서 웹 사진도 가족 사진처럼 넘겨 보도록 WebP 머리글에서 실제 크기를 읽어요(추가 설치 없이)
    b = (root / "photos" / "web" / f"{k}.webp").read_bytes()[:30]
    kind = b[12:16]
    if kind == b"VP8X": return {"width": 1 + int.from_bytes(b[24:27], "little"), "height": 1 + int.from_bytes(b[27:30], "little")}
    if kind == b"VP8 ": return {"width": int.from_bytes(b[26:28], "little") & 0x3FFF, "height": int.from_bytes(b[28:30], "little") & 0x3FFF}
    if kind == b"VP8L": v = int.from_bytes(b[21:25], "little"); return {"width": (v & 0x3FFF) + 1, "height": ((v >> 14) & 0x3FFF) + 1}
    return {}

art = {}
for kind in ("places", "coloring", "menu"):
    art[kind] = {p.stem: p.read_text(encoding="utf-8") for p in sorted((root / "art" / kind).glob("*.svg"))}

data = {
    "trip": "singapore-family-2027-02-26",
    "plan": plan,
    "cards": [{k: v for k, v in c.items() if k != "sourceFiles"} for c in cards],
    "fam": [{k: r[k] for k in ("id", "targets", "caption", "width", "height", "attribution", "file", "origin", "sourceLabel", "small", "hide", "no") if k in r} for r in fam],
    "web": {k: {**web[k], "file": f"photos/web/{k}.webp", **web_size(k)} for k in WEB_OK}, "catalog": catalog,
    "copy": copy, "food": food, "fieldNotes": J("field-notes.json"), "research": research["notes"], "sources": research["sources"], "art": art, **places,
    "phr": phr, "air": air, "stories": stories, "massage": J("massage-prices.json"), "guide": J("guide.json"), "route": route, "li": J("little-india.json"), "mustafaShop": J("mustafa-shopping.json"),
}
out = "/* tools/build-data.py가 만든 파일이에요. 직접 고치지 말고 data/*.json을 고친 뒤 다시 만드세요. */\nwindow.SG=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
(root / "js" / "data.js").write_text(out, encoding="utf-8")
n = [len(d["stops"]) for d in plan]; m = [len(d["legs"]) for d in plan]
print(("사진을 기다리는 자리: " + ", ".join(waiting) + "\n") if waiting else "", end="")
print(f"js/data.js {len(out.encode())} bytes · 일정 {n} = {sum(n)} · 이동 {m} = {sum(m)} · 카드 {len(cards)} · 가족 사진 연결 {len(fam)} · 웹 사진 {len(WEB_OK)}")
