"""Offline checks against a freshly built public package, not a deployment."""
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import build_online_mvp


def test_fresh_bundle_allowlist_csp_routes_and_no_environment_values():
    with tempfile.TemporaryDirectory() as temp, patch.dict('os.environ',{'NEXTWISE_DATABASE_URL':'SYNTHETIC_DATABASE_SECRET_1749',
        'OPENAI_API_KEY':'SYNTHETIC_PROVIDER_SECRET_1749','NEXTWISE_DIGEST_KEY':'SYNTHETIC_DIGEST_SECRET_1749'}):
        bundle=Path(temp)/'bundle';build_online_mvp.build(bundle)
        files={str(p.relative_to(bundle)).replace('\\','/') for p in bundle.rglob('*') if p.is_file()}
        assert files==build_online_mvp.EXPECTED
        for path in (bundle/'public').rglob('*'):
            if path.is_file():
                content=path.read_bytes()
                for marker in (b'SYNTHETIC_DATABASE_SECRET_1749',b'SYNTHETIC_PROVIDER_SECRET_1749',b'SYNTHETIC_DIGEST_SECRET_1749'):
                    assert marker not in content
        assert not any(name.startswith(('supabase/','docs/','reports/','tests/')) or '/.env' in name for name in files)
        config=json.loads((bundle/'vercel.json').read_text(encoding='utf-8'))
        headers={h['key'].lower():h['value'] for rule in config['headers'] if rule['source']=='/(.*)' for h in rule['headers']}
        csp=headers['content-security-policy']
        for directive in ("default-src 'self'","script-src 'self'","style-src 'self'","connect-src 'self'",
                          "frame-ancestors 'none'","base-uri 'none'","form-action 'none'"):
            assert directive in csp
        assert "'unsafe-inline'" not in csp and "'unsafe-eval'" not in csp
        assert headers['x-content-type-options']=='nosniff' and headers['x-frame-options']=='DENY'
        assert all(r['destination'].startswith('/') and not r['destination'].startswith('//') for r in config['rewrites'])
        assert {'source':'/api/legal','destination':'/api/index?route=legal'} in config['rewrites']


@pytest.mark.parametrize('environment',[{'VERCEL':'1'},{'VERCEL_ENV':'preview'},{'VERCEL_ENV':'production'}])
def test_packaged_production_disables_legacy_and_unconfigured_beta(environment):
    with tempfile.TemporaryDirectory() as temp:
        bundle=Path(temp)/'bundle';build_online_mvp.build(bundle)
        spec=importlib.util.spec_from_file_location('release_contract_api',bundle/'api/index.py')
        api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
        class Connection:
            def __init__(self,route): self.output=bytearray();self.route=route
            def makefile(self,*args):
                return io.BytesIO(('POST /api/index?route='+self.route+' HTTP/1.1\r\nHost: example.test\r\n'
                    'Connection: close\r\nContent-Length: 0\r\nX-Nextwise-Access: '+('x'*32)+'\r\n\r\n').encode())
            def sendall(self,data): self.output.extend(data)
        env={**environment,'NEXTWISE_ISOLATED_DEV_MODE':'1','NEXTWISE_ACCESS_TOKEN':'x'*32,
             'OPENAI_API_KEY':'fixture','TAVILY_API_KEY':'fixture','NEXTWISE_BETA_AUTH_ENABLED':'0',
             'NEXTWISE_BETA_DISCOVERY_ENABLED':'0'}
        with patch.dict('os.environ',env,clear=True), \
             patch.object(api.online,'post_json',side_effect=AssertionError('provider called')), \
             patch.object(api.beta_ledger,'Ledger',side_effect=AssertionError('database called')):
            for route in ('discover','feedback','github','auth_start','admission','admin_overview'):
                conn=Connection(route);api.handler(conn,('127.0.0.1',0),SimpleNamespace(server_port=80))
                assert int(bytes(conn.output).split()[1])==503
            os.environ.pop('NEXTWISE_BETA_AUTH_ENABLED');os.environ.pop('NEXTWISE_BETA_DISCOVERY_ENABLED')
            for route in ('discover','feedback','github','auth_start','admission','admin_overview'):
                conn=Connection(route);api.handler(conn,('127.0.0.1',0),SimpleNamespace(server_port=80))
                assert int(bytes(conn.output).split()[1])==503
            # Even explicitly enabled flags cannot compensate for missing
            # callback, authentication and database configuration.
            with patch.dict('os.environ',{'NEXTWISE_BETA_AUTH_ENABLED':'1','NEXTWISE_BETA_DISCOVERY_ENABLED':'1'}):
                for route in ('discover','feedback','github','auth_start','admission','admin_overview'):
                    conn=Connection(route);api.handler(conn,('127.0.0.1',0),SimpleNamespace(server_port=80))
                    assert int(bytes(conn.output).split()[1]) in (400,401,503)
