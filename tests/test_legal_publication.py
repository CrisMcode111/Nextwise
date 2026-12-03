"""Public legal configuration is unavailable until complete and approved."""
import importlib.util
import io
import json
import subprocess
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import build_online_mvp


def test_packaged_legal_content_requires_complete_bilingual_approval():
    with tempfile.TemporaryDirectory() as temp:
        bundle=Path(temp)/'bundle';build_online_mvp.build(bundle)
        spec=importlib.util.spec_from_file_location('legal_packaged_api',bundle/'api/index.py')
        api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
        def get():
            class Connection:
                def __init__(self): self.output=bytearray()
                def makefile(self,*args): return io.BytesIO(b'GET /api/index?route=legal HTTP/1.1\r\nHost: example.test\r\nConnection: close\r\n\r\n')
                def sendall(self,data): self.output.extend(data)
            conn=Connection();api.handler(conn,('127.0.0.1',0),SimpleNamespace(server_port=80))
            head,body=bytes(conn.output).split(b'\r\n\r\n',1)
            assert b'Cache-Control: no-store' in head
            return json.loads(body)
        legal={language:{key:f'{language} {key} <script>untrusted</script>' for key in ('privacy','terms','beta')} for language in ('en','fr')}
        with patch.dict('os.environ',{'NEXTWISE_BETA_LEGAL_APPROVED':'0','NEXTWISE_BETA_LEGAL_CONTENT':json.dumps(legal)}):
            assert get()=={'available':False,'content':None}
        for raw in ('', '{', json.dumps({'en':legal['en']}), json.dumps({**legal,'fr':{**legal['fr'],'terms':''}})):
            with patch.dict('os.environ',{'NEXTWISE_BETA_LEGAL_APPROVED':'1','NEXTWISE_BETA_LEGAL_CONTENT':raw}):
                assert get()=={'available':False,'content':None}
        with patch.dict('os.environ',{'NEXTWISE_BETA_LEGAL_APPROVED':'1','NEXTWISE_BETA_LEGAL_CONTENT':json.dumps(legal)}):
            assert get()=={'available':True,'content':legal}
        html=(bundle/'public/legal.html').read_text(encoding='utf-8')
        js=(bundle/'public/legal.js').read_text(encoding='utf-8')
        assert '/legal.js' in html and 'textContent=content[language][key]' in js and 'innerHTML' not in js
        config=json.loads((bundle/'vercel.json').read_text(encoding='utf-8'))
        assert {'source':'/legal','destination':'/legal.html'} in config['rewrites']
        assert {'source':'/api/legal','destination':'/api/index?route=legal'} in config['rewrites']
        subprocess.run(['node',str(ROOT/'tests/legal_page_ui.cjs'),str(bundle/'public/legal.js')],check=True,timeout=10)
