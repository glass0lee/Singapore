from pathlib import Path
import base64, json
root=Path(__file__).resolve().parent
template=json.loads((root/'family-import-template.json').read_text(encoding='utf-8'))
for item in template['entries']:
    item['bytesBase64']=base64.b64encode((root/item.pop('path')).read_bytes()).decode('ascii')
(root/'singapore-family-photos.json').write_text(json.dumps(template,ensure_ascii=False),encoding='utf-8')
