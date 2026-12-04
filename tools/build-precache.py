#!/usr/bin/env python3
"""오프라인에 필요한 앱 파일 목록(offline-files.js)을 SHA-256과 함께 만들어요. 상하이 tools/build-precache.py와 같은 형식이에요.
예약서·예약번호는 넣지 않아요(각자 휴대폰에만 보관). 웹 사진·책 사진·가족 업로드 사진(13·34번 포함 보관)·공개 자료 사진·국기·동선지도 바탕과 Leaflet이 앱 파일에 들어 있어요. 사용: python3 tools/build-precache.py"""
import hashlib, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
paths = ["index.html", "manifest.webmanifest", "css/app.css", "css/leaflet.css", "maps/NOTICE.txt", "maps/leaflet-copyright.txt"]
paths += sorted(str(p.relative_to(root)) for d in ("js", "js/vendor", "icons", "photos/web", "photos/book", "photos/family", "photos/extra", "photos/guide", "photos/little-india") for p in (root / d).glob("*") if p.is_file())
files = []
for rel in paths:
    b = (root / rel).read_bytes()
    files.append({"path": rel, "size": len(b), "sha256": hashlib.sha256(b).hexdigest()})
version = "sg1-" + hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()[:10]
out = "/* tools/build-precache.py가 만든 파일이에요. 직접 고치지 마세요. */\nself.PRECACHE = " + json.dumps({"version": version, "files": files}, ensure_ascii=False, indent=1) + ";\n"
(root / "offline-files.js").write_text(out, encoding="utf-8")
print(version, len(files), "files", sum(f["size"] for f in files), "bytes")
