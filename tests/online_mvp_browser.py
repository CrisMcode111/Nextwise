"""Packaged online MVP in Chrome with an actual handler and mocked providers."""
import importlib.util
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build_online_mvp import build
from check_nextwise_browser import Browser
from public_demo_browser import pdf_fixture

QUOTE='The synthetic AI scheduling service supports appointment reminders for clinics.'
with tempfile.TemporaryDirectory(prefix='nextwise-online-browser-',ignore_cleanup_errors=True) as temp:
    bundle=Path(temp)/'bundle';build(bundle)
    spec=importlib.util.spec_from_file_location('packaged_online_api',bundle/'api/index.py')
    api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
    calls=[]
    histories=[];scenario={'variant':0,'fail':False,'mode':'normal','delay':True};gate=threading.Event()
    original_discover=api.online.discover
    def capture_discover(project,**kwargs):
        histories.append(kwargs.get('history'));return original_discover(project,**kwargs)
    def provider(url,token,body,timeout):
        if scenario['delay']:
            gate.wait(30);scenario['delay']=False
        if scenario['fail']:
            calls.append('failed');raise OSError('synthetic provider failure')
        if 'tavily.com' in url:
            calls.append('search');return {'results':[{'url':'https://example.com/source'+str(scenario['variant']),'title':'Synthetic source','content':QUOTE}]}
        calls.append('model')
        if body['text']['format']['schema'] is api.online.PLAN and scenario['mode']=='clarify':
            value={'understanding':'Need more context','clarifications':['What is the goal?'],'queries':[]}
        elif body['text']['format']['schema'] is api.online.PLAN and scenario['mode']=='invalid':
            value={'understanding':'x'*3001,'clarifications':[],'queries':['valid AI research query']}
        elif body['text']['format']['schema'] is api.online.PLAN:
            value={'understanding':'A clinic wants appointment support.','clarifications':[],
                   'queries':['recent AI appointment tools for clinics']}
        elif scenario['mode']=='zero':
            value={'recommendations':[]}
        else:
            value={'recommendations':[{'innovation':'Synthetic appointment tool' if not scenario['variant'] else '<img src=x onerror=alert(1)> Second tool','project_area':'Bookings',
                'improvement':'Review appointment reminders','relevance':'May help the clinic',
                'feasibility':'Unknown','cost':'Unknown','effort':'Unknown','uncertainty':'Not tested',
                'next_action':'Review a sample','source_id':'1','source_quote':QUOTE,
                'novelty':'A synthetic new release','application':'Compare reminders','comparison':'Directly addresses scheduling',
                'classification':'concrete_ai_development','novelty_status':'novelty_unverified'}]}
        return {'status':'completed','output':[{'content':[{'type':'output_text','text':json.dumps(value)}]}]}
    class Handler(api.handler):
        def do_GET(self):
            path={'/projects':'index.html','/':'index.html','/demo.js':'demo.js','/project.js':'project.js','/style.css':'style.css','/translations.js':'translations.js','/bootstrap.js':'bootstrap.js'}.get(self.path)
            if self.path in ('/pdfjs/pdf.mjs','/pdfjs/pdf.worker.mjs'):path=self.path.lstrip('/')
            if not path:self.send_error(404);return
            raw=(bundle/'public'/path).read_bytes();self.send_response(200)
            self.send_header('Content-Type','text/html' if path.endswith('.html') else 'text/css' if path.endswith('.css') else 'application/javascript')
            self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
        def do_POST(self):
            if self.path=='/api/admission':
                raw=json.dumps({'user_id':'11111111-1111-4111-8111-111111111111','status':'admitted'}).encode()
                self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw);return
            super().do_POST()
    server=ThreadingHTTPServer(('127.0.0.1',8778),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
    class OfflineBrowser(Browser):
        def send(self,method,params=None):
            if method=='Fetch.continueRequest' and self.request_log:
                asset=urlsplit(self.request_log[-1][1]).path
                if asset in ('/pdfjs/pdf.mjs','/pdfjs/pdf.worker.mjs'):
                    return super().send('Fetch.fulfillRequest',{'requestId':params['requestId'],'responseCode':200,
                        'responseHeaders':[{'name':'Content-Type','value':'application/javascript'}],
                        'body':base64.b64encode((bundle/'public'/asset.lstrip('/')).read_bytes()).decode()})
            return super().send(method,params)
    with patch.dict(os.environ,{'NEXTWISE_ISOLATED_DEV_MODE':'1','NEXTWISE_ACCESS_TOKEN':'x'*32,'OPENAI_API_KEY':'test','TAVILY_API_KEY':'test'}),patch.object(api.online,'post_json',side_effect=provider),patch.object(api.online,'discover',side_effect=capture_discover),patch.object(api.github_ingestion,'extract',return_value={'text':'A public repository describing a synthetic scheduling app.','notice':'Repository loaded.'}):
        profile=Path(temp)/'chrome'
        chrome=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--disable-gpu',
            '--no-first-run','--remote-debugging-port=9233','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                try: pages=json.load(urllib.request.urlopen('http://127.0.0.1:9233/json',timeout=1));break
                except OSError:time.sleep(.2)
            browser=OfflineBrowser(next(p['webSocketDebuggerUrl'] for p in pages if p['type']=='page'))
            browser.call('Page.enable');browser.call('Runtime.enable');browser.call('Fetch.enable',{'patterns':[{'urlPattern':'*'}]})
            browser.allowed_origin='http://127.0.0.1:8778';browser.call('Page.navigate',{'url':browser.allowed_origin+'/'})
            for _ in range(100):
                if browser.evaluate('!!document.querySelector("#discover") && !!document.querySelector("#discover").onclick'):break
                time.sleep(.1)
            def wait(expression):
                for _ in range(100):
                    if browser.evaluate(expression): return
                    time.sleep(.1)
                raise AssertionError((expression,browser.evaluate("({url:location.href,ready:document.readyState,gate:document.querySelector('#account-gate')?.textContent,scripts:[...document.scripts].map(x=>x.src)})"),browser.blocked_requests))
            def reload():
                browser.evaluate("localStorage.setItem('nextwise.language','en')")
                browser.call('Page.reload',{'ignoreCache':True})
                for _ in range(100):
                    if browser.evaluate("document.querySelector('#discover')?.onclick || [...document.querySelectorAll('#account-gate button')].some(x=>x.textContent==='Import earlier workspace')"):break
                    time.sleep(.1)
                if browser.evaluate("[...document.querySelectorAll('#account-gate button')].some(x=>x.textContent==='Import earlier workspace')"):
                    browser.evaluate("[...document.querySelectorAll('#account-gate button')].find(x=>x.textContent==='Import earlier workspace').click()")
                wait('!!document.querySelector("#discover")?.onclick')
            def click(scope,label):
                return browser.evaluate('''(()=>{const e=[...document.querySelectorAll(%s+' button')].find(b=>b.textContent===%s);if(!e)throw Error('button missing');e.click();return true})()'''%(json.dumps(scope),json.dumps(label)))
            # Older compact history is preserved without inventing its missing analysis.
            browser.evaluate('''localStorage.clear();localStorage.setItem('nextwise.online.project.v1',JSON.stringify({project:'A museum project with a long description.',choices:{['A museum project with a long description.\\nhttps://example.com/old']:'remember'},history:[{innovation:'Old finding',source_url:'https://example.com/old',decision:'remember'}]}));true''')
            reload()
            assert browser.evaluate("document.querySelector('#workspace-content').textContent.includes('Old finding') && document.querySelector('#workspace-content').textContent.includes('original recommendation')")
            assert browser.evaluate("document.querySelector('#project-text').value.includes('museum project')")
            browser.evaluate('localStorage.clear();true');reload()
            browser.evaluate('''document.querySelector('#project-text').value='A clinic wants help with appointment scheduling.';
                document.querySelector('#project-text').dispatchEvent(new Event('input'));document.querySelector('#access-code').value='xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx';document.querySelector('#processing-acknowledgment').checked=true;document.querySelector('#discover').click();true''')
            wait("!document.querySelector('#discovery-activity').hidden")
            assert browser.evaluate("document.querySelector('#discover').disabled && document.querySelector('#discover').textContent.startsWith('Discovering opportunities') && document.querySelector('#discovery-activity').textContent.includes('Exploring your project')"),browser.evaluate("({disabled:document.querySelector('#discover').disabled,button:document.querySelector('#discover').textContent,activity:document.querySelector('#discovery-activity').textContent,status:document.querySelector('#status').textContent,lang:window.NEXTWISE_LANGUAGE})")
            browser.evaluate("document.querySelector('#discover').onclick();true")
            for _ in range(100):
                if len(histories)==1:break
                browser.evaluate('true');time.sleep(.1)
            assert browser.evaluate("!document.querySelector('#discovery-activity').hidden") and len(histories)==1,(histories,calls,browser.evaluate("({status:document.querySelector('#status').textContent,hidden:document.querySelector('#discovery-activity').hidden})"))
            gate.set()
            for _ in range(100):
                if browser.evaluate('document.querySelectorAll("#recommendations article").length===1'):break
                time.sleep(.1)
            wait("document.querySelector('#discovery-activity').hidden")
            assert browser.evaluate('document.querySelector("#recommendations article h2")?.textContent')=='Synthetic appointment tool'
            assert browser.evaluate('document.querySelector("#recommendations a")?.href')=='https://example.com/source0'
            assert calls==['model','search','model'] and not browser.blocked_requests
            click('#recommendations','Remember')
            assert browser.evaluate("document.querySelector('#recommendations .decision-feedback').textContent.includes('Remembered') && document.querySelector('#workspace-content').textContent.includes('Synthetic appointment tool')")
            click('#recommendations','Remembered')
            assert browser.evaluate("document.querySelectorAll('#workspace-content article').length===1")
            click('#workspace-content','Remove from saved')
            assert browser.evaluate("document.querySelector('#workspace-content').textContent.includes('No saved or exploring') && document.querySelector('#recommendations .decision-badge').textContent==='Active'")
            click('#recommendations','Remember')
            click('#recommendations','Explore')
            assert browser.evaluate("!document.querySelector('#recommendations details').open && document.querySelector('#recommendations details').textContent.includes('Feasibility') && document.querySelector('#recommendations .exploration').textContent.includes('Prerequisites')")
            browser.evaluate('''document.querySelector('#recommendations .exploration textarea').value='<img src=x onerror=alert(1)> personal note';document.querySelector('#recommendations .exploration select').value='investigating';true''')
            click('#recommendations','Save notes and progress')
            before=len(calls);reload()
            assert len(calls)==before
            assert browser.evaluate("document.querySelector('#access-code').value==='' ")
            assert browser.evaluate("document.querySelector('#recommendations .decision-badge').textContent.includes('Exploring') && document.querySelector('#recommendations textarea').value.includes('personal note') && document.querySelector('#recommendations select').value==='investigating'")
            assert browser.evaluate("!document.querySelector('#recommendations .exploration img')")
            browser.call('Page.navigate',{'url':'about:blank'})
            browser.call('Page.navigate',{'url':browser.allowed_origin+'/'})
            wait("document.querySelector('#recommendations textarea')?.value.includes('personal note')")
            assert len(calls)==before
            # Rediscovery of the same source preserves the first discovery and user work.
            previous=browser.evaluate("JSON.parse(localStorage.getItem('nextwise.online.workspace.v2.user.11111111-1111-4111-8111-111111111111')).projects[0]")
            browser.evaluate("document.querySelector('#access-code').value='xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx';document.querySelector('#processing-acknowledgment').checked=true;document.querySelector('#discover').click();true")
            wait("!document.querySelector('#discover').disabled")
            later=browser.evaluate("JSON.parse(localStorage.getItem('nextwise.online.workspace.v2.user.11111111-1111-4111-8111-111111111111')).projects[0]")
            assert later['latestDiscoveryAt'] != previous['latestDiscoveryAt']
            assert later['records'][0]['discoveredAt'] == previous['records'][0]['discoveredAt']
            assert later['records'][0]['rediscoveredAt'] == later['latestDiscoveryAt']
            assert later['records'][0]['updatedAt'] == previous['records'][0]['updatedAt']
            assert later['records'][0]['decision']=='explore' and later['records'][0]['remembered']
            assert 'personal note' in later['records'][0]['notes'] and later['records'][0]['progress']=='investigating'
            before=len(calls)
            click('#recommendations','Dismiss')
            assert browser.evaluate("!document.querySelector('#recommendations article') && document.querySelector('#workspace-content .dismissed-history').open && document.querySelector('#workspace-content').textContent.includes('Undo dismissal')")
            reload();assert browser.evaluate("!document.querySelector('#recommendations article') && document.querySelector('#workspace-content').textContent.includes('Dismissed opportunities (1)')")
            assert browser.evaluate('discoveryHistory()')[0]['decision']=='dismiss'
            click('#workspace-content','Undo dismissal')
            assert browser.evaluate("document.querySelector('#recommendations .decision-badge').textContent.includes('Exploring')")
            assert len(calls)==before
            # A fresh successful discovery keeps the previously saved opportunity.
            scenario['variant']=1
            browser.evaluate("document.querySelector('#access-code').value='xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx';document.querySelector('#processing-acknowledgment').checked=true;document.querySelector('#discover').click();true")
            wait("document.querySelector('#recommendations article h2')?.textContent.includes('Second tool')")
            assert histories[-1][0]['decision']=='explore' and histories[-1][0]['source_url']=='https://example.com/source0'
            assert browser.evaluate("document.querySelector('#workspace-content').textContent.includes('Synthetic appointment tool') && !document.querySelector('#recommendations img')")
            scenario['fail']=True
            browser.evaluate("document.querySelector('#processing-acknowledgment').checked=true;document.querySelector('#discover').click();true")
            wait("document.querySelector('#status').textContent.includes('could not complete')")
            assert browser.evaluate("document.querySelector('#recommendations article h2').textContent.includes('Second tool') && document.querySelector('#workspace-content').textContent.includes('Synthetic appointment tool')")
            reload()
            assert browser.evaluate("document.querySelector('#recommendations article h2').textContent.includes('Second tool') && document.querySelector('#workspace-content').textContent.includes('Synthetic appointment tool')")
            assert browser.evaluate("document.querySelector('#discovery-activity').hidden && document.querySelector('#discover').textContent==='Discover AI opportunities'")
            scenario['fail']=False
            for mode in ('clarify','invalid','zero'):
                scenario['mode']=mode
                browser.evaluate("document.querySelector('#access-code').value='xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx';document.querySelector('#processing-acknowledgment').checked=true;document.querySelector('#discover').click();true")
                wait("!document.querySelector('#discover').disabled")
                assert browser.evaluate("document.querySelector('#discovery-activity').hidden && document.querySelector('#discover').textContent==='Discover AI opportunities'")
                assert browser.evaluate("document.querySelector('#workspace-content').textContent.includes('Synthetic appointment tool')")
            scenario['mode']='normal'
            browser.evaluate("document.querySelector('#processing-acknowledgment').checked=true;document.querySelector('#discover').click();true")
            wait("!document.querySelector('#discover').disabled && !!document.querySelector('#recommendations article')")
            # Exercise the same cleanup path for interruption, timeout and storage failure.
            for failure in ('network','timeout'):
                browser.evaluate("window.realFetch=window.fetch;window.fetch=()=>Promise.reject(new DOMException('synthetic',%s));document.querySelector('#processing-acknowledgment').checked=true;document.querySelector('#discover').click();true" % json.dumps('AbortError' if failure=='timeout' else 'NetworkError'))
                wait("!document.querySelector('#discover').disabled")
                assert browser.evaluate("document.querySelector('#discovery-activity').hidden && !!document.querySelector('#recommendations article')")
                browser.evaluate("window.fetch=window.realFetch;true")
            browser.evaluate("window.realSet=Storage.prototype.setItem;Storage.prototype.setItem=function(){throw new DOMException('full','QuotaExceededError')};document.querySelector('#processing-acknowledgment').checked=true;document.querySelector('#discover').click();true")
            wait("!document.querySelector('#discover').disabled")
            assert browser.evaluate("document.querySelector('#discovery-activity').hidden && document.querySelector('#status').textContent.includes('not saved') && !!document.querySelector('#recommendations article')")
            browser.evaluate("Storage.prototype.setItem=window.realSet;true")
            browser.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
            assert browser.evaluate("getComputedStyle(document.querySelector('.activity-lens')).animationName==='none'")
            browser.call('Emulation.setEmulatedMedia',{'features':[]})
            # Projects have independent decisions and remain switchable after navigation.
            browser.evaluate("document.querySelector('#new-project').click();document.querySelector('#project-text').value='A different project describes an art museum collection.';document.querySelector('#project-text').dispatchEvent(new Event('input'));true")
            assert browser.evaluate("!document.querySelector('#workspace-content').textContent.includes('Synthetic appointment tool')")
            browser.evaluate("document.querySelector('#access-code').value='xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx';document.querySelector('#processing-acknowledgment').checked=true;document.querySelector('#discover').click();true")
            wait("!!document.querySelector('#recommendations article')")
            assert histories[-1]==[]
            browser.evaluate("document.querySelector('#project-select').selectedIndex=0;document.querySelector('#project-select').dispatchEvent(new Event('change'));true")
            assert browser.evaluate("document.querySelector('#workspace-content').textContent.includes('Synthetic appointment tool')")
            # A storage failure cannot claim that an action was saved.
            browser.evaluate("window.realSet=Storage.prototype.setItem;Storage.prototype.setItem=function(){throw new DOMException('full','QuotaExceededError')};true")
            click('#recommendations','Remember')
            assert browser.evaluate("document.querySelector('#status').textContent.includes('not saved') && !document.querySelector('#recommendations .decision-badge').textContent.includes('Remembered')")
            browser.evaluate("Storage.prototype.setItem=window.realSet;true")
            before=len(calls)
            browser.evaluate("document.querySelector('#new-project').click();true")
            browser.evaluate('''(async()=>{const el=document.querySelector('#project-file'), d=new DataTransfer();d.items.add(new File(['A synthetic text project for an appointment service.'],'project.txt',{type:'text/plain'}));el.files=d.files;await el.onchange({target:el});return true})()''')
            assert browser.evaluate("document.querySelector('#project-text').value.includes('synthetic text project')")
            pdf=base64.b64encode(pdf_fixture('A synthetic PDF project for appointment scheduling.')).decode()
            browser.evaluate('''(async()=>{const bytes=Uint8Array.from(atob(%s),c=>c.charCodeAt(0)),el=document.querySelector('#project-file'),d=new DataTransfer();d.items.add(new File([bytes],'project.pdf',{type:'application/pdf'}));el.files=d.files;await el.onchange({target:el});return true})()'''%json.dumps(pdf))
            assert browser.evaluate("document.querySelector('#project-text').value.includes('synthetic PDF project')"),browser.evaluate("document.querySelector('#status').textContent")
            browser.evaluate("document.querySelector('#github-url').value='https://github.com/example/project';document.querySelector('#access-code').value='xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx';document.querySelector('#read-github').click();true")
            wait("document.querySelector('#project-text').value.includes('public repository')")
            assert len(calls)==before
            assert browser.evaluate("document.querySelector('#intelligence-field') && document.querySelector('.signature-figure').classList.contains('field-ready')")
            browser.call('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
            assert browser.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
            browser.evaluate("localStorage.setItem('nextwise.online.workspace.v2.user.11111111-1111-4111-8111-111111111111','{malformed');true");reload()
            assert browser.evaluate("document.querySelector('#status').textContent.includes('could not be read') && localStorage.getItem('nextwise.online.workspace.v2.user.11111111-1111-4111-8111-111111111111')==='{malformed'")
            assert not browser.blocked_requests
            print('PASS: packaged browser lifecycle, migration, reload, history, isolation, quota, TXT, PDF, GitHub and simulated discovery')
        finally:
            chrome.terminate();chrome.wait(timeout=10);server.shutdown();server.server_close()
