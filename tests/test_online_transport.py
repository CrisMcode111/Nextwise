"""Real loopback HTTPS tests against the built package; no provider calls."""
import importlib.util
import json
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import build_online_mvp


class TransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        openssl=shutil.which('openssl')
        if not openssl and Path('C:/Program Files/Git/usr/bin/openssl.exe').exists():
            openssl='C:/Program Files/Git/usr/bin/openssl.exe'
        if not openssl: raise unittest.SkipTest('OpenSSL is required for loopback TLS tests')
        cls.temp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temp.cleanup)
        root=Path(cls.temp.name);bundle=root/'bundle';build_online_mvp.build(bundle)
        if set((bundle/'requirements.txt').read_text().splitlines())!={'httpx==0.28.1','psycopg[binary]==3.3.9'}:
            raise AssertionError('Packaged dependencies are not pinned to tested versions')
        spec=importlib.util.spec_from_file_location('packaged_transport',bundle/'lib/online.py')
        cls.online=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.online)
        cert=root/'cert.pem';key=root/'key.pem'
        subprocess.run([openssl,'req','-x509','-newkey','rsa:2048','-nodes','-days','1',
            '-keyout',str(key),'-out',str(cert),'-subj','/CN=127.0.0.1',
            '-addext','subjectAltName=IP:127.0.0.1'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        cls.requests=[]
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                cls.requests.append(self.path)
                raw=self.rfile.read(int(self.headers['Content-Length']))
                if self.path=='/slow': time.sleep(.5)
                status=429 if self.path=='/status' else 302 if self.path=='/redirect' else 200
                body=(b'x'*(cls.online.MAX_RESPONSE+1) if self.path=='/large' else b'not-json' if self.path=='/invalid' else b'{"ok":true}')
                if self.path=='/research':
                    body=json.dumps({'results':[{'url':'https://example.org/evidence','content':'A synthetic research finding supports a concrete project integration.'}]}).encode()
                if self.path=='/responses':
                    payload=json.loads(raw)
                    if 'understanding' in payload['text']['format']['schema']['properties']:
                        value={'understanding':'Synthetic scheduling project','clarifications':[],'queries':['recent synthetic scheduling research']}
                    else:
                        item={k:'A synthetic evaluation' for k in cls.online.ITEM['properties']}
                        item.update({'source_id':'1','source_quote':'A synthetic research finding supports a concrete project integration.',
                                     'classification':'concrete_ai_development','novelty_status':'novelty_unverified'})
                        value={'recommendations':[item]}
                    body=json.dumps({'status':'completed','output':[{'type':'reasoning','summary':[]},
                        {'type':'message','content':[{'type':'output_text','text':json.dumps(value)}]}]}).encode()
                try:
                    self.send_response(status);self.send_header('Content-Length',str(len(body)))
                    if status==302:self.send_header('Location','/ok')
                    self.end_headers();self.wfile.write(body)
                except (OSError,ssl.SSLError): pass
            def log_message(self,*args): pass
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(str(cert),str(key))
        cls.server.socket=ctx.wrap_socket(cls.server.socket,server_side=True)
        cls.worker=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.worker.start()
        cls.context=ssl.create_default_context(cafile=str(cert))
        cls.url='https://127.0.0.1:'+str(cls.server.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.worker.join(timeout=2)

    def call(self,path,timeout=3):
        real=self.online.httpx.AsyncClient
        def client(**kwargs): return real(verify=self.context,**kwargs)
        with patch.object(self.online.httpx,'AsyncClient',side_effect=client):
            return self.online.post_json(self.url+path,'fixture-secret',{'test':'fixture'},timeout)

    def test_verified_tls_and_http_status(self):
        import httpx
        self.assertEqual(httpx.post(self.url+'/ok',content=b'{}',verify=self.context,trust_env=False,timeout=3).status_code,200)
        self.assertEqual(self.call('/ok'),{'ok':True})
        before=self.requests.count('/status')
        with self.assertRaises(self.online.ProviderFailure) as caught: self.call('/status')
        self.assertEqual((caught.exception.kind,caught.exception.status),('provider_http_status',429))
        self.assertEqual(self.requests.count('/status')-before,1)
        with self.assertRaises(self.online.ProviderFailure) as caught: self.call('/redirect')
        self.assertEqual((caught.exception.kind,caught.exception.status),('provider_http_status',302))

    def test_untrusted_certificate_is_rejected(self):
        with self.assertRaises(self.online.ProviderFailure) as caught:
            self.online.post_json(self.url+'/ok','fixture-secret',{'test':'fixture'},3)
        self.assertEqual(caught.exception.kind,'transport_failure')

    def test_full_discovery_over_tls_with_simulated_providers(self):
        real=self.online.httpx.AsyncClient;calls=[]
        def client(**kwargs): return real(verify=self.context,**kwargs)
        def send(url,token,body,timeout):
            path='/research' if 'tavily' in url else '/responses'
            calls.append(path)
            return self.online.post_json(self.url+path,token,body,timeout)
        def model(prompt,schema,timeout): return self.online.openai(prompt,schema,'fixture',timeout,transport=send)
        def search(query,timeout): return send('https://api.tavily.com/search','fixture',{'query':query},timeout)
        with patch.object(self.online.httpx,'AsyncClient',side_effect=client):
            result=self.online.discover('A synthetic clinic project requires scheduling support.',model=model,search=search)
        self.assertEqual(calls,['/responses','/research','/responses'])
        self.assertEqual(result['recommendations'][0]['source_url'],'https://example.org/evidence')

    def test_invalid_large_and_deadline(self):
        for path,kind in [('/invalid','invalid_json'),('/large','response_too_large'),('/slow','timeout')]:
            with self.subTest(path=path),self.assertRaises(self.online.ProviderFailure) as caught:
                self.call(path,.15 if path=='/slow' else 3)
            self.assertEqual(caught.exception.kind,kind)

if __name__=='__main__': unittest.main()
