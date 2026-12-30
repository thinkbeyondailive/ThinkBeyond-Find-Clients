import json, pathlib, sys, tempfile, threading, unittest, urllib.request, urllib.error, uuid
from contextlib import contextmanager
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from gateway import Engine, Gateway, Problem, make_server, validate, sanitize_rows
class FakeEngine:
    def __init__(self):self.jobs={};self.last=None
    def call(self, method, path, data=None):
        if path=='/api/v1/jobs':
            if method=='GET':return list(self.jobs.values())
            self.last=data;jid=str(uuid.uuid4());self.jobs[jid]={'ID':jid,'Name':data['name'],'Date':'2026-12-30','Status':'pending','Progress':{'places':0,'percent':0,'stage':'queued'}};return {'id':jid}
        if path.startswith('/api/v1/cities'):return [{'label':'Test city','lat':'26','lon':'94','country':'IN'}]
        jid=path.split('/')[4]
        if jid not in self.jobs:raise Problem(404,'Not found')
        if method=='DELETE':del self.jobs[jid];return {'message':'deleted'}
        if '/download?' in path:return [{'title':'TEST FIXTURE','phone':'123','website':'https://example.invalid','latitude':'26','longitude':'94','secret':'not returned'}]
        return self.jobs[jid]
class GatewayTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();d=pathlib.Path(self.temp.name);self.source=d/'source.zip';self.source.write_bytes(b'fixture')
        self.engine=FakeEngine();self.secret='x'*64
        self.g=Gateway(d/'db',self.engine,self.secret,self.source,True,global_limit=4,session_limit=2,max_active=4)
        self.server=make_server('127.0.0.1',0,self.g);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url='http://127.0.0.1:'+str(self.server.server_port)
        self.a='a'*64;self.b='b'*64
        self.data={'categories':['Dentists'],'location':'Test city','email':True,'socials':True}
    def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join();self.temp.cleanup()
    def req(self,path,method='GET',session=None,body=None,auth=True):
        headers={'X-TB-Session':session or self.a}
        if auth:headers['Authorization']='Bearer '+self.secret
        if body is not None:headers['Content-Type']='application/json';body=json.dumps(body).encode()
        r=urllib.request.Request(self.url+path,method=method,headers=headers,data=body)
        try:
            with urllib.request.urlopen(r,timeout=5) as response:
                raw=response.read();return response.status,raw if path=='/source' else json.loads(raw)
        except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
    def start(self,session=None):return self.req('/jobs','POST',session,self.data)[1]['id']
    def test_auth_and_disabled(self):
        self.assertEqual(self.req('/health',auth=False)[0],401)
        self.g.enabled=False;self.assertFalse(self.req('/health')[1]['ready']);self.assertEqual(self.req('/jobs','POST',body=self.data)[0],503)
    def test_active_and_source(self):
        self.assertTrue(self.req('/health')[1]['ready']);self.assertEqual(self.req('/source'),(200,b'fixture'))
        self.source.unlink();self.assertFalse(self.req('/health')[1]['ready'])
    def test_exact_engine_job_format(self):
        jid=self.start();self.assertEqual(self.engine.last['keywords'],['Dentists in Test city'])
        self.assertEqual(self.engine.last['depth'],5);self.assertEqual(self.engine.last['max_time'],600)
        self.assertTrue(self.engine.last['email']);self.assertTrue(self.engine.last['socials'])
        self.assertEqual(self.req('/jobs/'+jid)[1]['status'],'pending')
    def test_isolation(self):
        jid=self.start()
        self.assertEqual(len(self.req('/jobs')[1]['jobs']),1);self.assertEqual(self.req('/jobs',session=self.b)[1]['jobs'],[])
        for path,method in [('/jobs/'+jid,'GET'),('/jobs/'+jid+'/results','GET'),('/jobs/'+jid,'DELETE')]:
            self.assertEqual(self.req(path,method,self.b)[0],404)
        r=self.req('/jobs/'+jid+'/results')[1]['rows'][0]
        self.assertEqual(r['title'],'TEST FIXTURE');self.assertNotIn('secret',r)
        self.assertEqual(self.req('/jobs/'+jid,'DELETE')[0],200);self.assertEqual(self.req('/jobs')[1]['jobs'],[])
    def test_quota_and_cancellation_not_refund(self):
        jid=self.start();self.start();self.assertEqual(self.req('/jobs','POST',body=self.data)[0],429)
        self.req('/jobs/'+jid,'DELETE');self.assertEqual(self.req('/jobs','POST',body=self.data)[0],429)
        self.start(self.b);self.start(self.b);self.assertEqual(self.req('/jobs','POST','c'*64,self.data)[0],429)
    def test_validation_cities_and_proxy_block(self):
        for update in [{'proxies':['http://localhost']},{'browser_sites':True},{'depth':100},{'lat':'NaN','lon':'0'},{'categories':[]},{'email':'true'}]:
            self.assertEqual(self.req('/jobs','POST',body={**self.data,**update})[0],400)
        self.assertEqual(self.req('/cities?q=Test')[1]['cities'][0]['label'],'Test city')
    def test_data_bounds(self):
        out=sanitize_rows([{'title':'x'*9000,'emails':'y'*9000,'private':'x'}]*1000)
        self.assertLessEqual(len(out),500);self.assertEqual(len(out[0]['title']),2000);self.assertNotIn('private',out[0])
