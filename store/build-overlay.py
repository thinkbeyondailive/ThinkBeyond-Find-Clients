from pathlib import Path
import json
root=Path(__file__).resolve().parent
parts=[]
for name, file in [('tbFcHtml','find-clients.html'),('tbFcCss','find-clients.css'),('tbFcJs','find-clients.js')]:
    parts.append('const '+name+' = '+json.dumps((root/file).read_text(encoding='utf-8'),ensure_ascii=True)+';')
parts.append((root/'worker-overlay-source.js').read_text(encoding='utf-8'))
(root/'worker-overlay.js').write_text('\n'.join(parts)+'\n',encoding='utf-8')
