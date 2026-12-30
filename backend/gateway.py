"""A narrow, authenticated, session-isolated adapter for the original local scraper.
AGPL-3.0; do not expose the upstream engine port. Only the storefront Worker can call this gateway.
"""
import hmac
import http.client
import json
import math
import os
from contextlib import contextmanager
from pathlib import Path
import re
import secrets
import sqlite3
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SESSION = re.compile(r"[a-f0-9]{64}\Z")
JOB = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\Z")
CONTROLS = re.compile(r"[\x00-\x1f\x7f]")
FIELDS = ("title","category","address","review_rating","review_count","phone","emails","website","latitude","longitude","place_id","link","instagram","facebook","linkedin","tiktok","youtube","x")
MAX_BODY = 8192
MAX_RESPONSE = 8 * 1024 * 1024
TERMINAL = {"ok", "failed"}

class Problem(Exception):
    def __init__(self, status, msg):
        self.status, self.msg = status, msg

class Engine:
    def __init__(self, port, key):
        self.port, self.key = port, key
    def call(self, method, path, data=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        headers = {"X-API-Key": self.key, "Accept": "application/json"}
        body = None
        if data is not None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        try:
            conn.request(method, path, body, headers)
            r = conn.getresponse()
            raw = r.read(MAX_RESPONSE+1)
            if len(raw) > MAX_RESPONSE:
                raise Problem(502, "Engine response is too large.")
            if r.status == 404:
                raise Problem(404, "Job or results not found yet.")
            if not 200 <= r.status < 300:
                raise Problem(502, "The search engine is temporarily unavailable.")
            return json.loads(raw)
        except Problem:
            raise
        except (OSError, ValueError, http.client.HTTPException):
            raise Problem(503, "The search engine is temporarily unavailable.") from None
        finally:
            conn.close()

def text(value, length, label):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > length or CONTROLS.search(value):
        raise Problem(400, "Invalid " + label + ".")
    return value.strip()

def boolopt(data, key, default=False):
    val = data.get(key, default)
    if type(val) is not bool:
        raise Problem(400, "Invalid " + key + ".")
    return val

def intopt(data, key, default, low, high):
    val = data.get(key, default)
    if type(val) is not int or not low <= val <= high:
        raise Problem(400, f"{key} must be {low}–{high}.")
    return val

def validate(data, browser_sites=False):
    if not isinstance(data,dict):
        raise Problem(400,"Invalid job.")
    # Never forward proxy URLs or arbitrary upstream job fields. Only supported options.
    allowed = {"categories","location","country","lang","lat","lon","zoom","depth","max_time","email","socials","browser_sites","verify_emails"}
    if set(data)-allowed:
        raise Problem(400,"Unsupported search option.")
    cats = data.get("categories")
    if not isinstance(cats,list) or not 1 <= len(cats) <= 3:
        raise Problem(400,"Choose 1–3 business categories per city.")
    cats = list(dict.fromkeys(text(c,90,"category") for c in cats))
    city = text(data.get("location"),120,"location")
    lang = text(data.get("lang","en"),2,"language").lower()
    country = data.get("country","")
    if not re.fullmatch("[a-z]{2}",lang) or not isinstance(country,str) or not re.fullmatch("[A-Za-z]{0,2}",country) or len(country)==1:
        raise Problem(400,"Use two-letter language and country codes.")
    keywords = [c+" in "+city for c in cats]
    render = boolopt(data,"browser_sites")
    if render and not browser_sites:
        raise Problem(400,"Website rendering is not available on this server.")
    params = dict(name=(keywords[0]+(f" +{len(keywords)-1} more" if len(keywords)>1 else ""))[:200],keywords=keywords,
        lang=lang,country=country.lower(),zoom=intopt(data,"zoom",15,1,21),depth=intopt(data,"depth",5,1,5),
        max_time=intopt(data,"max_time",600,60,600),email=boolopt(data,"email",True),socials=boolopt(data,"socials",True),
        browser_sites=render,verify_emails=boolopt(data,"verify_emails"),reviews_max=0)
    lat,lon=data.get("lat"),data.get("lon")
    if lat is not None or lon is not None:
        if type(lat) not in (str,int,float) or type(lon) not in (str,int,float):
            raise Problem(400,"Both coordinates are required.")
        try: a,b=float(lat),float(lon)
        except (ValueError,OverflowError): raise Problem(400,"Invalid coordinates.") from None
        if not math.isfinite(a) or not math.isfinite(b) or not -90<=a<=90 or not -180<=b<=180:
            raise Problem(400,"Invalid coordinates.")
        params["lat"],params["lon"]=str(a),str(b)
    return params

def public_job(raw):
    if not isinstance(raw,dict) or not JOB.fullmatch(str(raw.get("ID",""))):
        raise Problem(502,"Invalid engine response.")
    p = raw.get("Progress") or {}
    def num(v, cap=999999):
        return min(cap,max(0,int(v))) if type(v) in (int,float) and math.isfinite(v) else 0
    status = raw.get("Status")
    if status not in ("pending","working","ok","failed"):
        status = "pending"
    # Do not expose exception text, local paths, or scraped text in error messages.
    rawerr = raw.get("Error")
    message = ("The engine could not finish the search; any available results are retained." if rawerr else "")
    return dict(id=raw["ID"],name=str(raw.get("Name",""))[:200],created=str(raw.get("Date",""))[:40],
        status=status,error=message,progress=dict(percent=num(p.get("percent"),100),places=num(p.get("places")),
        stage=str(p.get("stage",""))[:30],keywords_done=num(p.get("keywords_done")),keywords_total=num(p.get("keywords_total"))))

def sanitize_rows(rows):
    if not isinstance(rows,list):
        raise Problem(502,"Invalid result response.")
    out=[]
    size=0
    for row in rows[:500]:
        if not isinstance(row,dict) or not row.get("title"):continue
        clean={k:str(row[k])[:2000] for k in FIELDS if isinstance(row.get(k),(str,int,float))}
        size+=len(json.dumps(clean,ensure_ascii=False).encode("utf-8"))+2
        if size>3*1024*1024:break
        out.append(clean)
    return out

class Gateway:
    def __init__(self, db, engine, key, source, enabled=False, browser_sites=False, global_limit=20, session_limit=3, max_active=4):
        self.db,self.engine,self.key,self.source=Path(db),engine,key,Path(source)
        self.enabled,self.browser_sites=enabled,browser_sites
        self.global_limit,self.session_limit,self.max_active=global_limit,session_limit,max_active
        self.lock=threading.RLock()
        self.db.parent.mkdir(parents=True,exist_ok=True)
        with self.conn() as c:
            c.executescript("CREATE TABLE IF NOT EXISTS owned (id TEXT PRIMARY KEY, session TEXT NOT NULL, created INTEGER NOT NULL); CREATE INDEX IF NOT EXISTS owner_idx ON owned(session,created); CREATE TABLE IF NOT EXISTS starts (session TEXT NOT NULL, created INTEGER NOT NULL); CREATE INDEX IF NOT EXISTS starts_idx ON starts(created,session);")
    @contextmanager
    def conn(self):
        c=sqlite3.connect(self.db,timeout=10)
        try:
            with c:yield c
        finally:c.close()
    def require_enabled(self):
        if not self.enabled or not self.source.is_file():
            raise Problem(503,"Online search is not activated.")
    def health(self):
        if not self.enabled or not self.source.is_file():
            return {"ready":False,"browser_sites":False}
        try:self.engine.call("GET","/api/v1/jobs")
        except Problem:return {"ready":False,"browser_sites":False}
        return {"ready":True,"browser_sites":self.browser_sites,"engine":"Google Maps Scraper Kit 2.5.2","per_session_daily":self.session_limit,"global_daily":self.global_limit}
    def owns(self, session, jid):
        with self.conn() as c:
            if not c.execute("SELECT 1 FROM owned WHERE id=? AND session=?",(jid,session)).fetchone():
                raise Problem(404,"Job not found.")
    def list(self, session):
        with self.conn() as c:
            ids={r[0] for r in c.execute("SELECT id FROM owned WHERE session=? ORDER BY created DESC LIMIT 50",(session,))}
        raw=self.engine.call("GET","/api/v1/jobs") or []
        return [public_job(j) for j in raw if isinstance(j,dict) and j.get("ID") in ids]
    def create(self, session, body):
        self.require_enabled()
        params=validate(body,self.browser_sites)
        with self.lock:
            now=int(time.time()); cutoff=now-86400
            with self.conn() as c:
                c.execute("DELETE FROM starts WHERE created<?",(cutoff,))
                count=c.execute("SELECT count(*) FROM starts WHERE created>=?",(cutoff,)).fetchone()[0]
                own=c.execute("SELECT count(*) FROM starts WHERE created>=? AND session=?",(cutoff,session)).fetchone()[0]
                if count>=self.global_limit or own>=self.session_limit:
                    raise Problem(429,"Daily search limit reached. Try again tomorrow.")
                raw=self.engine.call("GET","/api/v1/jobs") or []
                if sum(j.get("Status") not in TERMINAL for j in raw if isinstance(j,dict))>=self.max_active:
                    raise Problem(429,"All search slots are busy. Try again later.")
                # Spend a quota slot even if starting the engine request fails.
                c.execute("INSERT INTO starts VALUES (?,?)",(session,now))
            raw=self.engine.call("POST","/api/v1/jobs",params)
            jid=raw.get("id") if isinstance(raw,dict) else None
            if not isinstance(jid,str) or not JOB.fullmatch(jid):
                raise Problem(502,"Invalid job response.")
            try:
                with self.conn() as c:c.execute("INSERT INTO owned VALUES (?,?,?)",(jid,session,now))
            except sqlite3.Error:
                # Never leave a newly-created job exposed to another session.
                try:self.engine.call("DELETE","/api/v1/jobs/"+jid)
                except Problem:pass
                raise
            return {"id":jid}
    def results(self,session,jid):
        self.owns(session,jid)
        try:raw=self.engine.call("GET",f"/api/v1/jobs/{jid}/download?format=json")
        except Problem as e:
            if e.status==404:return {"rows":[],"source":"Google Maps Scraper Kit"}
            raise
        rows=sanitize_rows(raw)
        return {"rows":rows,"source":"Google Maps Scraper Kit","truncated":len(raw)>len(rows)}
    def delete(self,session,jid):
        with self.lock:
            self.owns(session,jid)
            try:self.engine.call("DELETE","/api/v1/jobs/"+jid)
            except Problem as e:
                if e.status!=404:raise
            with self.conn() as c:c.execute("DELETE FROM owned WHERE id=? AND session=?",(jid,session))
        return {"deleted":True}
    def cleanup(self):
        with self.lock:
            with self.conn() as c:
                old=c.execute("SELECT id,session FROM owned WHERE created<?",(int(time.time())-7*86400,)).fetchall()
            for jid,s in old:
                try:self.delete(s,jid)
                except Problem:pass

class Handler(BaseHTTPRequestHandler):
    protocol_version="HTTP/1.0"
    timeout=25
    def log_message(self, *args):pass
    def end_headers(self):
        if getattr(self, "_stage_response", False):
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-src https://www.google.com/maps/embed; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; object-src 'none'")
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            if getattr(self, "_stage_cookie", None):
                self.send_header("Set-Cookie", "__Host-tbfc="+self._stage_cookie+"; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=604800")
        super().end_headers()
    def staging_route(self, parsed):
        """Optional Render-only browser facade. Shares exactly the same gateway and global quota."""
        root=self.server.staging_root
        origin=self.server.staging_origin
        if not root or not origin:return False,None
        path=parsed.path;method=self.command
        assets={"/find-clients":("find-clients.html","text/html"),"/studio/find-clients/v2.css":("find-clients.css","text/css"),"/studio/find-clients/v2.js":("find-clients.js","application/javascript")}
        if path not in assets and path not in ("/","/find-clients/source.zip") and not path.startswith("/api/find-clients/"):
            return False,None
        self._stage_response=True
        match=re.search(r"(?:^|;\s*)__Host-tbfc=([a-f0-9]{64})(?:;|$)",self.headers.get("Cookie",""))
        session=match.group(1) if match else secrets.token_hex(32)
        if not match:self._stage_cookie=session
        if path=="/":
            if method!="GET":raise Problem(405,"Method not allowed.")
            self.send_response(302);self.send_header("Location","/find-clients");self.send_header("Cache-Control","no-store");self.end_headers()
            return True,None
        if path in assets:
            if method!="GET":raise Problem(405,"Method not allowed.")
            name,mime=assets[path];raw=(root/name).read_bytes()
            self.send_response(200);self.send_header("Content-Type",mime+"; charset=utf-8");self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.end_headers();self.wfile.write(raw)
            return True,None
        if path=="/find-clients/source.zip":
            if method!="GET":raise Problem(405,"Method not allowed.")
            route="/source"
        else:
            route=path[len("/api/find-clients"):]
            if route=="/status" and method=="GET":route="/health"
            elif route=="/cities" and method=="GET":route+="?"+parsed.query
            elif route=="/jobs" and method in ("GET","POST"):pass
            elif re.fullmatch(r"/jobs/[a-f0-9-]{36}",route) and method in ("GET","DELETE"):pass
            elif re.fullmatch(r"/jobs/[a-f0-9-]{36}/results",route) and method=="GET":pass
            else:raise Problem(404,"Not found.")
            if method in ("POST","DELETE") and self.headers.get("Origin")!=origin:
                raise Problem(403,"Same-origin request required.")
        # Only the explicitly whitelisted facade routes receive trusted internal headers.
        for field in ("Authorization","X-TB-Session"):
            del self.headers[field]
        self.headers["Authorization"]="Bearer "+self.server.gateway.key
        self.headers["X-TB-Session"]=session
        self.path=route
        return True,self.route()
    def send_json(self,status,data):
        raw=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
    def read_json(self):
        if self.headers.get("Transfer-Encoding") or self.headers.get("Content-Type","").split(";")[0].lower()!="application/json":
            raise Problem(415,"JSON request required.")
        try:n=int(self.headers.get("Content-Length","0"))
        except ValueError:raise Problem(400,"Invalid request body.") from None
        if not 0<n<=MAX_BODY:raise Problem(413,"Request too large.")
        try:return json.loads(self.rfile.read(n))
        except (ValueError,RecursionError):raise Problem(400,"Invalid JSON.") from None
    def route(self):
        g=self.server.gateway
        # Host health probe exposes no engine status, data, environment or secrets.
        if self.command=="GET" and self.path=="/live":return 200,{"live":True}
        if urllib.parse.urlsplit(self.path).path=="/download/thinkbeyond-ai-lead-scraper.zip":
            if self.command!="GET":raise Problem(405,"Method not allowed.")
            archive=self.server.local_zip
            if not archive or not archive.is_file():raise Problem(404,"Local edition unavailable.")
            self.send_response(200)
            self.send_header("Content-Type","application/zip")
            self.send_header("Content-Disposition",'attachment; filename="ThinkBeyond-AI-Lead-Scraper.zip"')
            self.send_header("Content-Length",str(archive.stat().st_size))
            self.send_header("Cache-Control","public,max-age=3600")
            self.send_header("X-Content-Type-Options","nosniff")
            self.end_headers()
            with archive.open("rb") as f:
                while chunk:=f.read(65536):self.wfile.write(chunk)
            return None
        handled,result=self.staging_route(urllib.parse.urlsplit(self.path))
        if handled:return result
        auth=self.headers.get("Authorization","")
        if not hmac.compare_digest(auth.encode("utf-8"),("Bearer "+g.key).encode("utf-8")):
            raise Problem(401,"Unauthorized.")
        parsed=urllib.parse.urlsplit(self.path);path=parsed.path;method=self.command
        if path=="/health" and method=="GET":return 200,g.health()
        g.require_enabled()
        if path=="/source" and method=="GET":
            size=g.source.stat().st_size
            self.send_response(200);self.send_header("Content-Type","application/zip")
            self.send_header("Content-Disposition",'attachment; filename="ThinkBeyond-Find-Clients-Corresponding-Source.zip"')
            self.send_header("Cache-Control","public,max-age=3600");self.send_header("Content-Length",str(size))
            self.end_headers()
            with g.source.open("rb") as f:
                while chunk:=f.read(65536):self.wfile.write(chunk)
            return None
        session=self.headers.get("X-TB-Session","")
        if not SESSION.fullmatch(session):raise Problem(401,"Session required.")
        if path=="/jobs" and method=="GET":return 200,{"jobs":g.list(session)}
        if path=="/jobs" and method=="POST":return 201,g.create(session,self.read_json())
        if path=="/cities" and method=="GET":
            q=urllib.parse.parse_qs(parsed.query).get("q",[""])[0][:100]
            if len(q)<2:return 200,{"cities":[]}
            raw=g.engine.call("GET","/api/v1/cities?q="+urllib.parse.quote(q))
            return 200,{"cities":[{k:r.get(k) for k in ("label","lat","lon","country")} for r in raw[:20] if isinstance(r,dict)]}
        m=re.fullmatch(r"/jobs/([a-f0-9-]{36})(/results)?",path)
        if m and JOB.fullmatch(m[1]):
            jid=m[1]
            if m[2] and method=="GET":return 200,g.results(session,jid)
            if not m[2] and method=="DELETE":return 200,g.delete(session,jid)
            if not m[2] and method=="GET":
                g.owns(session,jid);return 200,public_job(g.engine.call("GET","/api/v1/jobs/"+jid))
        raise Problem(404,"Not found.")
    def handle_route(self):
        try:
            result=self.route()
            if result:self.send_json(*result)
        except Problem as e:self.send_json(e.status,{"message":e.msg})
        except (BrokenPipeError,ConnectionResetError):pass
        except (sqlite3.Error,OSError,ValueError,TypeError,AttributeError):
            try:self.send_json(503,{"message":"Search service temporarily unavailable."})
            except OSError:pass
    do_GET=do_POST=do_DELETE=handle_route

def make_server(host,port,gateway,staging_root=None,staging_origin=None):
    server=ThreadingHTTPServer((host,port),Handler);server.daemon_threads=True;server.gateway=gateway
    server.staging_root=Path(staging_root) if staging_root else None
    server.staging_origin=staging_origin
    server.local_zip=Path(__file__).resolve().parent/"staging"/"ThinkBeyond-AI-Lead-Scraper.zip"
    return server

def main():
    key=os.environ.get("TB_GATEWAY_KEY","")
    enginekey=os.environ.get("SCRAPER_API_KEY","")
    if len(key)<32 or len(enginekey)<32:raise SystemExit("Generate independent 32+ character secrets first.")
    gateway=Gateway(os.environ.get("TB_GATEWAY_DB","/data/gateway.sqlite"),Engine(8080,enginekey),key,
        os.environ.get("TB_SOURCE_FILE","/app/corresponding-source.zip"),os.environ.get("TB_PUBLIC_USE_AUTHORIZED")=="yes",
        os.environ.get("TB_BROWSER_SITES_ENABLED")=="yes",
        int(os.environ.get("TB_GLOBAL_DAILY_LIMIT","20")),int(os.environ.get("TB_SESSION_DAILY_LIMIT","3")))
    def janitor():
        while True:
            try:gateway.cleanup()
            except (Problem,sqlite3.Error):pass
            time.sleep(300)
    threading.Thread(target=janitor,daemon=True).start()
    server=make_server("0.0.0.0",int(os.environ.get("PORT","8787")),gateway,
        Path(__file__).resolve().parent/"staging" if os.environ.get("TB_STAGING_UI")=="yes" else None,
        os.environ.get("TB_STAGING_ORIGIN"))
    print("ThinkBeyond gateway ready; upstream engine remains loopback-only.",flush=True)
    try:server.serve_forever()
    finally:server.server_close()

if __name__=="__main__":main()