class StagingTest(GatewayTest):
    def setUp(self):
        super().setUp()
        self.server.staging_root=root/'backend/staging'
        self.server.staging_origin='https://test.example'
    def browser(self,path,method='GET',cookie=None,origin='https://test.example',body=None):
        h={"Origin":origin}
        if cookie:h['Cookie']=cookie
        if body is not None:h['Content-Type']='application/json';body=json.dumps(body).encode()
        r=urllib.request.Request(self.url+path,method=method,headers=h,data=body)
        try:
            with urllib.request.urlopen(r,timeout=5) as response:return response.status,response.read(),response.headers
        except urllib.error.HTTPError as e:return e.code,e.read(),e.headers
    def test_staging_end_to_end(self):
        status,raw,h=self.browser('/find-clients')
        self.assertEqual(status,200);self.assertIn(b'BUSINESS STUDIO',raw);self.assertNotIn(self.secret.encode(),raw)
        self.assertIn('HttpOnly',h['Set-Cookie']);self.assertIn('SameSite=Strict',h['Set-Cookie']);self.assertIn('Secure',h['Set-Cookie'])
        cookie=h['Set-Cookie'].split(';')[0]
        self.assertTrue(json.loads(self.browser('/api/find-clients/status',cookie=cookie)[1])['ready'])
        self.assertEqual(self.browser('/api/find-clients/jobs','POST',cookie,origin='https://evil.example',body=self.data)[0],403)
        code,body,_=self.browser('/api/find-clients/jobs','POST',cookie,body=self.data)
        self.assertEqual(code,201);jid=json.loads(body)['id']
        code,body,_=self.browser('/api/find-clients/jobs/'+jid+'/results',cookie=cookie)
        self.assertEqual(code,200);self.assertEqual(json.loads(body)['rows'][0]['title'],'TEST FIXTURE')
        self.assertEqual(self.browser('/api/find-clients/jobs/'+jid+'/results')[0],404)
        self.assertEqual(self.browser('/jobs')[0],401)
        self.assertEqual(self.browser('/api/find-clients/health')[0],404)
        self.assertEqual(self.browser('/find-clients/source.zip',cookie=cookie)[:2],(200,b'fixture'))
        self.assertEqual(self.browser('/studio/find-clients/v2.js',cookie=cookie)[0],200)
        self.assertEqual(self.browser('/api/find-clients/jobs/'+jid,'DELETE',cookie)[0],200)
    def test_local_download(self):
        import zipfile,io
        status,body,headers=self.browser('/download/thinkbeyond-ai-lead-scraper.zip')
        self.assertEqual(status,200);self.assertEqual(headers['Content-Type'],'application/zip')
        self.assertIn('ThinkBeyond-AI-Lead-Scraper.zip',headers['Content-Disposition'])
        self.assertEqual(int(headers['Content-Length']),len(body))
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            self.assertIsNone(z.testzip())
            self.assertIn('ThinkBeyond-AI-Lead-Scraper/01-Start.cmd',z.namelist())
            self.assertIn('ThinkBeyond-AI-Lead-Scraper/upstream/engine/thinkbeyond_viewer.py',z.namelist())
            self.assertFalse(any('.engine/' in n or '__pycache__' in n or n.endswith('/.env') for n in z.namelist()))
        self.assertIn(b'Download ThinkBeyond AI Lead Scraper',self.browser('/find-clients')[1])
    def test_staging_disabled(self):
        self.server.staging_origin=None
        self.assertEqual(self.browser('/find-clients')[0],401)
if __name__=='__main__':unittest.main()
