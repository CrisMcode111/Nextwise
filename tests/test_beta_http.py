"""Offline tests of the packaged session route contract."""
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
from uuid import uuid4
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import build_online_mvp


def test_packaged_auth_routes_enforce_cookie_and_origin():
    with tempfile.TemporaryDirectory() as temp:
        bundle=Path(temp)/'bundle'; build_online_mvp.build(bundle)
        spec=importlib.util.spec_from_file_location('packaged_beta_api',bundle/'api/index.py')
        api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
        class Ledger:
            def __init__(self,*args): pass
            def http_allowance(self,route): return True
            def admit(self,user): return 'waiting'
        env={'NEXTWISE_BETA_AUTH_ENABLED':'1','NEXTWISE_AUTH_URL':'https://project.supabase.co',
             'NEXTWISE_AUTH_PUBLISHABLE_KEY':'public','NEXTWISE_AUTH_CALLBACK':'https://beta.example/api/auth/callback',
             'NEXTWISE_AUTH_CALLBACK_ALLOWLIST':'https://beta.example/api/auth/callback','NEXTWISE_DATABASE_URL':'fixture'}
        def dispatch(method,path,headers,body=b''):
            class Connection:
                def __init__(self): self.output=bytearray()
                def makefile(self,*args):
                    lines=[f'{method} {path} HTTP/1.1','Host: beta.example','Connection: close']
                    lines += [f'{k}: {v}' for k,v in headers.items()]
                    return io.BytesIO(('\r\n'.join(lines)+'\r\n\r\n').encode()+body)
                def sendall(self,data): self.output.extend(data)
            connection=Connection();api.handler(connection,('127.0.0.1',0),SimpleNamespace(server_port=80))
            head,body=bytes(connection.output).split(b'\r\n\r\n',1)
            return int(head.split()[1]),head.decode(),json.loads(body)
        with patch.dict('os.environ',env),patch.object(api.beta_ledger,'Ledger',Ledger):
            status,_,_=dispatch('POST','/api/index?route=auth_start',{'Origin':'https://evil.example','Sec-Fetch-Site':'cross-site'})
            assert status==403
            status,head,body=dispatch('POST','/api/index?route=auth_start',{'Origin':'https://beta.example','Sec-Fetch-Site':'same-origin'})
            assert status==200 and body['authorization_url'].startswith('https://project.supabase.co/auth/v1/authorize?')
            assert '__Host-wn-pkce=' in head and 'Secure; HttpOnly; SameSite=Lax' in head
            status,_,_=dispatch('GET','/api/index?route=auth_callback&code=not-a-uuid',{'Cookie':'__Host-wn-pkce=fixture'})
            assert status==401
            valid_code='00000000-0000-0000-0000-000000000001'
            with patch.object(api.beta_http.beta_auth,'exchange',side_effect=AssertionError('unexpected exchange')) as exchange:
                for path in (f'/api/index?route=auth_callback&code={valid_code}&next=https://evil.example',
                             f'/api/index?route=auth_callback&code={valid_code}&code={valid_code}',
                             '/api/index?route=auth_callback'):
                    status,head,_=dispatch('GET',path,{'Cookie':'__Host-wn-pkce=fixture'})
                    assert status==401 and 'Location:' not in head
                assert not exchange.called
            with patch.object(api.beta_http.beta_auth,'exchange',side_effect=ValueError('bad verifier')):
                status,head,_=dispatch('GET',f'/api/index?route=auth_callback&code={valid_code}',{})
                assert status==401 and 'Location:' not in head and '__Host-wn-access=' in head and 'Max-Age=0' in head
            with patch.object(api.beta_http.beta_auth,'exchange',return_value=('access.fixture','refresh.fixture')), \
                 patch.object(api.beta_http.beta_identity,'verified_google_user',return_value='fixture'):
                status,head,body=dispatch('GET','/api/index?route=auth_callback&code=00000000-0000-0000-0000-000000000001',{'Cookie':'__Host-wn-pkce=fixture'})
                assert status==303 and 'Location: /' in head and '__Host-wn-access=access.fixture' in head
                assert 'access.fixture' not in json.dumps(body)
            origin={'Origin':'https://beta.example','Sec-Fetch-Site':'same-origin'}
            with patch.object(api.beta_http.beta_auth,'refresh',return_value=('new.access','new.refresh')), \
                 patch.object(api.beta_http.beta_identity,'verified_google_user',return_value='fixture'):
                status,head,body=dispatch('POST','/api/index?route=auth_refresh',{**origin,'Cookie':'__Host-wn-refresh=old.refresh'})
                assert status==200 and '__Host-wn-refresh=new.refresh' in head and body=={'authenticated':True}
            with patch.object(api.beta_http.beta_auth,'logout',return_value=None):
                status,head,body=dispatch('POST','/api/index?route=auth_logout',{**origin,'Cookie':'__Host-wn-access=old.access'})
                assert status==200 and 'Max-Age=0' in head and body=={'authenticated':False}
            user=str(uuid4())
            with patch.object(api.beta_identity,'verified_google_user',return_value=user):
                status,_,body=dispatch('POST','/api/index?route=admission',{**origin,'Cookie':'__Host-wn-access=old.access'})
                assert status==200 and body=={'user_id':user,'status':'waiting'}
            repo=json.dumps({'url':'https://github.com/example/project'}).encode()
            class Admitted(Ledger):
                def admit(self,user): return 'admitted'
            with patch.object(api.beta_ledger,'Ledger',Admitted),patch.object(api.beta_identity,'verified_google_user',return_value=user), \
                 patch.object(api.github_ingestion,'extract',return_value={'text':'Synthetic','notice':'Fixture'}) as extract:
                req={**origin,'Content-Type':'application/json','Content-Length':str(len(repo))}
                status,_,_=dispatch('POST','/api/index?route=github',req,repo)
                assert status==400 and not extract.called
                status,_,body=dispatch('POST','/api/index?route=github',{**req,'Cookie':'__Host-wn-access=old.access'},repo)
                assert status==200 and body['text']=='Synthetic'
            class Denied(Ledger):
                def http_allowance(self,route): return False
            with patch.object(api.beta_ledger,'Ledger',Denied):
                status,_,_=dispatch('POST','/api/index?route=auth_start',origin)
                assert status==429
        with patch.dict('os.environ',{'NEXTWISE_BETA_AUTH_ENABLED':'0'}):
            status,_,_=dispatch('POST','/api/index?route=auth_start',{})
            assert status==503


