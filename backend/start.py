#!/usr/bin/env python3
"""Supervise the exact upstream engine (loopback-only) and its authenticated gateway."""
import os, subprocess, sys, secrets, signal, time
from pathlib import Path

root=Path(__file__).resolve().parent
if len(os.environ.get("TB_GATEWAY_KEY",""))<32:
    raise SystemExit("Set a random TB_GATEWAY_KEY (32+ characters).")
# Internal-only secret, never sent to the storefront.
os.environ["SCRAPER_API_KEY"]=secrets.token_hex(32)
os.environ["SCRAPER_HEADLESS"]="1"
Path("/data/jobs").mkdir(parents=True,exist_ok=True)
chrome=os.environ.get("CHROME","/usr/bin/chromium")
subprocess.run([chrome,"--version"],check=True,timeout=20)
engine=subprocess.Popen([sys.executable,str(root/"kit/engine/serve.py"),"--host","127.0.0.1","--port","8080","--data","/data/jobs"],cwd=root/"kit")
gateway=None
failed=False
def stop(*_):
    raise KeyboardInterrupt
signal.signal(signal.SIGTERM,stop)
signal.signal(signal.SIGINT,stop)
try:
    gateway=subprocess.Popen([sys.executable,str(root/"gateway.py")],cwd=root)
    while engine.poll() is None and gateway.poll() is None:time.sleep(1)
    failed=True
except KeyboardInterrupt:
    pass
finally:
    for p in [gateway,engine]:
        if p and p.poll() is None:p.terminate()
    for p in [gateway,engine]:
        if p:
            try:p.wait(timeout=15)
            except subprocess.TimeoutExpired:p.kill();p.wait()
if failed:raise SystemExit(1)
