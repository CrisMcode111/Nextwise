"""Offline Chrome verification of packaged account gate and pending artwork."""
import base64
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build_online_mvp import build
from check_nextwise_browser import Browser
from public_demo_browser import pdf_fixture

USER='11111111-1111-4111-8111-111111111111'
release=threading.Event()
with tempfile.TemporaryDirectory(prefix='whatnext-browser-',ignore_cleanup_errors=True) as temp:
    bundle=Path(temp)/'bundle';build(bundle)
    fixed_workspace_messages=sorted(set(re.findall(r"tr\('([^']*)'\)",(bundle/'public/demo.js').read_text(encoding='utf-8'))))
    class Handler(SimpleHTTPRequestHandler):
        # Keep connections alive while Chrome consumes the complete large admin
        # script; the HTTP/1.0 fixture intermittently reset the final bytes.
        protocol_version='HTTP/1.1'
        billing_request=None
        privacy_request=None
        export_decision=None
        export_disclosures=0
        discovery_languages=[]
        user=USER
        repository_failure=False
        legal_available=False
        admitted=True
        admission_status='admitted'
        def log_message(self,*args): pass
        def do_GET(self):
            if self.path=='/api/legal':
                content={language:{key:language+' '+key+' <b>literal</b>' for key in ('privacy','terms','beta')} for language in ('en','fr')}
                raw=json.dumps({'available':self.legal_available,'content':content if self.legal_available else None}).encode()
                self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw);return
            if self.path=='/legal':self.path='/legal.html'
            super().do_GET()
        def do_POST(self):
            length=int(self.headers.get('Content-Length','0'));body=self.rfile.read(length)
            code=200
            if self.path=='/api/admission':
                if self.admitted:value={'user_id':self.user,'status':self.admission_status}
                else:code=401;value={'message':'Authentication is unavailable.'}
            elif self.path=='/api/feedback': value={'accepted':True}
            elif self.path=='/api/admin/overview': value={'settings':{'discovery_enabled':True,'registration_enabled':False,
                'version':1,'max_admitted':10,'user_daily':1,'user_monthly':5,'global_daily':5,'global_monthly':50},'usage':{},
                'users':{},'feedback':{'feasibility':{'responses':0,'eligible':1,'missing':1}},'open_investigations':0}
            elif self.path=='/api/admin/users-page': value={'users':[{'user_id':USER,'status':'admitted'}],'next':None}
            elif self.path=='/api/admin/cases-page': value={'cases':[{'id':USER,'investigator':'evidence','trigger':'missing_source_date','observation':'A returned recommendation had no usable search-provider publication date. This is a review signal, not proof of a defect or of the development date.','engine_version':'v1','feedback_count':0,'status':'open','version':1,'human_validated':False},
                {'id':USER,'investigator':'relevance','trigger':'cost_concern','observation':'A user submitted the structured signal cost_concern. Review is required; this is not a confirmed defect.','engine_version':'v1','feedback_count':1,'status':'under_review','version':1,'human_validated':False},
                {'id':USER,'investigator':'relevance','trigger':'low_feasibility','observation':'A user rated discovery feasibility 1 or 2 out of 5. Review is required; this is not a confirmed defect.','engine_version':'v1','feedback_count':1,'status':'open','version':1,'human_validated':False}]}
            elif self.path=='/api/admin/case-observations': value={'observations':[{'id':USER,'discovery_id':USER,'recommendation_id':None,'event_type':'reason','evaluation':'insufficient_evidence','engine_version':'v1','created_at':'2026-01-01T00:00:00Z'}],'next':None}
            elif self.path=='/api/admin/account-export': value={'user_id':USER,'kind':'account','records':[{'user_id':USER,'status':'admitted'}],'next':None}
            elif self.path=='/api/admin/expire-feedback': value={'removed':3}
            elif self.path=='/api/admin/expire-usage': value={'removed':1}
            elif self.path=='/api/admin/export-dispose': value={'disposed':True}
            elif self.path=='/api/admin/erase-account': value={'status':'pending_execution','removed':0}
            elif self.path=='/api/admin/privacy-review': value={'items':[{'id':USER,'item_id':USER,'kind':'case','status':'pending','fingerprint':'a'*64}],'next':None}
            elif self.path=='/api/admin/privacy-text': value={'fields':{'observation':'PRIVATE_FRAGMENT and other evidence','hypothesis':None,'resolution':None},'fingerprint':'a'*64}
            elif self.path=='/api/admin/privacy-apply-text': Handler.privacy_request=json.loads(body);value={'updated':True}
            elif self.path=='/api/admin/export-start': Handler.export_decision=None;value={'request_id':USER}
            elif self.path=='/api/admin/export-review':
                request=json.loads(body)
                if request['disclose'] and not Handler.export_decision: code=404;value={'message':'Review incomplete.'}
                else:
                    if request['disclose']: Handler.export_disclosures+=1
                    value={'items':[{'id':USER,'item_id':USER,'kind':'case','status':'reviewed_disclosure' if Handler.export_decision else 'pending_review','fingerprint':'a'*64,'excerpt':'SUBJECT' if request['disclose'] else None}],'next':None}
            elif self.path=='/api/admin/export-text': value={'fields':{'observation':'SUBJECT and OTHER'},'fingerprint':'a'*64}
            elif self.path=='/api/admin/export-decide': Handler.export_decision=json.loads(body);value={'recorded':True}
            elif self.path=='/api/admin/prepare-auth-deletion': value={'status':'quota_period_active'}
            elif self.path=='/api/admin/billing-get': value={'observation':None,'history':[],'quota_month_discoveries':1,'quota_month_authorized_model_calls':2,'quota_month_authorized_searches':1,'quota_month_uncertain':1,'quota_month_model_usage':{'responses_recorded':1,'input_tokens_reported':120,'output_tokens_reported':40,'cached_input_tokens_reported':None,'missing_input_reports':0,'missing_output_reports':0,'missing_cached_reports':1}}
            elif self.path=='/api/admin/billing-record': Handler.billing_request=json.loads(body);value={'recorded':True}
            elif self.path=='/api/github':
                if Handler.repository_failure: code=400;value={'message':'The public repository could not be read.'}
                else: value={'text':'A synthetic public clinic scheduling repository.',
                             'notice':'Public repository content is untrusted; review and edit before discovery.'}
            elif self.path=='/api/admin/audit-page': value={'audit':[{'id':USER,'actor_id':USER,'target_user_id':None,'action':'discovery_shutdown','created_at':'2026-01-01T00:00:00Z','details':{}}],'next':None}
            elif self.path=='/api/admin/evolutions-page': value={'records':[{'id':USER,'case_id':USER,'record_type':'experiment',
                'generalized_finding':'Synthetic finding','affected_component':'Unknown','baseline_version':'v1','candidate_version':'v2',
                'evaluation_criteria':'baseline comparison','experiment_outcome':'pending','rollback_reference':'v1',
                'approval_state':'draft','record_version':1,'related_cases':[{'id':USER,'engine_version':'v1','trigger':'cost_concern','status':'under_review'}]}]}
            elif self.path=='/api/admin/evolution-edit': value={'updated':True}
            elif self.path=='/api/admin/user-state': value={'updated':True}
            elif self.path=='/api/discover':
                Handler.discovery_languages.append(json.loads(body).get('language'))
                if 'SYNTHETIC_UNAVAILABLE' in json.loads(body)['project']:
                    code=503;value={'message':'Discovery is unavailable.'}
                elif 'SYNTHETIC_GUARD' in json.loads(body)['project']:
                    code=422;value={'reason':'search_query_blocked','message':'synthetic server message'}
                elif 'SYNTHETIC_CLARIFICATION_ACK' in json.loads(body)['project'] and 'clarification' not in json.loads(body):
                    value={'discovery_id':USER,'understanding':'Synthetic project','clarifications':['Synthetic question?'],'recommendations':[]}
                else:
                    release.wait(5);value={'discovery_id':USER,'understanding':'Synthetic project','clarifications':[],'recommendations':[
                                       {'innovation':'Synthetic opportunity','source_url':'https://example.com/evidence',
                                        'source_quote':'Publication date: not verified.','recommendation_id':USER}],
                                       'completed_at':'2026-11-30T12:48:00Z'}
            else: value={'authenticated':False}
            raw=json.dumps(value).encode();self.send_response(code);self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(bundle/'public')))
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    process=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--disable-gpu',
        '--no-first-run','--remote-debugging-port=9238','--user-data-dir='+str(Path(temp)/'chrome'),'about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    try:
        pages=None
        for _ in range(80):
            try: pages=json.load(urllib.request.urlopen('http://127.0.0.1:9238/json',timeout=1));break
            except Exception: time.sleep(.15)
        if not pages: raise RuntimeError('Chrome debugging endpoint unavailable')
        browser=Browser(next(p['webSocketDebuggerUrl'] for p in pages if p['type']=='page'))
        browser.call('Page.enable');browser.call('Runtime.enable');browser.call('Network.enable')
        browser.call('Page.addScriptToEvaluateOnNewDocument',{'source':"window.__testErrors=[];window.__testScripts=[];addEventListener('error',e=>window.__testErrors.push(String(e.message)+' '+String(e.filename)+':'+e.lineno),true);addEventListener('load',e=>{if(e.target instanceof HTMLScriptElement)window.__testScripts.push(e.target.src)},true);"})
        if os.environ.get('NEXTWISE_ADMIN_NAVIGATION_TEST')=='1':
            browser.call('Page.navigate',{'url':'http://127.0.0.1:%s/index.html'%server.server_port})
            for _ in range(100):
                if browser.evaluate("location.pathname==='/index.html'"):break
                time.sleep(.1)
            browser.evaluate("localStorage.setItem('nextwise.language','fr')")
            for attempt in range(12):
                browser.call('Page.navigate',{'url':'http://127.0.0.1:%s/index.html'%server.server_port})
                for _ in range(100):
                    if browser.evaluate("!!document.querySelector('#discover')?.onclick"):break
                    time.sleep(.1)
                else:raise AssertionError((attempt,'workspace did not load'))
                browser.evaluate("window.dispatchEvent(new StorageEvent('storage',{key:'nextwise.session.change'}))")
                browser.call('Page.navigate',{'url':'http://127.0.0.1:%s/admin.html'%server.server_port})
                for _ in range(100):
                    if browser.evaluate("document.querySelector('#admin-status')?.textContent === 'Aperçu actualisé.'"):break
                    time.sleep(.1)
                else:raise AssertionError((attempt,browser.evaluate("({url:location.href,ready:document.readyState,title:document.title,status:document.querySelector('#admin-status')?.textContent,errors:window.__testErrors,resources:performance.getEntriesByType('resource').map(e=>({name:e.name,status:e.responseStatus}))})")))
            print('PASS: 12 workspace-to-administration navigations in French')
            raise SystemExit(0)
        def verify_admin_errors(language):
            scenarios=[
                ('/api/admin/users-page','Load users','Charger les utilisateurs','Users could not be loaded.','Impossible de charger les utilisateurs.',False),
                ('/api/admin/registration','Open registration','Ouvrir les inscriptions','Registration could not be changed. Refresh and retry.','Les inscriptions n’ont pas pu être modifiées. Actualisez et réessayez.',False),
                ('/api/admin/limits','Save limits','Enregistrer les limites','Limits could not be saved. Refresh and retry.','Les limites n’ont pas pu être enregistrées. Actualisez et réessayez.',False),
                ('/api/admin/billing-get','Load billing record','Charger le relevé','Billing record could not be loaded.','Impossible de charger le relevé.',False),
                ('/api/admin/cases-page','Load cases','Charger les dossiers','Cases could not be loaded.','Impossible de charger les dossiers.',False),
                ('/api/admin/evolutions-page','Load records','Charger les dossiers','Records could not be loaded.','Impossible de charger les dossiers d’évolution.',True),
                ('/api/admin/account-export','Load JSON page','Charger une page JSON','Export could not be loaded.','Impossible de charger l’export.',False),
                ('/api/admin/erase-account','Erase account application data','Supprimer les données applicatives du compte','Account erasure failed.','Échec de la suppression du compte.',False),
                ('/api/admin/prepare-auth-deletion','Check readiness for Auth identity deletion','Vérifier la préparation à la suppression de l’identité Auth','Auth deletion readiness could not be checked.','Impossible de vérifier la préparation à la suppression Auth.',False),
                ('/api/admin/expire-feedback','Remove a batch of feedback older than 90 days','Supprimer un lot d’avis de plus de 90 jours','Feedback cleanup failed.','Échec du nettoyage des avis.',False),
                ('/api/admin/audit-page','Load audit history','Charger l’historique','Audit history could not be loaded.','Impossible de charger l’historique.',False)]
            browser.evaluate("window.originalTestFetch=window.fetch; window.confirm=()=>true; window.fetch=(url,...args)=>url===window.failedTestRoute?Promise.resolve(new Response('{}',{status:503})):window.originalTestFetch(url,...args)")
            try:
                for route,en_label,fr_label,en_error,fr_error,last in scenarios:
                    label=fr_label if language=='fr' else en_label
                    expected=fr_error if language=='fr' else en_error
                    browser.evaluate("window.failedTestRoute=%s; document.querySelector('#admin-status').textContent=''; {const buttons=[...document.querySelectorAll('#admin-overview button')].filter(x=>x.textContent===%s); if(!buttons.length)throw Error('missing test button'); buttons[%s].click()}"%(json.dumps(route),json.dumps(label,ensure_ascii=False),'buttons.length-1' if last else '0'))
                    for _ in range(50):
                        if browser.evaluate("document.querySelector('#admin-status').textContent===%s"%json.dumps(expected,ensure_ascii=False)):break
                        time.sleep(.1)
                    else: raise AssertionError((language,route,expected,browser.evaluate("document.querySelector('#admin-status').textContent")))
            finally:
                browser.evaluate("window.fetch=window.originalTestFetch; delete window.failedTestRoute")
        def verify_privacy_text(language):
            fr=language=='fr'
            load='Charger l’examen de confidentialité' if fr else 'Load privacy review'
            inspect='Examiner le texte partagé' if fr else 'Inspect shared text'
            redact='Caviarder le fragment' if fr else 'Redact fragment'
            fragment='Fragment exact' if fr else 'Exact fragment'
            reason='Motif de la modification' if fr else 'Reason for change'
            user_label='Identifiant utilisateur' if fr else 'User ID'
            # Select the erasure account input, not the separate export or hold inputs.
            browser.evaluate("window.confirm=()=>true;[...document.querySelectorAll('#admin-overview label')].filter(x=>x.firstChild?.textContent===%s).at(-1).querySelector('input').value=%s;[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent===%s).click()"%(json.dumps(user_label,ensure_ascii=False),json.dumps(USER),json.dumps(load,ensure_ascii=False)))
            for _ in range(50):
                if browser.evaluate("[...document.querySelectorAll('#admin-overview button')].some(x=>x.textContent===%s)"%json.dumps(inspect,ensure_ascii=False)):break
                time.sleep(.1)
            else: raise AssertionError('privacy review did not load')
            browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent===%s).click()"%json.dumps(inspect,ensure_ascii=False))
            for _ in range(50):
                if browser.evaluate("[...document.querySelectorAll('#admin-overview pre')].some(x=>x.textContent==='PRIVATE_FRAGMENT and other evidence')"):break
                time.sleep(.1)
            else: raise AssertionError('review text was not displayed unchanged')
            browser.evaluate("[...document.querySelectorAll('#admin-overview label')].find(x=>x.firstChild?.textContent===%s).querySelector('textarea').value='PRIVATE_FRAGMENT';[...document.querySelectorAll('#admin-overview label')].find(x=>x.firstChild?.textContent===%s).querySelector('textarea').value='Synthetic review';[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent===%s).click()"%(json.dumps(fragment,ensure_ascii=False),json.dumps(reason,ensure_ascii=False),json.dumps(redact,ensure_ascii=False)))
            for _ in range(50):
                if Handler.privacy_request and Handler.privacy_request['action']=='redact':break
                time.sleep(.1)
            else: raise AssertionError('review action not sent')
            assert Handler.privacy_request['fragment']=='PRIVATE_FRAGMENT' and Handler.privacy_request['user_id']==USER
            Handler.privacy_request=None

        def verify_export_request(language):
            fr=language=='fr'
            label=lambda en,translated: translated if fr else en
            user=label('User ID','Identifiant utilisateur')
            start=label('Start export request','Créer la demande d’export')
            inspect=label('Inspect export material','Examiner les éléments à exporter')
            decide=label('Record export decision','Enregistrer la décision d’export')
            generate=label('Generate complete JSON export','Générer l’export JSON complet')
            reason=label('Decision reason','Motif de la décision')
            date=label('Review date','Date de réexamen')
            excerpt=label('Approved excerpt (optional)','Extrait approuvé (facultatif)')
            js=lambda value:json.dumps(value,ensure_ascii=False)
            browser.evaluate("[...document.querySelectorAll('#admin-overview label')].find(x=>x.firstChild?.textContent===%s).querySelector('input').value=%s;[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent===%s).click()"%(js(user),js(USER),js(start)))
            for _ in range(50):
                if browser.evaluate("[...document.querySelectorAll('#admin-overview button')].some(x=>x.textContent===%s)"%js(inspect)):break
                time.sleep(.1)
            else: raise AssertionError('export review did not load')
            browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent===%s).click()"%js(inspect))
            for _ in range(50):
                if browser.evaluate("[...document.querySelectorAll('#admin-overview pre')].some(x=>x.textContent==='SUBJECT and OTHER')"):break
                time.sleep(.1)
            else: raise AssertionError('export inspection failed')
            browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent===%s).click()"%js(generate))
            for _ in range(50):
                if browser.evaluate("document.querySelector('#admin-status').textContent.includes(%s)"%js(label('Export is incomplete','L’export est incomplet'))):break
                time.sleep(.1)
            else: raise AssertionError('pending export was not blocked')
            browser.evaluate("{const section=[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent===%s).parentElement;const get=s=>[...section.querySelectorAll('label')].find(x=>x.firstChild?.textContent===s);get(%s).querySelector('textarea').value='Synthetic review';get(%s).querySelector('input').value='2099-12-31';get(%s).querySelector('textarea').value='SUBJECT';section.querySelector('button:last-child').click()}"%(js(decide),js(reason),js(date),js(excerpt)))
            for _ in range(50):
                if Handler.export_decision:break
                time.sleep(.1)
            else: raise AssertionError('export decision not sent')
            assert Handler.export_decision['request_id']==USER and Handler.export_decision['excerpt']=='SUBJECT'
            browser.evaluate("window.testExportBlob=null; if(!window.originalCreateObjectURL){window.originalCreateObjectURL=URL.createObjectURL.bind(URL); URL.createObjectURL=blob=>{blob.text().then(text=>window.testExportBlob=text);return window.originalCreateObjectURL(blob)}};[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent===%s).click()"%js(generate))
            for _ in range(50):
                if Handler.export_disclosures and browser.evaluate('window.testExportBlob!==null'):break
                time.sleep(.1)
            else: raise AssertionError('reviewed export was not generated')
            saved=json.loads(browser.evaluate('window.testExportBlob'))
            assert saved['request_id']==USER and saved['records']['privacy_review'][0]['excerpt']=='SUBJECT'
            assert 'OTHER' not in json.dumps(saved)
            Handler.export_disclosures=0
            dispose=label('Dispose export request','Clôturer la demande d’export')
            disposal_reason=label('Disposal reason','Motif de clôture')
            browser.evaluate("[...document.querySelectorAll('#admin-overview label')].find(x=>x.firstChild?.textContent===%s).querySelector('textarea').value='Synthetic completed request';[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent===%s).click()"%(js(disposal_reason),js(dispose)))
            for _ in range(50):
                if browser.evaluate("document.querySelector('#admin-status').textContent===%s"%js(label('Export request disposed.','Demande d’export clôturée.'))):break
                time.sleep(.1)
            else: raise AssertionError('export disposal failed')
            cleanup=label('Remove a batch of expired usage','Supprimer un lot de données d’utilisation expirées')
            browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent===%s).click()"%js(cleanup))
            for _ in range(50):
                if browser.evaluate("document.querySelector('#admin-status').textContent===%s"%js(label('Expired usage removed: 1','Données d’utilisation expirées supprimées : 1'))):break
                time.sleep(.1)
            else: raise AssertionError('usage retention failed')

        def verify_admin_statuses(language):
            scenarios=[
                ('/api/admin/erase-account','Erase account application data','Supprimer les données applicatives du compte',
                 [('more','More feedback remains; repeat the operation.','Des avis restent à supprimer ; répétez l’opération.'),
                  ('pending_export','An export request is still open; complete or dispose it before erasure.','Une demande d’exportation est encore ouverte ; terminez-la ou clôturez-la avant la suppression.'),
                  ('pending_execution','An execution is still active; retry after it ends or is reconciled.','Une exécution est encore active ; réessayez après sa fin ou sa réconciliation.'),
                  ('pending_review','Shared investigation material requires review; erasure is not complete.','Les éléments d’enquête partagés nécessitent un examen ; la suppression n’est pas terminée.'),
                  ('pending_retention','A retention hold prevents erasure.','Une mesure de conservation empêche la suppression.'),
                  ('completed','Selected application data removed. Usage and other data sources still require review.','Données applicatives sélectionnées supprimées. L’utilisation et les autres sources de données doivent encore être examinées.')]),
                ('/api/admin/prepare-auth-deletion','Check readiness for Auth identity deletion','Vérifier la préparation à la suppression de l’identité Auth',
                 [('ready','Auth identity may be deleted by the owner after separate authorization.','L’identité Auth peut être supprimée par le propriétaire après une autorisation distincte.'),
                  ('quota_period_active','The current quota period or an execution is still active.','La période de quota ou une exécution est encore active.'),
                  ('identity_absent','The identity is absent. Retained data still requires review.','L’identité est absente. Les données conservées nécessitent encore un examen.'),
                  ('actor_review_required','Historical administrator activity requires separate review.','Une activité administrative antérieure nécessite un examen séparé.'),
                  ('unavailable','Complete application erasure first.','Terminez d’abord la suppression applicative.')])]
            browser.evaluate("window.originalTestFetch=window.fetch; window.confirm=()=>true; window.fetch=(url,...args)=>url===window.statusTestRoute?Promise.resolve(new Response(JSON.stringify(window.statusTestBody),{status:200,headers:{'Content-Type':'application/json'}})):window.originalTestFetch(url,...args)")
            try:
                for route,en_label,fr_label,states in scenarios:
                    for state,en_message,fr_message in states:
                        label=fr_label if language=='fr' else en_label
                        expected=fr_message if language=='fr' else en_message
                        browser.evaluate("window.statusTestRoute=%s;window.statusTestBody=%s;document.querySelector('#admin-status').textContent='';[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent===%s).click()"%(json.dumps(route),json.dumps({'status':state,'removed':3}),json.dumps(label,ensure_ascii=False)))
                        for _ in range(50):
                            if browser.evaluate("document.querySelector('#admin-status').textContent.includes(%s)"%json.dumps(expected,ensure_ascii=False)):break
                            time.sleep(.1)
                        else: raise AssertionError((language,route,state,browser.evaluate("document.querySelector('#admin-status').textContent")))
            finally:
                browser.evaluate("window.fetch=window.originalTestFetch; delete window.statusTestRoute; delete window.statusTestBody")
        def verify_admin_mutation_errors(language):
            fr=language=='fr'
            def click(label,last=False,scope='#admin-overview'):
                browser.evaluate("{const buttons=[...document.querySelectorAll(%s+' button')].filter(x=>x.textContent===%s);if(!buttons.length)throw Error('missing test button');buttons[%s].click()}"%(json.dumps(scope),json.dumps(label,ensure_ascii=False),'buttons.length-1' if last else '0'))
            def wait_for(expression):
                for _ in range(50):
                    if browser.evaluate(expression):return
                    time.sleep(.1)
                raise AssertionError((language,expression))
            click('Charger les utilisateurs' if fr else 'Load users')
            wait_for("[...document.querySelectorAll('#admin-overview button')].some(x=>x.textContent===%s)"%json.dumps('Suspendre' if fr else 'Suspend'))
            click('Charger les dossiers' if fr else 'Load cases')
            wait_for("[...document.querySelectorAll('#admin-overview button')].some(x=>x.textContent===%s)"%json.dumps('Enregistrer l’examen' if fr else 'Save review',ensure_ascii=False))
            click('Charger les dossiers' if fr else 'Load records',last=fr)
            wait_for("[...document.querySelectorAll('#admin-overview button')].some(x=>x.textContent===%s)"%json.dumps('Modifier le brouillon' if fr else 'Edit draft'))
            click('Modifier le brouillon' if fr else 'Edit draft')
            scenarios=[
                ('/api/admin/user-state','Suspend','Suspendre','User state could not be changed. Refresh and retry.','L’état de l’utilisateur n’a pas pu être modifié. Actualisez et réessayez.'),
                ('/api/admin/case-observations','Load linked observations','Charger les observations liées','Linked observations could not be loaded.','Impossible de charger les observations liées.'),
                ('/api/admin/case-review','Save review','Enregistrer l’examen','Case could not be saved. Refresh and retry.','Impossible d’enregistrer le dossier. Actualisez et réessayez.'),
                ('/api/admin/evolution-related','Save related cases','Enregistrer les dossiers associés','Record could not be saved. Check its fields and retry.','Impossible d’enregistrer le dossier. Vérifiez les champs et réessayez.'),
                ('/api/admin/evolution-decide','Approve','Approuver','Record could not be saved. Check its fields and retry.','Impossible d’enregistrer le dossier. Vérifiez les champs et réessayez.'),
                ('/api/admin/evolution-edit','Save draft','Enregistrer le brouillon','Record could not be saved. Check its fields and retry.','Impossible d’enregistrer le dossier. Vérifiez les champs et réessayez.')]
            browser.evaluate("window.originalTestFetch=window.fetch; window.confirm=()=>true; window.fetch=(url,...args)=>url===window.failedTestRoute?Promise.resolve(new Response('{}',{status:503})):window.originalTestFetch(url,...args)")
            try:
                for route,en_label,fr_label,en_error,fr_error in scenarios:
                    expected=fr_error if fr else en_error
                    browser.evaluate("window.failedTestRoute=%s; document.querySelector('#admin-status').textContent=''"%json.dumps(route))
                    click(fr_label if fr else en_label)
                    wait_for("document.querySelector('#admin-status').textContent===%s"%json.dumps(expected,ensure_ascii=False))
                browser.evaluate("window.failedTestRoute='/api/admin/shutdown';document.querySelector('#admin-status').textContent='';document.querySelector('#admin-shutdown').click()")
                wait_for("document.querySelector('#admin-status').textContent===%s"%json.dumps('L’arrêt n’a pas pu être confirmé. Actualisez et réessayez.' if fr else 'Shutdown could not be confirmed. Refresh and retry.',ensure_ascii=False))
            finally:
                browser.evaluate("window.fetch=window.originalTestFetch; delete window.failedTestRoute")
        def verify_workspace_errors(language):
            fr=language=='fr'
            scenarios=[
                ('/api/discover','network','Discovery failed.','La recherche a échoué.'),
                ('/api/discover','malformed','Discovery failed.','La recherche a échoué.'),
                ('/api/discover','unavailable','Discovery is unavailable.','La recherche est indisponible.'),
                ('/api/github','network','Repository could not be read.','Impossible de lire le dépôt.'),
                ('/api/github','malformed','Repository could not be read.','Impossible de lire le dépôt.')]
            browser.evaluate("window.originalTestFetch=window.fetch;window.fetch=(url,...args)=>url===window.failedTestRoute?(window.failedTestMode==='network'?Promise.reject(new TypeError('Failed to fetch')):Promise.resolve(new Response(window.failedTestMode==='malformed'?'not JSON':JSON.stringify({message:'Discovery is unavailable.'}),{status:503}))):window.originalTestFetch(url,...args)")
            try:
                for route,mode,en_message,fr_message in scenarios:
                    expected=fr_message if fr else en_message
                    selector='#discover' if route=='/api/discover' else '#read-github'
                    browser.evaluate("window.failedTestRoute=%s;window.failedTestMode=%s;document.querySelector('#status').textContent='';document.querySelector(%s).click()"%(json.dumps(route),json.dumps(mode),json.dumps(selector)))
                    for _ in range(50):
                        if browser.evaluate("document.querySelector('#status').textContent.startsWith(%s)"%json.dumps(expected,ensure_ascii=False)):break
                        time.sleep(.1)
                    else: raise AssertionError((language,route,mode,browser.evaluate("document.querySelector('#status').textContent")))
                    assert browser.evaluate("document.querySelector('#recommendations').textContent.includes('Synthetic opportunity')")
            finally:
                browser.evaluate("window.fetch=window.originalTestFetch; delete window.failedTestRoute; delete window.failedTestMode")
        downloads=Path(temp)/'downloads';downloads.mkdir()
        browser.call('Browser.setDownloadBehavior',{'behavior':'allow','downloadPath':str(downloads)})
        browser.call('Page.navigate',{'url':'http://127.0.0.1:%s/index.html'%server.server_port})
        for _ in range(100):
            if browser.evaluate("document.querySelector('#discover')?.onclick != null"):break
            time.sleep(.1)
        browser.evaluate("localStorage.setItem('nextwise.language','en'); location.reload()")
        for _ in range(100):
            try:
                if browser.evaluate("document.documentElement.lang === 'en' && document.querySelector('#discover')?.onclick != null"):break
            except RuntimeError:
                pass
            time.sleep(.1)
        assert browser.evaluate("!document.querySelector('.assistant-layout').hidden")
        assert browser.evaluate("window.NEXTWISE_WORKSPACE_KEY==='nextwise.online.workspace.v2.user.%s'"%USER)
        assert browser.evaluate("!document.querySelector('#processing-acknowledgment').checked && document.querySelector('#processing-disclosure').textContent.includes('clarification answers') && document.querySelector('#processing-disclosure').textContent.includes('cannot identify every')")
        browser.evaluate("document.querySelector('#project-text').value='A synthetic clinic requires scheduling support.'; document.querySelector('#project-text').dispatchEvent(new Event('input')); document.querySelector('#discover').click()")
        assert browser.evaluate("document.querySelector('#status').textContent==='Acknowledge external processing before discovery.'")
        assert Handler.discovery_languages==[]
        browser.evaluate("document.querySelector('#processing-acknowledgment').checked=true")
        browser.evaluate("document.querySelector('#project-text').value='A synthetic clinic requires scheduling support.'; document.querySelector('#project-text').dispatchEvent(new Event('input')); document.querySelector('#discover').click();")
        for _ in range(30):
            if browser.evaluate("!document.querySelector('#discovery-activity').hidden"):break
            time.sleep(.1)
        assert browser.evaluate("!document.querySelector('#discovery-activity').hidden")
        assert browser.evaluate("getComputedStyle(document.querySelector('.activity-lens')).animationName==='lens-focus'")
        browser.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        assert browser.evaluate("getComputedStyle(document.querySelector('.activity-lens')).animationName==='none'")
        browser.call('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
        assert browser.evaluate("document.documentElement.scrollWidth <= window.innerWidth+1")
        assert browser.evaluate("document.querySelector('#processing-acknowledgment').labels.length===1 && document.querySelector('#processing-acknowledgment').getBoundingClientRect().width<40")
        browser.evaluate("document.querySelector('#discovery-activity').scrollIntoView({block:'center'})")
        shot=Path(tempfile.gettempdir())/'whatnext-beta-activity-review.png'
        shot.write_bytes(base64.b64decode(browser.call('Page.captureScreenshot',{'format':'png'})['data']))
        release.set()
        for _ in range(60):
            if browser.evaluate("document.querySelector('#discovery-activity').hidden"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#discovery-activity').hidden")
        assert Handler.discovery_languages == ['en']
        assert browser.evaluate("document.querySelector('#recommendations').textContent.includes('Share optional feedback') && document.querySelector('#recommendations').textContent.includes('Rate this discovery (optional)')")
        if os.environ.get('NEXTWISE_QUERY_GUARD_BROWSER_ONLY')=='1':
            for language,expected in [('en','Discovery stopped before search.'),('fr','La recherche a été arrêtée avant')]:
                if language=='fr':
                    browser.evaluate("document.querySelector('#language-select').value='fr'; document.querySelector('#language-select').dispatchEvent(new Event('change'))")
                    for _ in range(100):
                        try:
                            if browser.evaluate("document.documentElement.lang === 'fr' && document.querySelector('#discover')?.onclick != null"): break
                        except RuntimeError: pass
                        time.sleep(.1)
                    else: raise AssertionError('French workspace did not load')
                # Imported content remains in scope of the same unchecked consent.
                browser.evaluate("(()=>{document.querySelector('#processing-acknowledgment').checked=false;const f=document.querySelector('#project-file'),d=new DataTransfer();d.items.add(new File(['A synthetic imported scheduling project.'],'project.txt',{type:'text/plain'}));f.files=d.files;f.dispatchEvent(new Event('change'))})()")
                for _ in range(100):
                    if browser.evaluate("document.querySelector('#project-text').value==='A synthetic imported scheduling project.' && !document.querySelector('#discover').disabled"):break
                    time.sleep(.1)
                else: raise AssertionError((language,'TXT import'))
                before=len(Handler.discovery_languages)
                browser.evaluate("document.querySelector('#discover').click()")
                assert len(Handler.discovery_languages)==before
                pdf=base64.b64encode(pdf_fixture('A synthetic PDF scheduling project.')).decode()
                browser.evaluate("(()=>{const p=Uint8Array.from(atob(%s),c=>c.charCodeAt(0)),f=document.querySelector('#project-file'),d=new DataTransfer();d.items.add(new File([p],'project.pdf',{type:'application/pdf'}));f.files=d.files;f.dispatchEvent(new Event('change'))})()"%json.dumps(pdf))
                for _ in range(100):
                    if browser.evaluate("document.querySelector('#project-text').value.includes('A synthetic PDF scheduling project.') && !document.querySelector('#discover').disabled"):break
                    time.sleep(.1)
                else: raise AssertionError((language,'PDF import'))
                browser.evaluate("document.querySelector('#github-url').value='https://github.com/example/project';document.querySelector('#read-github').click()")
                for _ in range(100):
                    if browser.evaluate("document.querySelector('#project-text').value.includes('synthetic public clinic scheduling repository') && !document.querySelector('#discover').disabled"):break
                    time.sleep(.1)
                else: raise AssertionError((language,'GitHub import'))
                browser.evaluate("document.querySelector('#discover').click()")
                assert len(Handler.discovery_languages)==before
                browser.evaluate("document.querySelector('#processing-acknowledgment').focus()")
                browser.call('Input.dispatchKeyEvent',{'type':'keyDown','key':' ','code':'Space','windowsVirtualKeyCode':32})
                browser.call('Input.dispatchKeyEvent',{'type':'keyUp','key':' ','code':'Space','windowsVirtualKeyCode':32})
                assert browser.evaluate("document.querySelector('#processing-acknowledgment').checked")
                browser.evaluate("document.querySelector('#project-text').value='SYNTHETIC_GUARD private fixture for scheduling.'; document.querySelector('#project-text').dispatchEvent(new Event('input')); document.querySelector('#discover').click()")
                for _ in range(100):
                    if browser.evaluate("document.querySelector('#status').textContent.startsWith(%s)"%json.dumps(expected,ensure_ascii=False)): break
                    time.sleep(.1)
                else: raise AssertionError((language,browser.evaluate("document.querySelector('#status').textContent")))
                assert browser.evaluate("document.querySelector('#recommendations').textContent.includes('Synthetic opportunity') && !document.querySelector('#status').textContent.includes('synthetic server message')")
                if language=='en':
                    browser.evaluate("[...document.querySelectorAll('#recommendations button')].find(x=>x.textContent==='Remember').click()")
                else:
                    assert browser.evaluate("document.querySelector('#workspace-content').textContent.includes('Synthetic opportunity')")
                explore='Explorer' if language=='fr' else 'Explore'
                browser.evaluate("[...document.querySelectorAll('#recommendations button')].find(x=>x.textContent===%s).click()"%json.dumps(explore))
                if language=='fr':
                    assert browser.evaluate("document.querySelector('#recommendations .exploration textarea').value==='Synthetic notes: café & original'")
                browser.evaluate("document.querySelector('#recommendations details.lens-details').open=true;document.querySelector('#recommendations .exploration textarea').value='Synthetic notes: café & original';document.querySelector('#recommendations .exploration select').value='investigating'")
                save='Enregistrer les notes et l’avancement' if language=='fr' else 'Save notes and progress'
                browser.evaluate("[...document.querySelectorAll('#recommendations button')].find(x=>x.textContent===%s).click()"%json.dumps(save,ensure_ascii=False))
                assert browser.evaluate("document.querySelector('#recommendations .exploration textarea').value==='Synthetic notes: café & original' && document.querySelector('#recommendations blockquote').textContent==='Publication date: not verified.'")
                dismiss='Écarter' if language=='fr' else 'Dismiss'
                undo='Annuler le rejet' if language=='fr' else 'Undo dismissal'
                browser.evaluate("[...document.querySelectorAll('#recommendations button')].find(x=>x.textContent===%s).click()"%json.dumps(dismiss,ensure_ascii=False))
                browser.evaluate("[...document.querySelectorAll('#workspace-content button')].find(x=>x.textContent===%s).click()"%json.dumps(undo,ensure_ascii=False))
                assert browser.evaluate("document.querySelector('#recommendations .exploration textarea').value==='Synthetic notes: café & original'")
                novelty=[('recent_development','Recent development (source claim; not independently verified)','Développement récent (selon la source ; non vérifié indépendamment)'),
                         ('established_opportunity','Established opportunity','Piste établie'),('novelty_unverified','Novelty not established','Nouveauté non établie')]
                for code,en_label,fr_label in novelty:
                    browser.evaluate("current().records.find(r=>current().latest.includes(r.id)).item.novelty_status=%s;render()"%json.dumps(code))
                    assert browser.evaluate("document.querySelector('#recommendations article .meta').textContent===%s"%json.dumps(fr_label if language=='fr' else en_label,ensure_ascii=False))
            assert Handler.discovery_languages==['en','en','fr']
            assert browser.evaluate("!localStorage.getItem(window.NEXTWISE_WORKSPACE_KEY).includes('processing_acknowledged')")
            browser.evaluate("document.querySelector('#project-text').value='SYNTHETIC_CLARIFICATION_ACK scheduling project.';document.querySelector('#project-text').dispatchEvent(new Event('input'));document.querySelector('#discover').click()")
            for _ in range(100):
                if browser.evaluate("!!document.querySelector('#clarification-answer')"):break
                time.sleep(.1)
            else: raise AssertionError('Clarification input did not appear')
            before=len(Handler.discovery_languages)
            browser.evaluate("document.querySelector('#clarification-answer').value='Synthetic answer';document.querySelector('#processing-acknowledgment').checked=false;document.querySelector('#discover').click()")
            assert browser.evaluate("document.querySelector('#status').textContent==='Confirmez le traitement externe avant la recherche.'")
            assert len(Handler.discovery_languages)==before
            browser.evaluate("document.querySelector('#processing-acknowledgment').checked=true;document.querySelector('#discover').click()")
            for _ in range(100):
                if len(Handler.discovery_languages)>before:break
                time.sleep(.1)
            else: raise AssertionError('Acknowledged clarification was not sent')
            print('PASS: packaged English and French query rejection preserves prior results')
            raise SystemExit(0)
        browser.evaluate("document.querySelector('#language-select').value='fr'; document.querySelector('#language-select').dispatchEvent(new Event('change'))")
        for _ in range(100):
            try:
                if browser.evaluate("document.documentElement.lang === 'fr' && document.querySelector('#discover')?.onclick != null"):break
            except RuntimeError:
                pass  # The execution context can be replaced during reload.
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#discover').textContent === 'Découvrir des pistes IA'")
        assert browser.evaluate("!document.querySelector('#processing-acknowledgment').checked && document.querySelector('#processing-disclosure').textContent.includes('précisions') && document.querySelector('#processing-disclosure').textContent.includes('détails sensibles reformulés')")
        browser.evaluate("document.querySelector('#discover').click()")
        assert browser.evaluate("document.querySelector('#status').textContent==='Confirmez le traitement externe avant la recherche.'")
        assert Handler.discovery_languages==['en']
        browser.evaluate("document.querySelector('#processing-acknowledgment').checked=true")
        untranslated=browser.evaluate("%s.filter(x=>window.WhatNextI18n.ui(x)===x)"%json.dumps(fixed_workspace_messages,ensure_ascii=False))
        assert set(untranslated) <= {'Source','Active'}, untranslated
        assert browser.evaluate("document.querySelector('#intelligence-field').getAttribute('aria-label').startsWith('Le champ d’intelligence') && document.querySelector('footer a').textContent === 'Informations légales'")
        assert Handler.discovery_languages == ['en']
        assert browser.evaluate("document.querySelector('#project-text').value === 'A synthetic clinic requires scheduling support.'")
        assert browser.evaluate("document.querySelector('#recommendations').textContent.includes('Résultats de la recherche')")
        assert browser.evaluate("document.querySelector('#recommendations').textContent.includes('Donner un avis facultatif') && document.querySelector('#recommendations').textContent.includes('Évaluer cette recherche (facultatif)')")
        browser.evaluate("document.querySelector('#recommendations details').open=true")
        assert browser.evaluate("document.querySelector('#recommendations blockquote').textContent === 'Publication date: not verified.'")
        browser.evaluate("[...document.querySelectorAll('#recommendations select')].find(x=>[...x.options].some(o=>o.value==='insufficient_evidence')).value='insufficient_evidence'; [...document.querySelectorAll('#recommendations button')].find(x=>x.textContent==='Envoyer l’avis').click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#recommendations').textContent.includes('Merci. Votre avis a été enregistré.')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#recommendations').textContent.includes('Merci. Votre avis a été enregistré.')")
        browser.evaluate("document.querySelector('#discover').click()")
        for _ in range(60):
            if len(Handler.discovery_languages)>=2 and browser.evaluate("document.querySelector('#discovery-activity').hidden"):break
            time.sleep(.1)
        assert Handler.discovery_languages == ['en','fr']
        browser.evaluate("document.querySelector('#recommendations details').open=true")
        assert browser.evaluate("document.querySelector('#recommendations blockquote').textContent === 'Publication date: not verified.'")
        Handler.repository_failure=True
        browser.evaluate("document.querySelector('#read-github').click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#status').textContent === 'Impossible de lire le dépôt public.'"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#status').textContent === 'Impossible de lire le dépôt public.'")
        Handler.repository_failure=False
        browser.evaluate("document.querySelector('#read-github').click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#status').textContent.startsWith('Le contenu du dépôt public')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#status').textContent.startsWith('Le contenu du dépôt public')")
        browser.evaluate("document.querySelector('#project-text').value='SYNTHETIC_UNAVAILABLE clinic scheduling project.'; document.querySelector('#project-text').dispatchEvent(new Event('input')); document.querySelector('#discover').click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#status').textContent.startsWith('La recherche est indisponible.')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#status').textContent.startsWith('La recherche est indisponible.')")
        browser.evaluate("const transfer=new DataTransfer(); transfer.items.add(new File(['fixture'], 'fixture.csv', {type:'text/csv'})); document.querySelector('#project-file').files=transfer.files; document.querySelector('#project-file').dispatchEvent(new Event('change'))")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#status').textContent === 'Choisissez un fichier PDF ou TXT.'"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#status').textContent === 'Choisissez un fichier PDF ou TXT.'")
        browser.evaluate("document.querySelector('#project-text').value='A synthetic clinic requires scheduling support.'; document.querySelector('#project-text').dispatchEvent(new Event('input'))")
        verify_workspace_errors('fr')
        browser.evaluate("window.confirm=()=>true; [...document.querySelectorAll('#account-gate button')].find(x=>x.textContent.startsWith('Télécharger')).click()")
        local_export=downloads/'whatnext-local-workspace.json'
        for _ in range(50):
            if local_export.exists():break
            time.sleep(.1)
        exported=json.loads(local_export.read_text(encoding='utf-8'))
        assert exported['projects'][0]['description']=='A synthetic clinic requires scheduling support.'
        assert browser.evaluate("localStorage.getItem(window.NEXTWISE_WORKSPACE_KEY) === %s"%json.dumps(json.dumps(exported,ensure_ascii=False,separators=(',',':'))))
        browser.evaluate("window.savedGetItem=Storage.prototype.getItem; Storage.prototype.getItem=()=>{throw Error('unavailable')}; [...document.querySelectorAll('#account-gate button')].find(x=>x.textContent.startsWith('Télécharger')).click(); Storage.prototype.getItem=window.savedGetItem")
        assert browser.evaluate("document.querySelector('#account-gate').textContent.includes('Impossible de télécharger')")
        assert browser.evaluate("[...document.querySelectorAll('#account-gate button')].some(x=>x.textContent==='Se déconnecter')")
        browser.evaluate("document.querySelector('#project-text').value='SYNTHETIC_GUARD clinic planning test project.'; document.querySelector('#project-text').dispatchEvent(new Event('input')); document.querySelector('#discover').click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#status').textContent.includes('arrêtée avant')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#status').textContent.includes('arrêtée avant') && document.querySelector('#recommendations').textContent.includes('Synthetic opportunity')")
        browser.evaluate("window.dispatchEvent(new StorageEvent('storage',{key:'nextwise.session.change'}))")
        assert browser.evaluate("document.querySelector('.assistant-layout').hidden")
        browser.call('Page.navigate',{'url':'http://127.0.0.1:%s/admin.html'%server.server_port})
        for _ in range(300):
            if browser.evaluate("document.querySelector('#admin-status')?.textContent === 'Aperçu actualisé.'"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-title').textContent === 'Administration de la bêta'"), (browser.evaluate("fetch('/admin.js').then(r=>r.text()).then(s=>{let syntax;try{new Function(s);syntax='ok'}catch(e){syntax=String(e)};return {title:document.querySelector('#admin-title').textContent,documentTitle:document.title,status:document.querySelector('#admin-status').textContent,lang:window.NEXTWISE_LANGUAGE,privacy:typeof window.NextwisePrivacy,ready:document.readyState,errors:window.__testErrors,loaded:window.__testScripts,syntax,resources:performance.getEntriesByType('resource').map(e=>({name:e.name,status:e.responseStatus,size:e.encodedBodySize})),scripts:[...document.scripts].map(x=>x.src)}})"),browser.network_failures)
        assert browser.evaluate("['Contrôles et capacité','Accès et utilisation','Données de coût enregistrées','Relevés de facturation des fournisseurs','Avis facultatifs','Examen des dossiers','Dossiers d’évolution','Export des données du compte','Suppression des données applicatives du compte','Conservation des avis','Historique administratif'].every(s=>[...document.querySelectorAll('#admin-overview h2')].some(h=>h.textContent===s))")
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes('0 réponses / 1 admissibles ; 1 manquantes')")
        browser.evaluate("document.querySelector('#admin-overview input[type=month]').value='2026-01'; [...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent==='Charger le relevé').click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#admin-overview').textContent.includes('Aucun relevé enregistré.')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes('Jetons d’entrée en cache déclarés') && document.querySelector('#admin-overview').textContent.includes('Inconnu') && document.querySelector('#admin-overview').textContent.includes('Appels autorisés sans réponse enregistrée')")
        browser.evaluate("[...document.querySelectorAll('#admin-overview input')].find(x=>x.max==='1000000000000').value='125000'; [...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent==='Enregistrer le relevé').click()")
        for _ in range(50):
            if Handler.billing_request is not None:break
            time.sleep(.1)
        assert Handler.billing_request=={'provider':'openai','month':'2026-01','expected':0,'total_microusd':125000,'source':'invoice'}
        browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent==='Charger les utilisateurs').click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#admin-overview').textContent.includes('%s')"%USER):break
            time.sleep(.1)
        assert browser.evaluate("[...document.querySelectorAll('#admin-overview button')].some(x=>x.textContent==='Suspendre')")
        browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent==='Charger les dossiers' && x.onclick).click()")
        for _ in range(50):
            if browser.evaluate("[...document.querySelectorAll('#admin-overview button')].some(x=>x.textContent==='Charger les observations liées')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes('Ce signal appelle un examen') && document.querySelector('#admin-overview').textContent.includes('date de publication de la source absente')")
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes('signal structuré « problème de coût »') && document.querySelector('#admin-overview').textContent.includes('ce n’est pas un défaut confirmé')")
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes('faible faisabilité') && document.querySelector('#admin-overview').textContent.includes('évalué la faisabilité de la recherche à 1 ou 2 sur 5')")
        browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent==='Charger les observations liées').click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#admin-overview').textContent.includes('Signaux structurés uniquement')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes('Signaux structurés uniquement') && document.querySelector('#admin-overview').textContent.includes('preuves insuffisantes')")
        # Two controls share the label; select the evolution section's final load button.
        browser.evaluate("[...document.querySelectorAll('#admin-overview button')].filter(x=>x.textContent==='Charger les dossiers').at(-1).click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#admin-overview').textContent.includes('Synthetic finding')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes('Composant concerné: Unknown') && document.querySelector('#admin-overview').textContent.includes('problème de coût · en cours d’examen') && document.querySelector('#admin-overview').textContent.includes('État: brouillon')")
        browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent==='Modifier le brouillon').click()")
        assert browser.evaluate("[...document.querySelectorAll('#admin-overview textarea')].some(x=>x.value==='Synthetic finding')")
        assert browser.evaluate("[...document.querySelectorAll('#admin-overview button')].some(x=>x.textContent==='Enregistrer le brouillon')")
        browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent.startsWith('Charger l') && x.textContent.includes('historique')).click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#admin-overview').textContent.includes('discovery_shutdown')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes('Recherche arrêtée (discovery_shutdown)')")
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes(new Date('2026-01-01T00:00:00Z').toLocaleString('fr',{dateStyle:'long',timeStyle:'short'}))")
        browser.evaluate("[...document.querySelectorAll('#admin-overview input')].find(x=>x.maxLength===36).value='%s'"%USER)
        browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent==='Charger une page JSON').click()")
        for _ in range(50):
            if browser.evaluate("!!document.querySelector('#admin-overview pre')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-overview pre').textContent.includes('admitted')")
        browser.evaluate("[...document.querySelectorAll('#admin-overview input')].filter(x=>x.maxLength===36).at(-1).value='%s'; window.confirm=()=>true; [...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent==='Supprimer les données applicatives du compte').click()"%USER)
        for _ in range(50):
            if browser.evaluate("document.querySelector('#admin-status').textContent.includes('Une exécution est encore active')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-status').textContent.includes('Une exécution est encore active')")
        browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent.startsWith('Vérifier la préparation')).click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#admin-status').textContent.includes('La période de quota')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-status').textContent.includes('La période de quota')")
        browser.evaluate("window.confirm=()=>true; [...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent==='Supprimer un lot d’avis de plus de 90 jours').click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#admin-status').textContent === 'Avis expirés supprimés : 3'"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-status').textContent === 'Avis expirés supprimés : 3'")
        assert browser.evaluate("[...document.querySelectorAll('#admin-overview button')].some(x=>x.textContent.startsWith('T') && x.textContent.endsWith('le JSON'))")
        browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent.startsWith('T') && x.textContent.endsWith('le JSON')).click()")
        downloaded=downloads/'whatnext-account-export.json'
        for _ in range(50):
            try:
                downloaded_content=json.loads(downloaded.read_text(encoding='utf-8'));break
            except (OSError,ValueError):pass
            time.sleep(.1)
        else: raise AssertionError('Account export download did not complete')
        assert downloaded_content == {
            'user_id':USER,'kind':'account','records':[{'user_id':USER,'status':'admitted'}],'next':None}
        verify_admin_mutation_errors('fr')
        verify_admin_errors('fr')
        verify_admin_statuses('fr')
        verify_privacy_text('fr')
        verify_export_request('fr')
        browser.evaluate("document.querySelector('#language-select').value='en'; document.querySelector('#language-select').dispatchEvent(new Event('change'))")
        for _ in range(100):
            try:
                if browser.evaluate("document.documentElement.lang === 'en' && document.querySelector('#admin-status')?.textContent === 'Overview updated.'"):break
            except RuntimeError:pass
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-title').textContent === 'Beta administration' && document.querySelector('#admin-return').textContent === 'Return to application'")
        assert browser.evaluate("['Controls and capacity','Access and usage','Recorded cost data','Provider billing observations','Optional feedback','Investigation review','Evolution records','Account data export','Account application data erasure','Feedback retention','Administrative audit'].every(s=>[...document.querySelectorAll('#admin-overview h2')].some(h=>h.textContent===s))")
        browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent==='Load cases').click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#admin-overview').textContent.includes('structured signal cost_concern')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes('structured signal cost_concern') && document.querySelector('#admin-overview').textContent.includes('not a confirmed defect')")
        browser.evaluate("[...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent==='Load audit history').click()")
        for _ in range(50):
            if browser.evaluate("document.querySelector('#admin-overview').textContent.includes('discovery_shutdown')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes('Discovery stopped (discovery_shutdown)')")
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes(new Date('2026-01-01T00:00:00Z').toLocaleString('en',{dateStyle:'long',timeStyle:'short'}))")
        verify_admin_mutation_errors('en')
        verify_admin_errors('en')
        verify_admin_statuses('en')
        verify_privacy_text('en')
        verify_export_request('en')
        browser.call('Page.navigate',{'url':'http://127.0.0.1:%s/'%server.server_port})
        for _ in range(100):
            if browser.evaluate("document.querySelector('#discover')?.onclick && document.documentElement.lang==='en'"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('footer a').textContent === 'Legal information'")
        assert browser.evaluate("%s.every(x=>window.WhatNextI18n.ui(x)===x)"%json.dumps(fixed_workspace_messages,ensure_ascii=False))
        assert browser.evaluate("document.querySelector('#discover').textContent==='Discover AI opportunities' && document.querySelector('#project-text').value.includes('SYNTHETIC_GUARD') && document.querySelector('#recommendations').textContent.includes('Share optional feedback')")
        browser.evaluate("document.querySelector('#processing-acknowledgment').checked=true")
        verify_workspace_errors('en')
        browser.evaluate("document.querySelector('#recommendations details.lens-details').open=true")
        assert browser.evaluate("document.querySelector('#recommendations blockquote').textContent === 'Publication date: not verified.'")
        browser.evaluate("document.querySelector('footer a').click()")
        for _ in range(100):
            if browser.evaluate("document.querySelector('#legal-status')?.textContent.includes('not available')"):break
            time.sleep(.1)
        assert browser.evaluate("document.documentElement.lang==='en' && document.querySelector('#legal-heading').textContent==='Legal information' && document.querySelector('label[for=legal-language]').textContent==='Language'")
        browser.evaluate("document.querySelector('#legal-language').value='fr'; document.querySelector('#legal-language').dispatchEvent(new Event('change'))")
        assert browser.evaluate("document.documentElement.lang==='fr' && document.querySelector('#legal-heading').textContent==='Informations légales' && document.querySelector('label[for=legal-language]').textContent==='Langue' && document.querySelector('#legal-status').textContent.includes('pas encore disponibles')")
        Handler.legal_available=True
        browser.call('Page.reload',{'ignoreCache':True})
        for _ in range(100):
            if browser.evaluate("document.querySelector('#legal-content')?.textContent.includes('fr privacy')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#legal-content').textContent.includes('Politique de confidentialité') && document.querySelector('#legal-content').textContent.includes('fr privacy <b>literal</b>') && !document.querySelector('#legal-content b')")
        browser.evaluate("document.querySelector('#legal-language').value='en'; document.querySelector('#legal-language').dispatchEvent(new Event('change'))")
        assert browser.evaluate("document.querySelector('#legal-content').textContent.includes('Privacy policy') && document.querySelector('#legal-content').textContent.includes('en privacy <b>literal</b>') && !document.querySelector('#legal-content b')")
        Handler.admitted=False
        before_demo=len(Handler.discovery_languages)
        browser.call('Page.navigate',{'url':'http://127.0.0.1:%s/'%server.server_port})
        for _ in range(100):
            if browser.evaluate("[...document.querySelectorAll('#account-gate button')].some(x=>x.textContent==='Explore demo')"):break
            time.sleep(.1)
        browser.evaluate("[...document.querySelectorAll('#account-gate button')].find(x=>x.textContent==='Explore demo').click()")
        assert browser.evaluate("document.querySelector('#account-gate').textContent.includes('Synthetic demonstration') && document.querySelector('#account-gate').textContent.includes('no source evidence')")
        browser.evaluate("document.querySelector('#language-select').value='fr'; document.querySelector('#language-select').dispatchEvent(new Event('change'))")
        for _ in range(100):
            try:
                if browser.evaluate("document.documentElement.lang==='fr' && [...document.querySelectorAll('#account-gate button')].some(x=>x.textContent==='Explorer la démo')"):break
            except RuntimeError:pass
            time.sleep(.1)
        browser.evaluate("[...document.querySelectorAll('#account-gate button')].find(x=>x.textContent==='Explorer la démo').click()")
        assert browser.evaluate("document.querySelector('#account-gate').textContent.includes('Démonstration fictive') && document.querySelector('#account-gate').textContent.includes('aucune source') && document.title.includes('Intelligence pour')")
        assert len(Handler.discovery_languages)==before_demo
        for language in ('fr','en'):
            Handler.admitted=True
            for state in ('waiting','suspended'):
                Handler.admission_status=state
                browser.evaluate("localStorage.setItem('nextwise.language',%s); location.reload()"%json.dumps(language))
                phrase=({'fr':'Vous êtes sur la liste d’attente.','en':'You are on the beta waiting list.'}[language] if state=='waiting'
                        else {'fr':'Ce compte n’a pas actuellement accès à la bêta.','en':'This account does not currently have beta access.'}[language])
                for _ in range(100):
                    try:
                        if browser.evaluate("document.querySelector('#account-gate').textContent.includes(%s)"%json.dumps(phrase,ensure_ascii=False)):break
                    except RuntimeError:pass
                    time.sleep(.1)
                else: raise AssertionError((language,state,'admission message missing'))
                assert browser.evaluate("document.querySelector('.assistant-layout').hidden")
            Handler.admitted=False
            browser.call('Page.reload',{'ignoreCache':True})
            join={'fr':'Rejoindre la bêta / Se connecter','en':'Join the beta / Sign in'}[language]
            for _ in range(100):
                if browser.evaluate("[...document.querySelectorAll('#account-gate button')].some(x=>x.textContent===%s)"%json.dumps(join,ensure_ascii=False)):break
                time.sleep(.1)
            browser.evaluate("[...document.querySelectorAll('#account-gate button')].find(x=>x.textContent===%s).click()"%json.dumps(join,ensure_ascii=False))
            sign_in_error={'fr':'La connexion est indisponible. Réessayez plus tard.','en':'Sign-in is unavailable. Please try again later.'}[language]
            for _ in range(50):
                if browser.evaluate("document.querySelector('#account-gate').textContent.includes(%s)"%json.dumps(sign_in_error,ensure_ascii=False)):break
                time.sleep(.1)
            else: raise AssertionError((language,'sign-in error missing'))
        assert len(Handler.discovery_languages)==before_demo
        Handler.admitted=True;Handler.admission_status='admitted'
        # A real account change in the same browser profile must load the
        # second account's storage, and switching back must restore the first.
        other_user='22222222-2222-4222-8222-222222222222'
        browser.evaluate("localStorage.removeItem('nextwise.online.workspace.v2');localStorage.removeItem('nextwise.online.project.v1');let x=JSON.parse(localStorage.getItem('nextwise.online.workspace.v2.user.%s'));x.projects[0].description='PRIVATE_ACCOUNT_A_FIXTURE';localStorage.setItem('nextwise.online.workspace.v2.user.%s',JSON.stringify(x));localStorage.removeItem('nextwise.online.workspace.v2.user.%s')"%(USER,USER,other_user))
        Handler.user=other_user
        browser.evaluate("location.reload()")
        for _ in range(100):
            try:
                if browser.evaluate("window.NEXTWISE_WORKSPACE_KEY==='nextwise.online.workspace.v2.user.%s' && document.querySelector('#discover')?.onclick != null"%other_user):break
            except RuntimeError:pass
            time.sleep(.1)
        else: raise AssertionError('second account workspace not opened')
        assert browser.evaluate("!document.body.textContent.includes('PRIVATE_ACCOUNT_A_FIXTURE') && document.querySelector('#project-text').value!== 'PRIVATE_ACCOUNT_A_FIXTURE'")
        browser.evaluate("document.querySelector('#project-text').value='PRIVATE_ACCOUNT_B_FIXTURE';document.querySelector('#project-text').dispatchEvent(new Event('input'))")
        Handler.user=USER
        browser.evaluate("location.reload()")
        for _ in range(100):
            try:
                if browser.evaluate("window.NEXTWISE_WORKSPACE_KEY==='nextwise.online.workspace.v2.user.%s' && document.querySelector('#project-text').value==='PRIVATE_ACCOUNT_A_FIXTURE'"%USER):break
            except RuntimeError:pass
            time.sleep(.1)
        else: raise AssertionError('first account workspace not restored')
        assert browser.evaluate("!document.body.textContent.includes('PRIVATE_ACCOUNT_B_FIXTURE') && JSON.parse(localStorage.getItem('nextwise.online.workspace.v2.user.%s')).projects[0].description==='PRIVATE_ACCOUNT_B_FIXTURE'"%other_user)
        assert len(Handler.discovery_languages)==before_demo
        legacy={'project':'A synthetic historical scheduling project.',
                'choices':{'A synthetic historical scheduling project.\nhttps://example.com/no-title':'remember'},
                'history':[{'innovation':'Publication date: not verified.','source_url':'https://example.com/legacy','decision':'dismiss'},
                           {'source_url':'https://example.com/unassigned-no-title','decision':'explore'},
                           {'innovation':'Previously reviewed opportunity','source_url':'https://example.com/user-title','decision':'seen'}]}
        for language in ('en','fr'):
            browser.evaluate("localStorage.removeItem('nextwise.online.workspace.v2.user.%s');localStorage.removeItem('nextwise.online.workspace.v2');localStorage.setItem('nextwise.online.project.v1',%s);localStorage.setItem('nextwise.language',%s);location.reload()"%(USER,json.dumps(json.dumps(legacy)),json.dumps(language)))
            import_label={'en':'Import earlier workspace','fr':'Importer l’espace antérieur'}[language]
            for _ in range(100):
                try:
                    if browser.evaluate("[...document.querySelectorAll('#account-gate button')].some(x=>x.textContent===%s)"%json.dumps(import_label,ensure_ascii=False)):break
                except RuntimeError:pass
                time.sleep(.1)
            else: raise AssertionError((language,'legacy import missing'))
            browser.evaluate("[...document.querySelectorAll('#account-gate button')].find(x=>x.textContent===%s).click()"%json.dumps(import_label,ensure_ascii=False))
            for _ in range(100):
                if browser.evaluate("document.querySelector('#workspace-content').textContent.includes('Publication date: not verified.')"):break
                time.sleep(.1)
            else: raise AssertionError((language,'legacy text missing'))
            expected='Publication date: not verified. — '+('écartée' if language=='fr' else 'dismiss')
            assert browser.evaluate("document.querySelector('#workspace-content').textContent.includes(%s)"%json.dumps(expected,ensure_ascii=False))
            assert browser.evaluate("document.querySelector('#workspace-content').textContent.includes(%s)"%json.dumps('Piste examinée précédemment' if language=='fr' else 'Previously reviewed opportunity',ensure_ascii=False))
            assert browser.evaluate("document.querySelector('#workspace-content').textContent.includes('Previously reviewed opportunity — ')")
            expected_fallback=('Piste examinée précédemment — en cours d’exploration' if language=='fr'
                               else 'Previously reviewed opportunity — explore')
            assert browser.evaluate("document.querySelector('#workspace-content').textContent.includes(%s)"%json.dumps(expected_fallback,ensure_ascii=False))
            assert browser.evaluate("!!localStorage.getItem('nextwise.online.project.v1')")
        assert len(Handler.discovery_languages)==before_demo
        print('PASS: packaged browser admission, activity, mobile width, French workspace and administration, account change')
        print('SCREENSHOT',shot)
    finally:
        release.set();process.terminate()
        try: process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill();process.wait(timeout=10)
        finally:
            server.shutdown();server.server_close();worker.join(timeout=3)
