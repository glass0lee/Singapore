#!/usr/bin/env python3
"""data/breakfast-photos.todo.json에 적은 사진을 앱 파일로 넣어요.
- photos/incoming/<파일>을 긴 변 1200px WebP로 바꿔 photos/web/<키>.webp에 저장
- 출처·촬영자·이용 조건이 빈 칸이면 넣지 않아요(공개 저장소에 올라가는 사진이라서요)
그다음 python3 tools/build-data.py && python3 tools/build-precache.py"""
import json, pathlib, sys
from PIL import Image, ImageOps
root = pathlib.Path(__file__).resolve().parent.parent
todo = json.loads((root / "data/breakfast-photos.todo.json").read_text(encoding="utf-8")); todo.pop("_comment", None)
src_path = root / "data/web-photo-sources.json"; sources = json.loads(src_path.read_text(encoding="utf-8"))
done, skipped = [], []
for key, m in todo.items():
    need = [k for k in ("incoming", "caption", "page", "credit", "license", "licenseUrl") if not m.get(k)]
    f = root / "photos/incoming" / m.get("incoming", "")
    if need or not f.is_file() or "(" in m["caption"]:
        skipped.append(f"{key}: " + (", ".join(need) or "캡션 정리 필요" if need or "(" in m["caption"] else "파일 없음")); continue
    im = ImageOps.exif_transpose(Image.open(f)).convert("RGB"); im.thumbnail((1200, 1200))
    im.save(root / "photos/web" / f"{key}.webp", "WEBP", quality=82)
    sources[key] = {"caption": m["caption"], "page": m["page"], "credit": m["credit"], "license": m["license"], "licenseUrl": m["licenseUrl"], "file": f"web-photos/{key}.webp", "note": "원본을 회전 정보에 맞추고 긴 변 1200px WebP로 줄였어요."}
    done.append(key)
src_path.write_text(json.dumps(sources, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("넣음:", done or "없음"); print("건너뜀:", skipped or "없음"); sys.exit(0 if done or not skipped else 1)
