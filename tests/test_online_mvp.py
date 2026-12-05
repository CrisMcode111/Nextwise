"""Packaged online handler and frontend, with deterministic offline transports."""
import importlib.util
import base64
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from datetime import date, timedelta
from unittest.mock import patch, MagicMock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import build_online_mvp

QUOTE='The synthetic AI scheduling service supports appointment reminders for clinics.'


class OnlineTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict('os.environ', {'NEXTWISE_ISOLATED_DEV_MODE':'1'}, clear=False)
        env.start()
        self.addCleanup(env.stop)

    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='nextwise-online-test-'); cls.addClassCleanup(cls.temp.cleanup)
        cls.path=Path(cls.temp.name)/'bundle';build_online_mvp.build(cls.path)
        spec=importlib.util.spec_from_file_location('online_packaged_api',cls.path/'api/index.py')
        cls.api=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.api)

    def dispatch(self, access='x'*32, path='/api/index', data=None):
        payload=json.dumps(data or {'processing_acknowledged':True,'project':'A small clinic needs help with appointment scheduling.'}).encode()
        class Connection:
            def __init__(self): self.output=bytearray()
            def makefile(self,*a): return io.BytesIO((f'POST {path} HTTP/1.1\r\nHost: example.test\r\nContent-Type: application/json\r\nX-Nextwise-Access: {access}\r\nContent-Length: {len(payload)}\r\n\r\n').encode()+payload)
            def sendall(self,data): self.output.extend(data)
        conn=Connection();self.api.handler(conn,('127.0.0.1',0),SimpleNamespace(server_port=80))
        header,body=bytes(conn.output).split(b'\r\n\r\n',1)
        return int(header.split()[1]),json.loads(body)

    def test_bundle_is_allowlisted_and_contains_no_demo_recommendations(self):
        files={str(p.relative_to(self.path)).replace('\\','/') for p in self.path.rglob('*')
               if p.is_file() and '__pycache__' not in p.parts}
        self.assertEqual(files,build_online_mvp.EXPECTED)
        html=(self.path/'public/index.html').read_text(encoding='utf-8')
        js=(self.path/'public/demo.js').read_text(encoding='utf-8')
        self.assertIn('Discover AI opportunities',html)
        self.assertNotIn('GUIDED_SCENARIO',js)
        self.assertNotIn('data/memory',html+js)

    def test_shared_code_cannot_enable_public_deployment(self):
        with patch.dict('os.environ', {'NEXTWISE_ACCESS_TOKEN':'x'*32,'OPENAI_API_KEY':'test','TAVILY_API_KEY':'test','VERCEL':'1'}), \
             patch.object(self.api.online,'post_json',side_effect=AssertionError('provider call forbidden')):
            code, _ = self.dispatch()
            self.assertEqual(code,503)

    def test_packaged_handler_pipeline_and_frontend(self):
        calls=[]
        def provider(url,token,body,timeout):
            if 'tavily.com' in url:
                calls.append('search');self.assertEqual(body['search_depth'],'basic')
                self.assertIn('start_date',body);self.assertTrue(body['include_published_date'])
                return {'results':[{'url':'https://example.com/source','title':'Synthetic source','content':QUOTE}]}
            calls.append('model')
            self.assertEqual(body['max_output_tokens'],2048)
            schema=body['text']['format']['schema']
            if schema is self.api.online.PLAN:
                value={'understanding':'Clinic needs better appointment scheduling.','clarifications':[],
                       'queries':['recent AI appointment scheduling for clinics']}
            else:
                value={'recommendations':[{'innovation':'Synthetic scheduling innovation','project_area':'Bookings',
                'improvement':'Review appointment reminders','relevance':'Could support clinic booking',
                'feasibility':'Unknown','cost':'Unknown','effort':'Unknown','uncertainty':'Not tested',
                'next_action':'Review an example','source_id':'1','source_quote':QUOTE,
                'novelty':'A synthetic new release','application':'Compare reminders','comparison':'Directly addresses scheduling',
                'classification':'concrete_ai_development','novelty_status':'novelty_unverified'}]}
            return {'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps(value)}]}]}
        with patch.dict('os.environ',{'NEXTWISE_ACCESS_TOKEN':'x'*32,'OPENAI_API_KEY':'test','TAVILY_API_KEY':'test'}), \
             patch.object(self.api.online,'post_json',side_effect=provider):
            code,result=self.dispatch()
            self.assertEqual(code,200);self.assertEqual(calls,['model','search','model'])
            self.assertEqual(result['recommendations'][0]['source_quote'],QUOTE)
            self.assertIsNone(result['recommendations'][0]['publication_date'])
            code,_=self.dispatch('incorrect');self.assertEqual(code,403);self.assertEqual(len(calls),3)
        payload=json.dumps({'script':str(self.path/'public/demo.js'),'result':result})
        subprocess.run(['node',str(ROOT/'tests/online_mvp_ui.cjs')],input=payload,text=True,check=True,timeout=10)

    def test_transversal_planning_and_simulated_project_areas(self):
        online=self.api.online
        for project,area in [('A software team wants more reliable automated code review.', 'Technical architecture'),
                             ('A small retailer wants to reach and retain more customers.', 'Customer acquisition'),
                             ('A clinic wants to reduce manual appointment administration.', 'Operations')]:
            with self.subTest(area=area):
                prompts=[]
                def model(prompt,schema,timeout):
                    prompts.append(prompt)
                    if schema is online.PLAN:
                        return {'understanding':project,'clarifications':[],'queries':['named synthetic AI tool for project']}
                    item={k:'Unknown' for k in online.ITEM['properties']}
                    item.update(innovation='Synthetic AI tool',project_area=area,classification='concrete_ai_development',
                                novelty_status='novelty_unverified',source_id='1',source_quote=QUOTE)
                    return {'recommendations':[item]}
                result=online.discover(project,model=model,search=lambda q,t:{'results':[{'url':'https://example.com/source','content':QUOTE}]})
                self.assertEqual(result['recommendations'][0]['project_area'],area)
                for phrase in ('strategic, commercial, operational and technical','not generic business advice','Do not put private project details'):
                    self.assertIn(phrase,prompts[0])
                self.assertEqual(len(prompts),2)

    def test_language_prompt_preserves_evidence_contract(self):
        online=self.api.online
        for language in ('en','fr'):
            prompts=[]
            def model(prompt,schema,timeout):
                prompts.append(prompt)
                if schema is online.PLAN:
                    return {'understanding':'Synthetic project','clarifications':[],'queries':['named synthetic AI tool for project']}
                item={k:'Unknown' for k in online.ITEM['properties']}
                item.update(innovation='Synthetic AI tool',project_area='Operations',classification='concrete_ai_development',
                            novelty_status='novelty_unverified',source_id='1',source_quote=QUOTE)
                return {'recommendations':[item]}
            result=online.discover('A synthetic clinic requires scheduling support.',language=language,model=model,
                                   search=lambda q,t:{'results':[{'url':'https://example.com/a','content':QUOTE}]})
            self.assertEqual(result['recommendations'][0]['source_quote'],QUOTE)
            self.assertIn('in French' if language=='fr' else 'in English',prompts[0])
            self.assertIn('Do not translate source_quote',prompts[1])
            self.assertIn('fournisseur de recherche' if language=='fr' else 'search-provider',result['notice'])

    def test_language_of_empty_discovery_notices(self):
        online=self.api.online
        def model(prompt,schema,timeout):
            if schema is online.PLAN:
                return {'understanding':'Synthetic project','clarifications':[],'queries':['named synthetic AI tool for project']}
            return {'recommendations':[]}
        for language in ('en','fr'):
            for entries,expected in [([], 'Aucune source' if language=='fr' else 'No usable source'),
                                     ([{'url':'https://example.com/a','content':QUOTE}],
                                      'Aucune opportunité' if language=='fr' else 'No supported opportunities')]:
                with self.subTest(language=language,has_source=bool(entries)):
                    result=online.discover('A synthetic clinic requires scheduling support.',language=language,
                                           model=model,search=lambda q,t:{'results':entries})
                    self.assertTrue(result['notice'].startswith(expected))
        with self.assertRaises(ValueError):
            online.discover('A synthetic clinic requires scheduling support.',language='de',model=None,search=None)

    def test_planning_contract_and_sanitized_diagnostics(self):
        online=self.api.online
        valid={'understanding':'Project context','clarifications':[],'queries':['named AI capability for a project']}
        cases=[(None,'plan_type'),({},'plan_fields'),({**valid,'understanding':3},'understanding_type'),
               ({**valid,'understanding':'x'*3001},'understanding_too_long'),
               ({**valid,'clarifications':'secret'},'clarifications_type'),
               ({**valid,'clarifications':['one','two','three']},'clarifications_count'),
               ({**valid,'clarifications':[1]},'clarifications_item_type'),
               ({**valid,'clarifications':[' ']},'clarifications_item_too_short'),
               ({**valid,'clarifications':['x'*301]},'clarifications_item_too_long'),
               ({**valid,'queries':'secret'},'queries_type'),
               ({**valid,'queries':['0123456789']*4},'queries_count'),
               ({**valid,'queries':[1]},'queries_item_type'),
               ({**valid,'queries':['short']},'queries_item_too_short'),
               ({**valid,'queries':['x'*301]},'queries_item_too_long'),
               ({**valid,'queries':[]},'queries_missing')]
        for plan,reason in cases:
            with self.subTest(reason=reason), self.assertRaises(online.ProviderFailure) as caught:
                online.validate_plan(plan)
            self.assertEqual(caught.exception.details,{'reason':reason})
        self.assertEqual(online.validate_plan(valid),valid)
        self.assertEqual(online.validate_plan({**valid,'clarifications':['What is the goal?'],'queries':[]})['queries'],[])
        for project in ('A software project needs better code review.', 'A retail brand needs more customer visibility.'):
            calls=[]
            def model(prompt,schema,timeout):
                calls.append(schema)
                return valid if schema is online.PLAN else {'recommendations':[]}
            online.discover(project,model=model,search=lambda q,t:{'results':[{'url':'https://example.com/a','content':QUOTE}]})
            self.assertEqual(calls,[online.PLAN,online.RANKED])
        logs=io.StringIO();secret='sensitive-plan-marker'
        bad={**valid,'understanding':secret*200}
        with patch.dict('os.environ',{'NEXTWISE_ACCESS_TOKEN':'x'*32,'OPENAI_API_KEY':'key','TAVILY_API_KEY':'key'}), \
             patch.object(online,'openai',return_value=bad),patch('sys.stdout',logs):
            code,_=self.dispatch()
        self.assertEqual(code,503)
        events=[json.loads(line) for line in logs.getvalue().splitlines()]
        self.assertEqual(events[-1]['details'],{'reason':'understanding_too_long'})
        self.assertEqual(events[-1]['stage'],'project_understanding')
        self.assertNotIn(secret,logs.getvalue())
        with patch.dict('os.environ',{'NEXTWISE_ACCESS_TOKEN':'x'*32,'OPENAI_API_KEY':'key','TAVILY_API_KEY':'key'}), \
             patch.object(online,'openai',return_value={**valid,'clarifications':['What is the goal?'],'queries':[]}):
            code,result=self.dispatch()
        self.assertEqual(code,200);self.assertNotIn('completed_at',result)

    def test_bad_evidence_never_becomes_recommendation(self):
        calls=[]
        def model(prompt,schema,timeout):
            calls.append(1)
            if schema is self.api.online.PLAN: return {'understanding':'A clinic','clarifications':[], 'queries':['recent clinic AI scheduling tools']}
            item={k:'invented' for k in self.api.online.ITEM['properties']};item['source_id']='1'
            return {'recommendations':[item]}
        result=self.api.online.discover('A clinic needs better appointment scheduling.',model=model,
            search=lambda q,t:{'results':[{'url':'https://example.com/source','content':QUOTE}]})
        self.assertEqual(result['recommendations'],[]);self.assertEqual(len(calls),2)
        self.assertIn('No supported opportunities',result['notice'])

    def test_novelty_evidence_and_representative_projects(self):
        online=self.api.online
        today=date.today().isoformat()
        recent=f'The research team released the SyntheticNet model on {today} for better indexing.'
        old='A recent article discusses the established SyntheticNet model originally released in 2020.'
        projects=['A culinary intelligence project already generates recipes and needs evidence-backed ingredient analysis.',
                  'A software team already uses code completion and wants more reliable repository review.',
                  'A small museum already catalogs exhibits and wants to improve visitor access.']
        def run(project,quote,status,classification='concrete_ai_development',source_id='1',source_quote=None):
            def model(prompt,schema,timeout):
                if schema is online.PLAN: return {'understanding':'Existing capability and unknowns','clarifications':[], 'queries':['recent named research methods']}
                item={k:'Unknown' for k in online.ITEM['properties']}
                item.update(innovation='SyntheticNet',classification=classification,novelty_status=status,source_id=source_id,
                    source_quote=source_quote or quote,application='Proposed transfer; compare on a small sample',uncertainty='Transfer untested')
                return {'recommendations':[item]}
            return online.discover(project,model=model,search=lambda q,t:{'results':[{'url':'https://example.com/paper','content':quote,'published_date':today}]})['recommendations']
        for project in projects:
            with self.subTest(project=project):
                self.assertEqual(run(project,recent,'recent_development')[0]['novelty_status'],'recent_development')
                self.assertEqual(run(project,old,'recent_development'),[])
                self.assertEqual(run(project,old,'established_opportunity')[0]['novelty_status'],'established_opportunity')
                self.assertEqual(run(project,old,'novelty_unverified')[0]['novelty_status'],'novelty_unverified')
                self.assertEqual(run(project,old,'recent_development',classification='generic_advice'),[])
                self.assertEqual(run(project,old,'invalid'),[])
                self.assertEqual(run(project,old,'established_opportunity',source_id='99'),[])
                self.assertEqual(run(project,old,'established_opportunity',source_quote='A fabricated quotation that does not exist.'),[])

    def test_balanced_source_budget_and_exact_provider_request_size(self):
        online=self.api.online
        project='A software project already uses automated review. '+('Context detail. '*680)
        history=[{'innovation':'old '+str(i),'source_url':'https://example.com/history'+str(i),'decision':'seen'} for i in range(10)]
        prompts=[]; calls=[]
        def model(prompt,schema,timeout):
            calls.append(('model',timeout)); prompts.append(prompt)
            self.assertLessEqual(len(online.encode_body(online.openai_body(prompt,schema))),online.MAX_BODY)
            if schema is online.PLAN: return {'understanding':'Existing software review','clarifications':[], 'queries':['direct AI research direction','cross-domain AI research direction','enabling AI research direction']}
            return {'recommendations':[]}
        def search(query,timeout):
            calls.append(('search',timeout)); n=sum(1 for name,_ in calls if name=='search')
            return {'results':[{'url':f'https://example.com/direction{n}-{i}','content':('evidence '+str(i)+' ')*85} for i in range(5)]}
        online.discover(project,history=history,model=model,search=search)
        self.assertEqual(len(calls),5)
        for direction in (1,2,3): self.assertIn(f'direction{direction}-0',prompts[1])
        self.assertIn(project,prompts[1]);self.assertIn('old 9',prompts[1])
        self.assertGreaterEqual(len(prompts[1]),len(project))
        with self.assertRaises(online.ProviderFailure) as caught:
            online.discover('😀'*12000,model=lambda *args:self.fail('Oversized request reached provider'),search=search)
        self.assertEqual(caught.exception.kind,'request_too_large')

    def test_diagnostics_are_correlated_and_do_not_log_private_data(self):
        from urllib.error import HTTPError
        secret='private-project-and-secret'
        logs=io.StringIO()
        error=HTTPError('https://example.test/'+secret,429,secret,{},None)
        with patch.dict('os.environ',{'NEXTWISE_ACCESS_TOKEN':'x'*32,'OPENAI_API_KEY':secret,'TAVILY_API_KEY':secret}), \
             patch.object(self.api.online,'post_json',side_effect=error), patch('sys.stdout',logs):
            code,result=self.dispatch(data={'processing_acknowledged':True,'project':secret*2})
        events=[json.loads(line) for line in logs.getvalue().splitlines()]
        self.assertEqual(code,503)
        self.assertEqual(events[0]['stage'],'project_understanding')
        self.assertEqual(events[0]['http_status'],429)
        self.assertEqual(events[0]['kind'],'provider_http_status')
        self.assertTrue(all(e['request_id']==result['request_id'] for e in events))
        self.assertNotIn(secret,logs.getvalue())

    def test_incomplete_and_invalid_provider_responses(self):
        online=self.api.online
        for response,kind in [({'status':'incomplete'},'incomplete_response'),
                              ({'status':'completed','output':[]},'schema_failure')]:
            with self.assertRaises(online.ProviderFailure) as caught:
                online.openai('fixture',online.PLAN,'secret',12,transport=lambda *args:response)
            self.assertEqual(caught.exception.kind,kind)
        with self.assertRaises(online.ProviderFailure):
            online.discover('A clinic needs better appointment scheduling.',
                model=lambda *args:{'understanding':'Clinic','clarifications':[], 'queries':['recent AI clinic scheduling']},
                search=lambda *args:{'results':'malformed'})

    def test_provider_specific_budgets_and_workflow_deadline(self):
        online=self.api.online
        clock=[0.0]; calls=[]
        def model(prompt,schema,timeout):
            calls.append(('model',timeout))
            if schema is online.PLAN:
                # Reproduce the incident: the first response takes over 12 seconds.
                clock[0]+=13
                return {'understanding':'Clinic','clarifications':[],
                        'queries':['recent clinic AI booking tools','recent clinic AI scheduling tools','recent AI clinic reminders']}
            return {'recommendations':[]}
        def search(query,timeout):
            calls.append(('search',timeout)); clock[0]+=1
            return {'results':[{'url':'https://example.com/source','content':QUOTE}]}
        result=online.discover('A clinic needs better appointment scheduling.',model=model,search=search,now=lambda:clock[0])
        self.assertEqual(result['recommendations'],[])
        self.assertEqual(calls,[('model',45),('search',10),('search',10),('search',10),('model',45)])
        clock[0]=0; calls.clear()
        def late_model(prompt,schema,timeout):
            clock[0]=131
            return {'understanding':'Clinic','clarifications':[], 'queries':['recent AI clinic scheduling']}
        with self.assertRaises(online.ProviderFailure) as caught:
            online.discover('A clinic needs better appointment scheduling.',model=late_model,
                            search=lambda *args:self.fail('Search after deadline'),now=lambda:clock[0])
        self.assertEqual(caught.exception.kind,'timeout')

    def test_response_shape_diagnostics_are_sanitized(self):
        online=self.api.online
        private='secret project content'
        cases=[(private,'top_level_type'),({'status':'completed','output':None},'output_type'),
            ({'status':'completed','output':[None]},'output_item_type'),
            ({'status':'completed','output':[{'type':'message','content':None}]},'content_container_type'),
            ({'status':'completed','output':[{'type':'message','content':[None]}]},'content_item_type'),
            ({'status':'completed','output':[]},'output_text_count'),
            ({'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':None}]}]},'output_text_type'),
            ({'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':private}]}]},'json_decode'),
            ({'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':'[]'}]}]},'parsed_type')]
        for response,reason in cases:
            with self.subTest(reason=reason),self.assertRaises(online.ProviderFailure) as caught:
                online.openai(private,online.PLAN,private,1,transport=lambda *args:response)
            self.assertEqual(caught.exception.details['reason'],reason)
            self.assertNotIn(private,json.dumps(caught.exception.details))
        value={'understanding':'Example','clarifications':[],'queries':[]}
        response={'status':'completed','output':[{'type':'reasoning','summary':[]},
            {'type':'message','content':[{'type':'output_text','text':json.dumps(value)}]}]}
        self.assertEqual(online.openai(private,online.PLAN,private,1,transport=lambda *args:response),value)

    def test_shape_failure_reaches_correlated_handler_log_without_content(self):
        private='private-marker-should-never-be-logged'
        response={'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':private}]}]}
        logs=io.StringIO()
        with patch.dict('os.environ',{'NEXTWISE_ACCESS_TOKEN':'x'*32,'OPENAI_API_KEY':private,'TAVILY_API_KEY':private}), \
             patch.object(self.api.online,'post_json',return_value=response),patch('sys.stdout',logs):
            code,result=self.dispatch(data={'processing_acknowledged':True,'project':private})
        events=[json.loads(line) for line in logs.getvalue().splitlines()]
        self.assertEqual(code,503)
        self.assertEqual(events[0]['details']['reason'],'json_decode')
        self.assertEqual(events[0]['details']['content_types'],['output_text'])
        self.assertEqual(events[0]['details']['output_text_count'],1)
        self.assertTrue(all(e['request_id']==result['request_id'] for e in events))
        self.assertNotIn(private,logs.getvalue())

    def test_local_exception_is_not_mislabeled_as_schema_failure(self):
        logs=io.StringIO()
        with patch.dict('os.environ',{'NEXTWISE_ACCESS_TOKEN':'x'*32,'OPENAI_API_KEY':'test','TAVILY_API_KEY':'test'}), \
             patch.object(self.api.online,'post_json',side_effect=AttributeError('sensitive exception')),patch('sys.stdout',logs):
            code,_=self.dispatch()
        self.assertEqual(code,503)
        self.assertEqual(json.loads(logs.getvalue().splitlines()[0])['kind'],'internal_failure')
        self.assertNotIn('sensitive exception',logs.getvalue())

    def test_packaged_browser_and_function_budget_alignment(self):
        online=self.api.online
        config=json.loads((self.path/'vercel.json').read_text())
        js=(self.path/'public/demo.js').read_text(encoding='utf-8')
        self.assertLess(2*online.OPENAI_TIMEOUT+3*online.TAVILY_TIMEOUT,online.DEADLINE)
        self.assertLess(online.DEADLINE,config['functions']['api/index.py']['maxDuration'])
        self.assertEqual(config['functions']['api/index.py']['maxDuration'],150)
        self.assertIn('155000',js)

    def test_quality_screen_history_and_reported_dates(self):
        online=self.api.online
        project='A museum already uses image recognition and seeks better cataloguing.'
        history=[{'innovation':'Old visual indexing','source_url':'https://example.com/old','decision':'dismiss'}]
        prompts=[]
        def item(kind,source,innovation):
            return {'innovation':innovation,'project_area':'Cataloguing','improvement':'Test incremental indexing',
                'relevance':'May improve cataloguing','feasibility':'Requires evaluation','cost':'Unknown',
                'effort':'Small comparison','uncertainty':'Transfer not demonstrated','next_action':'Compare a small sample',
                'source_id':source,'source_quote':QUOTE,'novelty':'A named research method',
                'application':'Proposed transfer from medical imaging','comparison':'Directly addresses cataloguing',
                'classification':kind,'novelty_status':'novelty_unverified'}
        def model(prompt,schema,timeout):
            prompts.append(prompt)
            if schema is online.PLAN: return {'understanding':'Museum cataloguing','clarifications':[],
                'queries':['recent AI visual indexing methods']}
            return {'recommendations':[item('generic_advice','1','Use AI'),
                item('existing_capability','2','Image recognition'),
                item('concrete_ai_development','3','Synthetic medical model') ]}
        sources=[{'url':'https://example.com/'+str(i),'content':QUOTE,'published_date':'2025-11-17'} for i in range(1,4)]
        result=online.discover(project,history=history,model=model,search=lambda q,t:{'results':sources})
        self.assertEqual([x['innovation'] for x in result['recommendations']],['Synthetic medical model'])
        self.assertEqual(result['recommendations'][0]['publication_date'],'2025-11-17')
        self.assertEqual(result['recommendations'][0]['date_status'],'search_provider_reported')
        self.assertIn('medical imaging',result['recommendations'][0]['application'])
        self.assertIn('Old visual indexing',prompts[0]);self.assertIn('meaningful change',prompts[1])
        self.assertIsNone(online.parse_date('not a date')); self.assertIsNone(online.parse_date('2999-01-01'))
        def dismissed(prompt,schema,timeout):
            if schema is online.PLAN:return {'understanding':'Museum','clarifications':[],'queries':['recent AI visual indexing methods']}
            return {'recommendations':[item('concrete_ai_development','1','Renamed old idea')]}
        result=online.discover(project,history=history,model=dismissed,
            search=lambda q,t:{'results':[{'url':'https://example.com/old','content':QUOTE,'published_date':'invented'}]})
        self.assertEqual(result['recommendations'],[])

    def test_limits_clarification_and_no_automatic_retry(self):
        calls=[]
        def model(prompt,schema,timeout):
            calls.append('model')
            if schema is self.api.online.PLAN:
                return {'understanding':'A clinic','clarifications':[],
                        'queries':['recent clinic AI booking tools','recent clinic AI scheduling tools','recent AI clinic reminders']}
            return {'recommendations':[]}
        def search(query,timeout):
            calls.append('search')
            return {'results':[{'url':'https://example.com/'+str(len(calls)), 'content':QUOTE}]}
        self.api.online.discover('A clinic needs better appointment scheduling.',model=model,search=search)
        self.assertEqual(calls,['model','search','search','search','model'])
        calls.clear()
        result=self.api.online.discover('A clinic needs better appointment scheduling.',
            model=lambda p,s,t:{'understanding':'Unclear','clarifications':['What is the objective?'],'queries':[]},
            search=lambda q,t:self.fail('Clarification must not dispatch search'))
        self.assertEqual(result['clarifications'],['What is the objective?'])
        def fail(query,timeout): calls.append('search');raise OSError('offline')
        with self.assertRaises(OSError):
            self.api.online.discover('A clinic needs better appointment scheduling.',model=model,search=fail)
        self.assertEqual(calls,['model','search'])

    def test_github_is_fixed_host_public_and_reviewable(self):
        module=self.api.github_ingestion
        paths=[]
        def fetch(path):
            paths.append(path)
            if path.endswith('/readme'):
                return {'encoding':'base64','content':base64.b64encode(b'An example public README').decode()}
            return {'private':False,'description':'A synthetic public repository'}
        result=module.extract('https://github.com/example/project',fetch=fetch)
        self.assertIn('example public README',result['text'])
        self.assertEqual(paths,['/repos/example/project','/repos/example/project/readme'])
        for url in ('http://github.com/a/b','https://github.com.evil.test/a/b',
                    'https://github.com/a/b/extra','https://user@github.com/a/b'):
            with self.assertRaises(ValueError):module.repository(url)
        with self.assertRaises(ValueError):
            module.extract('https://github.com/a/b',fetch=lambda p:{'private':True})
        with patch.dict('os.environ',{'NEXTWISE_ACCESS_TOKEN':'x'*32}), patch.object(module,'extract',return_value=result):
            code,returned=self.dispatch(path='/api/github',data={'url':'https://github.com/example/project'})
            self.assertEqual(code,200);self.assertEqual(returned,result)
