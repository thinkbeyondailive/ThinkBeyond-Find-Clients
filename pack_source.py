from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
root=Path(__file__).resolve().parent
target=root/'backend/corresponding-source.zip'
with ZipFile(target,'w',ZIP_DEFLATED) as z:
    for p in sorted(root.rglob('*')):
        if not p.is_file() or p==target or p==root/"backend/staging/ThinkBeyond-AI-Lead-Scraper.zip":continue
        rel=p.relative_to(root)
        if any(x in {'__pycache__','.engine','.git','.env','data'} for x in rel.parts) or p.suffix=='.pyc':continue
        z.write(p,rel.as_posix())
with ZipFile(target) as z:
    assert z.testzip() is None
    assert 'backend/kit/LICENSE' in z.namelist() and 'backend/gateway.py' in z.namelist()
print(target.name, target.stat().st_size)
