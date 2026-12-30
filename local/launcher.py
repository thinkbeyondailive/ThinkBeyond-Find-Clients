"""ThinkBeyond AI Lead Scraper: bundled, localhost-only Windows launcher (AGPL-3.0)."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import webbrowser

ROOT = Path(__file__).resolve().parent
UPSTREAM = ROOT / "upstream"

def main():
    parser=argparse.ArgumentParser(description="ThinkBeyond AI Lead Scraper (local)")
    parser.add_argument("action",choices=["start","stop","status"])
    args=parser.parse_args()
    if sys.version_info < (3,9):
        print("Install Python 3.9 or newer from https://www.python.org/downloads/windows/")
        return 1
    if not all((UPSTREAM / name).is_file() for name in ("LICENSE","scripts/engine.py","engine/serve.py","engine/thinkbeyond_viewer.py")):
        print("The package is incomplete. Extract the entire ZIP into a new folder.")
        return 1
    if args.action=="start":
        print("THINKBEYOND AI LEAD SCRAPER | Local version")
        print("Source: Google Maps Scraper Kit 2.5.2 (AGPL-3.0) + ThinkBeyond results viewer.")
        print("Runs on your own computer. Use only where authorized and respect source terms.")
        print("If a compatible browser is missing, the engine may download a verified Chrome for Testing build.")
        if input("Start the bundled source code? [y/N]: ").strip().lower() not in {"y","yes"}:
            return 0
    # This fresh installation is loopback-only. The bundled engine owns its state and database.
    env=dict(os.environ,SCRAPER_PORT="8080",SCRAPER_BASE_URL="http://127.0.0.1:8080",SCRAPER_HEADLESS="1")
    code=subprocess.run([sys.executable,str(UPSTREAM/"scripts/engine.py"),args.action],cwd=UPSTREAM,env=env).returncode
    if code==0 and args.action=="start":
        url="http://127.0.0.1:8080"
        print("Open " + url + " in your browser.")
        webbrowser.open(url)
    return code

if __name__=="__main__":
    try:sys.exit(main())
    except (OSError,KeyboardInterrupt) as e:
        print("Could not complete: "+str(e))
        sys.exit(1)
