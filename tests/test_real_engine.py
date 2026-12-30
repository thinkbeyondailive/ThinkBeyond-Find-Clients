"""Integration through the real v2.5.2 loopback REST API, without launching Chrome or accessing Google."""
import pathlib,sys,tempfile,threading,unittest
root=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'backend'),str(root/'backend/kit/engine')]
from gateway import Engine,Gateway,Problem
import jobs,serve
class RealEngineIntegration(unittest.TestCase):
    def test_job_progress_results_cancel(self):
        with tempfile.TemporaryDirectory() as folder:
            d=pathlib.Path(folder);store=jobs.Store(str(d/'jobs'))
            # Real queue and REST API (worker not started; injected fictional record only).
            worker=jobs.Worker(store);secret='r'*64;servers=serve.make_servers(0,store,worker,secret)
            threads=[]
            for server in servers:
                t=threading.Thread(target=server.serve_forever,daemon=True);t.start();threads.append(t)
            try:
                archive=d/'source.zip';archive.write_bytes(b'test')
                gateway=Gateway(d/'owners.db',Engine(servers[0].server_address[1],secret),'s'*64,archive,True)
                self.assertTrue(gateway.health()['ready'])
                user='a'*64;other='b'*64
                jid=gateway.create(user,{'categories':['Dental clinics','Doctors'],'location':'Test city','depth':5})['id']
                job=store.get(jid);self.assertEqual(job['Data']['keywords'],['Dental clinics in Test city','Doctors in Test city'])
                self.assertEqual(job['Data']['depth'],5);self.assertTrue(worker.wake.is_set())
                self.assertEqual(gateway.results(user,jid)['rows'],[])
                store.append(jid,[jobs.to_row({'title':'TEST FIXTURE','address':'Test address','review_rating':'4.5','latitude':'26','longitude':'94','phone':'0123'},'test')],jobs.fields(job['Data']))
                store.set_progress(jid,{'places':1,'percent':50,'stage':'search'})
                store.update(jid,'working')
                result=gateway.results(user,jid);self.assertEqual(result['rows'][0]['title'],'TEST FIXTURE')
                self.assertEqual(result['rows'][0]['review_rating'],'4.5')
                self.assertEqual(gateway.list(user)[0]['progress']['percent'],50)
                self.assertEqual(gateway.list(other),[])
                with self.assertRaises(Problem):gateway.results(other,jid)
                store.update(jid,'ok');self.assertEqual(gateway.list(user)[0]['status'],'ok')
                gateway.delete(user,jid);self.assertIsNone(store.get(jid))
            finally:
                for server in servers:server.shutdown();server.server_close()
                for thread in threads:thread.join()
                store.db.close()
if __name__=='__main__':unittest.main()