def test_packaged_discovery_rejects_missing_session_without_provider_calls():
    with tempfile.TemporaryDirectory() as temp:
        bundle=Path(temp)/'bundle'; build_online_mvp.build(bundle)
        spec=importlib.util.spec_from_file_location('packaged_beta_discovery',bundle/'api/index.py')
        api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
        class Ledger:
            def __init__(self,*args): pass
            def http_allowance(self,route): return True
        data=json.dumps({'project':'A synthetic clinic requires scheduling support.','idempotency_key':str(uuid4())}).encode()
        class Connection:
            def __init__(self): self.output=bytearray()
            def makefile(self,*args):
                lines=['POST /api/index?route=discover HTTP/1.1','Host: beta.example','Connection: close',
                       'Origin: https://beta.example','Sec-Fetch-Site: same-origin','Content-Type: application/json',
                       f'Content-Length: {len(data)}']
                return io.BytesIO(('\r\n'.join(lines)+'\r\n\r\n').encode()+data)
            def sendall(self,data): self.output.extend(data)
        env={'NEXTWISE_BETA_AUTH_ENABLED':'1','NEXTWISE_BETA_DISCOVERY_ENABLED':'1',
             'NEXTWISE_AUTH_CALLBACK':'https://beta.example/api/auth/callback',
             'NEXTWISE_AUTH_CALLBACK_ALLOWLIST':'https://beta.example/api/auth/callback','NEXTWISE_DATABASE_URL':'fixture'}
        conn=Connection()
        with patch.dict('os.environ',env),patch.object(api.beta_ledger,'Ledger',Ledger), \
             patch.object(api.online,'post_json',side_effect=AssertionError('paid call forbidden')):
            api.handler(conn,('127.0.0.1',0),SimpleNamespace(server_port=80))
        assert int(bytes(conn.output).split()[1])==400


def test_packaged_discovery_rejects_unverified_sessions_without_provider_calls():
    with tempfile.TemporaryDirectory() as temp:
        bundle=Path(temp)/'bundle';build_online_mvp.build(bundle)
        spec=importlib.util.spec_from_file_location('packaged_session_rejection',bundle/'api/index.py')
        api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
        class Ledger:
            def __init__(self,*args): pass
            def http_allowance(self,route): return True
            def reconcile_expired(self): raise AssertionError('session must fail first')
        data=json.dumps({'project':'A synthetic clinic requires scheduling support.','idempotency_key':str(uuid4())}).encode()
        class Connection:
            def __init__(self,token): self.output=bytearray();self.token=token
            def makefile(self,*args):
                lines=['POST /api/index?route=discover HTTP/1.1','Host: beta.example','Connection: close',
                       'Origin: https://beta.example','Sec-Fetch-Site: same-origin','Content-Type: application/json',
                       'Cookie: __Host-wn-access='+self.token,f'Content-Length: {len(data)}']
                return io.BytesIO(('\r\n'.join(lines)+'\r\n\r\n').encode()+data)
            def sendall(self,data): self.output.extend(data)
        env={'NEXTWISE_BETA_AUTH_ENABLED':'1','NEXTWISE_BETA_DISCOVERY_ENABLED':'1',
             'NEXTWISE_AUTH_URL':'https://project.supabase.co','NEXTWISE_AUTH_PUBLISHABLE_KEY':'fixture',
             'NEXTWISE_AUTH_CALLBACK':'https://beta.example/api/auth/callback',
             'NEXTWISE_AUTH_CALLBACK_ALLOWLIST':'https://beta.example/api/auth/callback','NEXTWISE_DATABASE_URL':'fixture',
             'NEXTWISE_DIGEST_KEY':'x'*32,'OPENAI_API_KEY':'fixture','TAVILY_API_KEY':'fixture'}
        with patch.dict('os.environ',env),patch.object(api.beta_ledger,'Ledger',Ledger), \
             patch.object(api.online,'post_json',side_effect=AssertionError('paid call forbidden')), \
             patch.object(api.beta_identity,'verified_google_user',side_effect=api.beta_identity.IdentityError('invalid_session')):
            for token in ('expired-fixture','forged-fixture','unverified-fixture'):
                conn=Connection(token);api.handler(conn,('127.0.0.1',0),SimpleNamespace(server_port=80))
                head,body=bytes(conn.output).split(b'\r\n\r\n',1)
                assert int(head.split()[1])!=200 and token not in body.decode()
