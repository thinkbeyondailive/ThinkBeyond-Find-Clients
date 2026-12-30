"""Build the self-contained local distribution from the exact bundled source."""
from pathlib import Path
import zipfile
root=Path(__file__).resolve().parent
target=root/"backend/staging/ThinkBeyond-AI-Lead-Scraper.zip"
include=("local","backend/kit")
with zipfile.ZipFile(target,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    seen=set()
    for directory in include:
        base=root/directory
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.is_symlink():continue
            rel=p.relative_to(base)
            if any(part in {"__pycache__",".engine",".git",".env","data","jobs"} for part in rel.parts) or p.suffix==".pyc":continue
            filename=("ThinkBeyond-AI-Lead-Scraper/"+("upstream/" if directory=="backend/kit" else "")+rel.as_posix())
            if filename.casefold() in seen:raise ValueError("Duplicate archive path")
            seen.add(filename.casefold());z.write(p,filename)
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    for name in ("01-Start.cmd","02-Stop.cmd","03-Status.cmd","launcher.py","LICENSE","READ-ME-FIRST.txt","upstream/engine/serve.py","upstream/engine/thinkbeyond_viewer.py","upstream/LICENSE"):
        assert "ThinkBeyond-AI-Lead-Scraper/"+name in z.namelist(),name
print(target.name,target.stat().st_size)
