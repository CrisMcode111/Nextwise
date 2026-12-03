"""Offline Chrome verification of packaged account gate and pending artwork."""
import base64
import json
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

USER='11111111-1111-4111-8111-111111111111'
release=threading.Event()
with tempfile.TemporaryDirectory(prefix='whatnext-browser-',ignore_cleanup_errors=True) as temp:
    bundle=Path(temp)/'bundle';build(bundle)
    fixed_workspace_messages=sorted(set(re.findall(r"tr\('([^']*)'\)",(bundle/'public/demo.js').read_text(encoding='utf-8'))))
    class Handler(SimpleHTTPRequestHandler):
        billing_request=None
        discovery_languages=[]
        repository_failure=False
        legal_available=False
        admitted=True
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
                if self.admitted:value={'user_id':USER,'status':'admitted'}
                else:code=401;value={'message':'Authentication is unavailable.'}
            elif self.path=='/api/feedback': value={'accepted':True}
            elif self.path=='/api/admin/overview': value={'settings':{'discovery_enabled':False},'usage':{},
                'users':{},'feedback':{'feasibility':{'responses':0,'eligible':1,'missing':1}},'open_investigations':0}
            elif self.path=='/api/admin/users-page': value={'users':[{'user_id':USER,'status':'admitted'}],'next':None}
            elif self.path=='/api/admin/cases-page': value={'cases':[{'id':USER,'investigator':'evidence','trigger':'missing_source_date','observation':'A returned recommendation had no usable search-provider publication date. This is a review signal, not proof of a defect or of the development date.','engine_version':'v1','feedback_count':0,'status':'open','version':1,'human_validated':False},
                {'id':USER,'investigator':'relevance','trigger':'cost_concern','observation':'A user submitted the structured signal cost_concern. Review is required; this is not a confirmed defect.','engine_version':'v1','feedback_count':1,'status':'under_review','version':1,'human_validated':False},
                {'id':USER,'investigator':'relevance','trigger':'low_feasibility','observation':'A user rated discovery feasibility 1 or 2 out of 5. Review is required; this is not a confirmed defect.','engine_version':'v1','feedback_count':1,'status':'open','version':1,'human_validated':False}]}
            elif self.path=='/api/admin/case-observations': value={'observations':[{'id':USER,'discovery_id':USER,'recommendation_id':None,'event_type':'reason','evaluation':'insufficient_evidence','engine_version':'v1','created_at':'2026-01-01T00:00:00Z'}],'next':None}
            elif self.path=='/api/admin/account-export': value={'user_id':USER,'kind':'account','records':[{'user_id':USER,'status':'admitted'}],'next':None}
            elif self.path=='/api/admin/expire-feedback': value={'removed':3}
            elif self.path=='/api/admin/erase-account': value={'status':'pending_execution','removed':0}
            elif self.path=='/api/admin/prepare-auth-deletion': value={'status':'quota_period_active'}
            elif self.path=='/api/admin/billing-get': value={'observation':None,'history':[],'quota_month_discoveries':1,'quota_month_authorized_model_calls':2,'quota_month_authorized_searches':1,'quota_month_uncertain':1,'quota_month_model_usage':{'responses_recorded':1,'input_tokens_reported':120,'output_tokens_reported':40,'cached_input_tokens_reported':None,'missing_input_reports':0,'missing_output_reports':0,'missing_cached_reports':1}}
            elif self.path=='/api/admin/billing-record': Handler.billing_request=json.loads(body);value={'recorded':True}
            elif self.path=='/api/github':
                if Handler.repository_failure: code=400;value={'message':'The public repository could not be read.'}
                else: value={'text':'A synthetic public clinic scheduling repository.',
                             'notice':'Public repository content is untrusted; review and edit before discovery.'}
            elif self.path=='/api/admin/audit-page': value={'audit':[{'id':USER,'actor_id':USER,'target_user_id':None,'action':'test_event','created_at':'2026-01-01T00:00:00Z','details':{}}],'next':None}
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
        browser.call('Page.enable');browser.call('Runtime.enable')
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
        browser.evaluate("document.querySelector('#language-select').value='fr'; document.querySelector('#language-select').dispatchEvent(new Event('change'))")
        for _ in range(100):
            try:
                if browser.evaluate("document.documentElement.lang === 'fr' && document.querySelector('#discover')?.onclick != null"):break
            except RuntimeError:
                pass  # The execution context can be replaced during reload.
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#discover').textContent === 'Découvrir des pistes IA'")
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
        for _ in range(100):
            if browser.evaluate("document.querySelector('#admin-status')?.textContent === 'Aperçu actualisé.'"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-title').textContent === 'Administration de la bêta'")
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
            if browser.evaluate("document.querySelector('#admin-overview').textContent.includes('test_event')"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('#admin-overview').textContent.includes('test_event')")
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
        browser.evaluate("window.confirm=()=>true; [...document.querySelectorAll('#admin-overview button')].find(x=>x.textContent.startsWith('Supprimer un lot')).click()")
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
        browser.call('Page.navigate',{'url':'http://127.0.0.1:%s/'%server.server_port})
        for _ in range(100):
            if browser.evaluate("document.querySelector('#discover')?.onclick && document.documentElement.lang==='en'"):break
            time.sleep(.1)
        assert browser.evaluate("document.querySelector('footer a').textContent === 'Legal information'")
        assert browser.evaluate("%s.every(x=>window.WhatNextI18n.ui(x)===x)"%json.dumps(fixed_workspace_messages,ensure_ascii=False))
        assert browser.evaluate("document.querySelector('#discover').textContent==='Discover AI opportunities' && document.querySelector('#project-text').value.includes('SYNTHETIC_GUARD') && document.querySelector('#recommendations').textContent.includes('Share optional feedback')")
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
        print('PASS: packaged browser admission, activity, mobile width, French workspace and administration, account change')
        print('SCREENSHOT',shot)
    finally:
        release.set();process.terminate()
        try: process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill();process.wait(timeout=10)
        finally:
            server.shutdown();server.server_close();worker.join(timeout=3)
