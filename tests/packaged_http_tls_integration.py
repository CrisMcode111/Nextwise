"""Disposable PostgreSQL, actual packaged HTTP handler, simulated providers."""
import importlib.util
import concurrent.futures
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import uuid

import httpx
import psycopg
from psycopg import sql

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import build_online_mvp
DSN='host=beta-db dbname=postgres user=postgres sslrootcert=/cert/server.crt application_name=whatnext_http_test'


class PackagedHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.user=str(uuid.uuid4());cls.other=str(uuid.uuid4())
        with psycopg.connect(DSN,sslmode='verify-full',autocommit=True) as conn:
            conn.execute('create role anon; create role authenticated; create role service_role; create schema auth; create table auth.users(id uuid primary key)')
            for path in sorted((ROOT/'supabase/migrations').glob('*.sql')): conn.execute(path.read_text(encoding='utf-8'),prepare=False)
            conn.execute('insert into auth.users(id) values(%s),(%s)',(cls.user,cls.other))
            conn.execute('update whatnext_private.beta_settings set registration_enabled=true, discovery_enabled=true, financial_exposure_accepted=true')
        cls.temp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temp.cleanup)
        bundle=Path(cls.temp.name)/'bundle';build_online_mvp.build(bundle)
        spec=importlib.util.spec_from_file_location('packaged_http_api',bundle/'api/index.py')
        cls.api=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.api)
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),cls.api.handler)
        cls.worker=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.worker.start()
        cls.addClassCleanup(cls.server.server_close);cls.addClassCleanup(cls.server.shutdown)

    def test_complete_packaged_http_workflow(self):
        api=self.api; calls=[]; prompts=[]
        original_verify=api.beta_identity.verified_google_user
        def verify(url,key,token):
            uid=self.user if token=='fixture-user' else self.other
            data={'id':uid,'email_confirmed_at':'2026-01-01T00:00:00Z',
                  'identities':[{'provider':'google','identity_data':{'email_verified':True}}]}
            return original_verify(url,key,token,transport=httpx.MockTransport(
                lambda request:httpx.Response(200 if token in ('fixture-user','fixture-other') else 401,json=data)))
        quote='The synthetic scheduling service supports appointment reminders for clinics. SOURCE_CANARY_8351'
        project_canary='PROJECT_CANARY_5319'
        query_canary='QUERY_CANARY_9462'
        def provider(url,token,body,timeout):
            if 'tavily' in url:
                calls.append('search');return {'results':[{'url':'https://example.com/evidence','content':quote},
                    {'url':'https://example.com/conflict','content':quote,'published_date':'2025-01-01'},
                    {'url':'https://example.com/conflict','content':quote,'published_date':'2025-02-01'}]}
            calls.append('model');prompts.append(body['input']);schema=body['text']['format']['schema']
            if schema is api.online.PLAN:
                if 'SYNTHETIC_PROVIDER_TIMEOUT' in body['input']:
                    raise api.online.ProviderFailure('timeout')
                queries=['recent synthetic scheduling research','AI methods for SYNTHETIC_PRIVATE_ORCHID'] if 'SYNTHETIC_GUARD' in body['input'] else ['recent synthetic scheduling research '+query_canary]
                value={'understanding':'Synthetic project','clarifications':[],'queries':queries}
                if 'SYNTHETIC_STAGE_SHUTDOWN' in body['input']:
                    # The first simulated provider call has begun; shutdown must
                    # stop the next stage without erasing its uncertain usage.
                    with psycopg.connect(DSN,sslmode='verify-full') as conn:
                        conn.execute('update whatnext_private.beta_settings set discovery_enabled=false')
                if 'SYNTHETIC_CLARIFICATION' in body['input'] and 'User clarification, if supplied: null' in body['input']:
                    value={'understanding':'Synthetic project','clarifications':['Which scheduling constraint matters?'],'queries':[]}
            else:
                item={name:'Unknown' for name in api.online.ITEM['properties']}
                item.update(innovation='Synthetic service RECOMMENDATION_CANARY_2840',project_area='Scheduling',classification='concrete_ai_development',
                            novelty_status='novelty_unverified',source_id='1',source_quote=quote)
                value={'recommendations':[{**item,'source_quote':'A fabricated synthetic quotation absent from the source.'},item,item]}
            return {'status':'completed','usage':{'input_tokens':120,'output_tokens':40,'input_tokens_details':{'cached_tokens':20}},
                    'output':[{'type':'message','content':[{'type':'output_text','text':json.dumps(value)}]}]}
        legal={lang:{key:'Synthetic approved '+lang+' '+key for key in ('privacy','terms','beta')} for lang in ('en','fr')}
        env={'NEXTWISE_BETA_AUTH_ENABLED':'1','NEXTWISE_BETA_DISCOVERY_ENABLED':'1','NEXTWISE_AUTH_URL':'https://project.supabase.co',
             'NEXTWISE_AUTH_PUBLISHABLE_KEY':'fixture','NEXTWISE_AUTH_CALLBACK':'https://beta.example/api/auth/callback',
             'NEXTWISE_AUTH_CALLBACK_ALLOWLIST':'https://beta.example/api/auth/callback','NEXTWISE_DATABASE_URL':DSN,
             'NEXTWISE_DIGEST_KEY':'x'*32,'OPENAI_API_KEY':'fixture','TAVILY_API_KEY':'fixture','VERCEL':'1',
             'NEXTWISE_BETA_OWNER_USER_ID':self.user,'NEXTWISE_BETA_LEGAL_APPROVED':'1','NEXTWISE_BETA_LEGAL_CONTENT':json.dumps(legal)}
        def post(route,body,token='fixture-user',origin='https://beta.example'):
            request=Request('http://127.0.0.1:%s/api/index?route=%s' % (self.server.server_port,route),
                data=(json.dumps(body).encode() if body is not None else b''),headers={'Origin':origin,'Sec-Fetch-Site':'same-origin',
                'Content-Type':'application/json','Cookie':'__Host-wn-access='+token},method='POST')
            try:
                with urlopen(request,timeout=10) as response: return response.status,json.load(response)
            except HTTPError as exc: return exc.code,json.load(exc)
        with patch.dict(os.environ,env),patch.object(api.beta_identity,'verified_google_user',side_effect=verify),patch.object(api.online,'post_json',side_effect=provider):
            retention_user=str(uuid.uuid4());retained_discovery=str(uuid.uuid4());uncertain_discovery=str(uuid.uuid4())
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute('insert into auth.users(id) values(%s)',(retention_user,))
                conn.execute("insert into whatnext_private.beta_users(user_id,auth_user_id,status) values(%s,%s,'admitted')",(retention_user,retention_user))
                for discovery,usage in ((retained_discovery,'confirmed'),(uncertain_discovery,'uncertain')):
                    conn.execute("insert into whatnext_private.discoveries(id,user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state,usage_status,created_at,completed_at,confirmed_cost_microusd) values(%s,%s,gen_random_uuid(),decode(repeat('ab',32),'hex'),date '2020-01-05',date '2020-01-01','retention-http','en','completed',%s,clock_timestamp()-interval '100 days',clock_timestamp()-interval '99 days',123)",(discovery,retention_user,usage))
                before=conn.execute("select whatnext_private.admin_billing_observation('openai',date '2020-01-01'),whatnext_private.admin_model_usage_overview() ").fetchone()
            self.assertEqual(post('admin_expire_usage',None,'fixture-other')[0],403)
            self.assertEqual(post('admin_expire_usage',None,origin='https://attacker.example')[0],403)
            self.assertEqual(post('admin_expire_usage',None),(200,{'removed':1}))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                after=conn.execute("select whatnext_private.admin_billing_observation('openai',date '2020-01-01'),whatnext_private.admin_model_usage_overview() ").fetchone()
                self.assertEqual(before,after)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.discoveries where id=%s',(retained_discovery,)).fetchone()[0],0)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.discoveries where id=%s',(uncertain_discovery,)).fetchone()[0],1)
                conn.execute('delete from whatnext_private.discoveries where id=%s',(uncertain_discovery,))
                conn.execute("delete from whatnext_private.retention_monthly_totals where quota_month=date '2020-01-01'")
                conn.execute('delete from whatnext_private.beta_users where user_id=%s',(retention_user,))
                conn.execute('delete from auth.users where id=%s',(retention_user,))
                conn.execute("delete from whatnext_private.http_rate_windows where route='admission'")
            request={'processing_acknowledged':True,'project':'A synthetic clinic requires scheduling support. '+project_canary,'idempotency_key':str(uuid.uuid4())}
            without_ack={key:value for key,value in request.items() if key!='processing_acknowledged'}
            before=len(calls)
            self.assertEqual(post('discover',without_ack)[1]['reason'],'processing_acknowledgment_required')
            self.assertEqual(calls[before:],[])
            captured=io.StringIO()
            with contextlib.redirect_stdout(captured),contextlib.redirect_stderr(captured):
                status,result=post('discover',request)
            self.assertEqual(status,200); self.assertEqual(calls,['model','search','model'])
            with patch.dict(os.environ,{'NEXTWISE_BETA_LEGAL_APPROVED':'0'}):
                self.assertEqual(post('admission',None)[1]['status'],'admitted')
                self.assertEqual(post('admission',None,'fixture-other')[1]['status'],'legal_unavailable')
                with psycopg.connect(DSN,sslmode='verify-full') as conn:
                    self.assertEqual(conn.execute('select count(*) from whatnext_private.beta_users where user_id=%s',(self.other,)).fetchone()[0],0)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                tables=conn.execute("select tablename from pg_catalog.pg_tables where schemaname='whatnext_private'").fetchall()
                retained=''.join(conn.execute(sql.SQL('select coalesce(json_agg(t)::text,\'\') from whatnext_private.{} t').format(sql.Identifier(name))).fetchone()[0] for (name,) in tables)
                for secret in (project_canary,query_canary,'SOURCE_CANARY_8351','RECOMMENDATION_CANARY_2840','fixture-user','fixture-other'):
                    self.assertNotIn(secret,retained);self.assertNotIn(secret,captured.getvalue())
                self.assertEqual(conn.execute('select count(*),sum(input_tokens),sum(output_tokens),sum(cached_input_tokens) from whatnext_private.model_usage_reports').fetchone(),(2,240,80,40))
                self.assertEqual(conn.execute('select usage_status from whatnext_private.discoveries where id=%s',(result['discovery_id'],)).fetchone()[0],'uncertain')
            feedback={'discovery_id':result['discovery_id'],'recommendation_id':result['recommendations'][0]['recommendation_id'],
                      'event_type':'reason','evaluation':'insufficient_evidence','idempotency_key':str(uuid.uuid4())}
            code,first_feedback=post('feedback',feedback);self.assertEqual(code,200)
            self.assertEqual(post('feedback',feedback),(200,first_feedback))
            self.assertEqual(post('feedback',{**feedback,'evaluation':'valuable'})[0],400)
            self.assertEqual(post('feedback',{**feedback,'discovery_id':str(uuid.uuid4()),'idempotency_key':str(uuid.uuid4())})[0],400)
            self.assertEqual(post('feedback',{**feedback,'recommendation_id':str(uuid.uuid4()),'idempotency_key':str(uuid.uuid4())})[0],400)
            self.assertEqual(post('feedback',{**feedback,'comment':'x'*501,'idempotency_key':str(uuid.uuid4())})[0],400)
            positive={**feedback,'evaluation':'valuable','idempotency_key':str(uuid.uuid4())}
            self.assertEqual(post('feedback',positive)[0],200)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select count(*) from whatnext_private.feedback_events where discovery_id=%s',(result['discovery_id'],)).fetchone()[0],2)
                conn.execute("delete from whatnext_private.http_rate_windows where route='admission'")
            code,overview=post('admin_overview',None)
            self.assertEqual(code,200)
            self.assertEqual(overview['usage']['completed'],1)
            self.assertEqual(overview['feedback']['feasibility'],{'eligible':1,'responses':0,'missing':1})
            self.assertEqual(overview['open_investigations'],5)
            self.assertEqual(overview['model_usage']['authorized_model_calls'],2)
            self.assertEqual(overview['model_usage']['responses_recorded'],2)
            self.assertEqual(overview['model_usage']['input_tokens_reported'],240)
            self.assertIsNone(overview['usage']['recorded_confirmed_cost_microusd'])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                month=conn.execute('select to_char(quota_month,\'YYYY-MM\') from whatnext_private.discoveries where id=%s',(result['discovery_id'],)).fetchone()[0]
                conn.execute("update whatnext_private.model_usage_reports set cached_input_tokens=null where stage='planning'")
            code,monthly=post('admin_billing_get',{'provider':'openai','month':month})
            self.assertEqual(code,200)
            self.assertEqual(monthly['quota_month_model_usage'],{'responses_recorded':2,'input_tokens_reported':240,'output_tokens_reported':80,'cached_input_tokens_reported':20,'missing_input_reports':0,'missing_output_reports':0,'missing_cached_reports':1})
            self.assertEqual(monthly['quota_month_authorized_model_calls'],2)
            code,empty=post('admin_billing_get',{'provider':'openai','month':'2000-01'})
            self.assertEqual(code,200);self.assertIsNone(empty['quota_month_model_usage']['input_tokens_reported'])
            self.assertNotIn('quota_month_model_usage',post('admin_billing_get',{'provider':'tavily','month':month})[1])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("update whatnext_private.model_usage_reports set cached_input_tokens=20 where stage='planning'")
                self.assertFalse(conn.execute("select has_function_privilege('authenticated','whatnext_private.admin_billing_observation(text,date)','execute')").fetchone()[0])
                self.assertFalse(conn.execute("select has_function_privilege('service_role','whatnext_private.admin_billing_observation_base(text,date)','execute')").fetchone()[0])
            self.assertEqual(post('admin_overview',None,'fixture-other')[0],403)
            self.assertEqual(post('admin_overview',None,origin='https://attacker.example')[0],403)
            with patch.dict(os.environ,{'NEXTWISE_BETA_OWNER_USER_ID':''}):
                self.assertNotEqual(post('admin_overview',None)[0],200)
            settings=overview['settings']
            limits={key:settings[key] for key in ('version','max_admitted','user_daily','user_monthly','global_daily','global_monthly')}
            self.assertEqual(post('admin_limits',limits,'fixture-other')[0],403)
            self.assertEqual(post('admin_limits',limits,origin='https://attacker.example')[0],403)
            self.assertEqual(post('admin_limits',{**limits,'user_daily':True})[0],401)
            with self.assertRaises(psycopg.IntegrityError):
                with psycopg.connect(DSN,sslmode='verify-full') as conn:
                    conn.execute('select whatnext_private.admin_update_limits(%s,%s,%s,%s,%s,%s,%s)',
                                 (str(uuid.uuid4()),limits['version'],9,1,10,5,50))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select version,max_admitted from whatnext_private.beta_settings').fetchone(),(limits['version'],limits['max_admitted']))
            self.assertEqual(post('admin_limits',{**limits,'max_admitted':6}),(200,{'updated':True}))
            self.assertEqual(post('admin_limits',limits)[0],409)
            next_limits={**limits,'version':limits['version']+1}
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                outcomes=list(pool.map(lambda capacity:post('admin_limits',{**next_limits,'max_admitted':capacity})[0],[7,8]))
            self.assertEqual(sorted(outcomes),[200,409])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute("select count(*) from whatnext_private.admin_audit where actor_id=%s and action='limits_updated'",(self.user,)).fetchone()[0],2)
            self.assertEqual(post('admin_cases',None,'fixture-other')[0],403)
            self.assertEqual(post('admin_cases',None,origin='https://attacker.example')[0],403)
            code,case_data=post('admin_cases',None);self.assertEqual(code,200)
            self.assertEqual(len(case_data['cases']),5)
            self.assertTrue(all(c['status']=='open' and not c['human_validated'] and not c['hypothesis'] for c in case_data['cases']))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select count(*) from whatnext_private.evolution_records').fetchone()[0],0)
            case=next(c for c in case_data['cases'] if c['trigger']=='insufficient_evidence')
            source_case=next(c for c in case_data['cases'] if c['trigger']=='missing_source_date')
            quote_case=next(c for c in case_data['cases'] if c['trigger']=='quotation_validation_failure')
            metadata_case=next(c for c in case_data['cases'] if c['trigger']=='inconsistent_source_metadata')
            repeat_case=next(c for c in case_data['cases'] if c['trigger']=='repeated_recommendation_reference')
            for signal_case in (metadata_case,repeat_case):
                code,page=post('admin_case_observations',{'case_id':signal_case['id'],'after_time':None,'after_user':None})
                self.assertEqual(code,200);self.assertEqual(page['observations'][0]['signal_count'],1)
                self.assertNotIn('example.com',json.dumps(page));self.assertNotIn(quote,json.dumps(page))
                self.assertEqual(signal_case['status'],'open');self.assertFalse(signal_case['human_validated'])
            quote_request={'case_id':quote_case['id'],'after_time':None,'after_user':None}
            code,quote_page=post('admin_case_observations',quote_request);self.assertEqual(code,200)
            self.assertEqual(quote_page['observations'][0]['failure_count'],1)
            self.assertNotIn('fabricated',json.dumps(quote_page));self.assertNotIn(quote,json.dumps(quote_page))
            source_request={'case_id':source_case['id'],'after_time':None,'after_user':None}
            self.assertEqual(post('admin_case_observations',source_request,'fixture-other')[0],403)
            code,source_page=post('admin_case_observations',source_request);self.assertEqual(code,200)
            self.assertEqual(len(source_page['observations']),1)
            self.assertEqual(source_page['observations'][0]['evaluation'],'missing_source_date')
            self.assertNotIn(quote,json.dumps(source_page));self.assertNotIn('example.com',json.dumps(source_page))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                original=result['recommendations'][0]['recommendation_id']
                self.assertEqual(conn.execute('select source_date_available from whatnext_private.recommendation_refs where id=%s',(original,)).fetchone()[0],False)
                duplicate=conn.execute("insert into whatnext_private.recommendation_refs(discovery_id,novelty,quotation_matched) values(%s,'novelty_unverified',true) returning id",(result['discovery_id'],)).fetchone()[0]
                conn.execute('update whatnext_private.recommendation_refs set source_date_available=false where id=%s',(duplicate,))
                self.assertEqual(conn.execute("select count(*) from whatnext_private.investigation_cases where trigger_code='missing_source_date'").fetchone()[0],1)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.case_source_refs where case_id=%s',(source_case['id'],)).fetchone()[0],2)
                conn.execute('delete from whatnext_private.recommendation_refs where id=%s',(duplicate,))
                self.assertEqual(conn.execute('select count(*) from whatnext_private.case_source_refs where case_id=%s',(source_case['id'],)).fetchone()[0],1)
                dated=conn.execute("insert into whatnext_private.recommendation_refs(discovery_id,novelty,quotation_matched) values(%s,'novelty_unverified',true) returning id",(result['discovery_id'],)).fetchone()[0]
                conn.execute('update whatnext_private.recommendation_refs set source_date_available=true where id=%s',(dated,))
                self.assertEqual(conn.execute('select count(*) from whatnext_private.case_source_refs where recommendation_id=%s',(dated,)).fetchone()[0],0)
                conn.execute('delete from whatnext_private.recommendation_refs where id=%s',(dated,))
                self.assertFalse(conn.execute("select has_function_privilege('authenticated','whatnext_private.complete_with_source_metadata(uuid,uuid,uuid,uuid,text[],boolean[])','execute')").fetchone()[0])
                self.assertFalse(conn.execute("select has_function_privilege('service_role','whatnext_private.complete_with_refs(uuid,uuid,uuid,uuid,text[])','execute')").fetchone()[0])
            self.assertEqual(case['status'],'open');self.assertFalse(case['human_validated'])
            evolution={'case_id':case['id'],'record_type':'experiment','finding':'Synthetic generalized finding',
                'component':'ranking','baseline':'v1','candidate':'v2','criteria':'Stable evaluation',
                'outcome':'No regression observed','rollback':'restore v1'}
            self.assertEqual(post('admin_evolution_create',evolution,'fixture-other')[0],403)
            status,created=post('admin_evolution_create',evolution);self.assertEqual(status,200)
            edit={**evolution,'id':created['id'],'version':1,'outcome':'Updated synthetic outcome'}
            self.assertEqual(post('admin_evolution_edit',edit,'fixture-other')[0],403)
            self.assertEqual(post('admin_evolution_edit',edit,origin='https://attacker.example')[0],403)
            self.assertEqual(post('admin_evolution_edit',edit),(200,{'updated':True}))
            self.assertEqual(post('admin_evolution_edit',edit)[0],409)
            related={'id':created['id'],'version':2,'case_ids':[metadata_case['id'],repeat_case['id']]}
            self.assertEqual(post('admin_evolution_related',related,'fixture-other')[0],403)
            self.assertEqual(post('admin_evolution_related',related,origin='https://attacker.example')[0],403)
            self.assertEqual(post('admin_evolution_related',related),(200,{'updated':True}))
            self.assertEqual(post('admin_evolution_related',related)[0],409)
            records_page=post('admin_evolutions_page',{'after_time':None,'after_user':None})[1]['records']
            grouped=next(r for r in records_page if r['id']==created['id'])['related_cases']
            self.assertEqual({r['id'] for r in grouped},{metadata_case['id'],repeat_case['id']})
            self.assertTrue(all(r['engine_version'] for r in grouped))
            decision={'id':created['id'],'version':3,'decision':'approved'}
            self.assertEqual(post('admin_evolution_decide',decision)[0],409)
            review={'id':case['id'],'version':case['version'],'status':'confirmed','hypothesis':'Possible issue',
                    'resolution':'Reviewed synthetic feedback','validated':False}
            self.assertEqual(post('admin_case_review',review)[0],409)
            self.assertEqual(post('admin_case_review',{**review,'validated':True},'fixture-other')[0],403)
            self.assertEqual(post('admin_case_review',{**review,'validated':True},origin='https://attacker.example')[0],403)
            self.assertEqual(post('admin_case_review',{**review,'validated':True}),(200,{'updated':True}))
            self.assertEqual(post('admin_case_review',{**review,'validated':True})[0],409)
            self.assertEqual(post('admin_evolution_decide',decision),(200,{'updated':True}))
            self.assertEqual(post('admin_evolution_decide',decision)[0],409)
            self.assertEqual(post('admin_evolution_edit',{**edit,'version':4})[0],409)
            self.assertEqual(post('admin_evolution_related',{**related,'version':4})[0],409)
            records=post('admin_evolutions',None)[1]['records']
            self.assertEqual(records[0]['experiment_outcome'],'Updated synthetic outcome')
            self.assertEqual(records[0]['approval_state'],'approved')
            self.assertEqual(records[0]['case_id'],case['id'])
            reviewed=next(c for c in post('admin_cases',None)[1]['cases'] if c['id']==case['id'])
            self.assertEqual(reviewed['status'],'confirmed');self.assertTrue(reviewed['human_validated'])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute("select count(*) from whatnext_private.admin_audit where actor_id=%s and action='case_reviewed'",(self.user,)).fetchone()[0],1)
            empty_cursor={'after_time':None,'after_user':None}
            self.assertEqual(post('admin_users_page',empty_cursor,'fixture-other')[0],403)
            self.assertEqual(post('admin_users_page',empty_cursor,origin='https://attacker.example')[0],403)
            self.assertEqual(post('admin_users_page',{'after_time':None,'after_user':self.user})[0],401)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("insert into auth.users(id) select gen_random_uuid() from generate_series(1,205)")
                conn.execute("insert into whatnext_private.beta_users(user_id) select id from auth.users where id not in (select user_id from whatnext_private.beta_users)")
            seen=[];cursor=empty_cursor
            while cursor is not None:
                code,page=post('admin_users_page',cursor);self.assertEqual(code,200)
                self.assertLessEqual(len(page['users']),100)
                seen.extend(item['user_id'] for item in page['users']);cursor=page['next']
            self.assertEqual(len(seen),len(set(seen)))
            self.assertEqual(len(seen),207)
            version=post('admin_overview',None)[1]['settings']['version']
            change={'version':version,'enabled':False}
            self.assertEqual(post('admin_registration',change,'fixture-other')[0],403)
            self.assertEqual(post('admin_registration',change,origin='https://attacker.example')[0],403)
            self.assertEqual(post('admin_registration',change),(200,{'updated':True}))
            self.assertEqual(post('admin_registration',change)[0],409)
            opening={'version':version+1,'enabled':True}
            with patch.dict(os.environ,{'NEXTWISE_BETA_LEGAL_APPROVED':'0'}):
                self.assertEqual(post('admin_registration',opening)[0],403)
            with patch.dict(os.environ,{'NEXTWISE_BETA_LEGAL_APPROVED':'1','NEXTWISE_BETA_LEGAL_CONTENT':''}):
                self.assertEqual(post('admin_registration',opening)[0],403)
            with patch.dict(os.environ,{'NEXTWISE_BETA_LEGAL_APPROVED':'1','NEXTWISE_BETA_LEGAL_CONTENT':json.dumps(legal)}):
                self.assertEqual(post('admin_registration',opening),(200,{'updated':True}))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute("select count(*) from whatnext_private.admin_audit where actor_id=%s and action='registration_changed'",(self.user,)).fetchone()[0],2)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute("select count(*) from whatnext_private.investigation_cases c join whatnext_private.case_feedback_refs r on r.case_id=c.id join whatnext_private.feedback_events f on f.id=r.feedback_id where c.trigger_code=%s and f.discovery_id=%s",('insufficient_evidence',result['discovery_id'])).fetchone()[0],1)
            self.assertEqual(post('feedback',{**feedback,'idempotency_key':str(uuid.uuid4())},'fixture-other')[0],400)
            self.assertEqual(post('discover',request)[0],409)
            self.assertEqual(post('discover',{**request,'project':'A different synthetic project requires scheduling.'})[0],409)
            self.assertEqual(post('discover',{**request,'idempotency_key':str(uuid.uuid4())})[0],429)
            self.assertEqual(post('discover',{**request,'idempotency_key':str(uuid.uuid4())},'invalid-token')[0],503)
            self.assertEqual(calls,['model','search','model'])
            self.assertEqual(post('admin_users',None,'fixture-other')[0],403)
            status,users=post('admin_users',None)
            self.assertEqual(status,200)
            self.assertTrue(any(item['user_id']==self.user and item['status']=='admitted' for item in users['users']))
            change={'user_id':self.user,'expected':'admitted','state':'suspended'}
            self.assertEqual(post('admin_user_state',change,'fixture-other')[0],403)
            self.assertEqual(post('admin_user_state',change,origin='https://attacker.example')[0],403)
            with self.assertRaises(psycopg.IntegrityError):
                with psycopg.connect(DSN,sslmode='verify-full') as conn:
                    conn.execute('select whatnext_private.admin_set_user_state(%s,%s,%s,%s)',
                                 (str(uuid.uuid4()),self.user,'admitted','suspended'))
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                outcomes=list(pool.map(lambda _:post('admin_user_state',change)[0],range(2)))
            self.assertEqual(sorted(outcomes),[200,409])
            self.assertEqual(post('admin_user_state',change)[0],409)
            self.assertEqual(post('discover',{**request,'idempotency_key':str(uuid.uuid4())})[0],403)
            self.assertEqual(post('feedback',{**feedback,'idempotency_key':str(uuid.uuid4())})[0],400)
            self.assertEqual(calls,['model','search','model'])
            self.assertEqual(post('admin_user_state',{'user_id':self.user,'expected':'suspended','state':'waiting'}),(200,{'updated':True}))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select status from whatnext_private.beta_users where user_id=%s',(self.user,)).fetchone()[0],'waiting')
                self.assertEqual(conn.execute("select count(*) from whatnext_private.admin_audit where actor_id=%s and action='user_state_changed'",(self.user,)).fetchone()[0],2)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                # The single integration scenario intentionally spans several
                # review sessions; start a fresh test-only rate window here.
                conn.execute("delete from whatnext_private.http_rate_windows where route='admission'")
                conn.execute("insert into whatnext_private.investigation_cases(investigator,trigger_code,engine_version,observation) select 'evidence','synthetic','test','synthetic' from generate_series(1,205)")
                conn.execute("insert into whatnext_private.evolution_records(case_id,record_type) select %s,'synthetic' from generate_series(1,205)",(case['id'],))
            for route,key in [('admin_cases_page','cases'),('admin_evolutions_page','records')]:
                cursor={'after_time':None,'after_user':None};seen=[]
                self.assertEqual(post(route,cursor,'fixture-other')[0],403)
                self.assertEqual(post(route,cursor,origin='https://attacker.example')[0],403)
                while cursor is not None:
                    code,page=post(route,cursor);self.assertEqual(code,200)
                    self.assertLessEqual(len(page[key]),100)
                    seen.extend(item['id'] for item in page[key]);cursor=page['next']
                expected=210 if key=='cases' else 206
                self.assertEqual(len(seen),expected);self.assertEqual(len(set(seen)),expected)
            cursor={'after_time':None,'after_user':None}
            self.assertEqual(post('admin_audit_page',cursor,'fixture-other')[0],403)
            self.assertEqual(post('admin_audit_page',cursor,origin='https://attacker.example')[0],403)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("insert into whatnext_private.admin_audit(actor_id,action,details) select %s,'test',%s::jsonb from generate_series(1,205)",(self.user,json.dumps({'previous':1,'private':'do not expose'})))
            audits=[]
            while cursor is not None:
                code,page=post('admin_audit_page',cursor);self.assertEqual(code,200)
                self.assertLessEqual(len(page['audit']),100);audits.extend(page['audit']);cursor=page['next']
            self.assertGreaterEqual(len(audits),205)
            self.assertEqual(len(audits),len({item['id'] for item in audits}))
            self.assertTrue(all('private' not in item['details'] for item in audits))
            # Isolate export assertions from the many preceding administration requests.
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("delete from whatnext_private.http_rate_windows where route='admission'")
            request_export={'user_id':self.user,'kind':'discoveries','after_time':None,'after_user':None}
            self.assertEqual(post('admin_account_export',request_export,'fixture-other')[0],403)
            self.assertEqual(post('admin_account_export',request_export,origin='https://attacker.example')[0],403)
            code,exported=post('admin_account_export',request_export);self.assertEqual(code,200)
            self.assertEqual(len(exported['records']),1)
            self.assertNotIn('request_digest',exported['records'][0])
            self.assertEqual(post('admin_account_export',{**request_export,'user_id':self.other})[1]['records'],[])
            # Begin a fresh rate window for the separate synthetic export scenario.
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("delete from whatnext_private.http_rate_windows where route='admission'")
            for kind in ('recommendations','attempts'):
                request_metadata={**request_export,'kind':kind}
                self.assertEqual(post('admin_account_export',request_metadata,'fixture-other')[0],403)
                code,page=post('admin_account_export',request_metadata);self.assertEqual(code,200)
                self.assertEqual(len(page['records']),1)
                self.assertEqual(page['records'][0]['discovery_id'],result['discovery_id'])
                self.assertEqual(post('admin_account_export',{**request_metadata,'user_id':self.other})[1]['records'],[])
                self.assertNotIn('lease_id',page['records'][0])
                if kind=='attempts': self.assertEqual(len(page['records'][0]['model_usage']),2)
            signal_export={**request_export,'kind':'signals'}
            self.assertEqual(post('admin_account_export',signal_export,'fixture-other')[0],403)
            code,page=post('admin_account_export',signal_export);self.assertEqual(code,200)
            self.assertEqual({s['trigger'] for s in page['records'][0]['signals']},
                             {'insufficient_evidence','missing_source_date','quotation_validation_failure',
                              'inconsistent_source_metadata','repeated_recommendation_reference'})
            self.assertNotIn('example.com',json.dumps(page));self.assertNotIn(quote,json.dumps(page))
            self.assertEqual(post('admin_account_export',{**signal_export,'user_id':self.other})[1]['records'],[])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("insert into whatnext_private.admin_audit(actor_id,target_user_id,action,details) values(%s,%s,'synthetic_export',%s::jsonb)",
                             (self.user,self.user,json.dumps({'previous':'waiting','new':'admitted','private':'do not export'})))
            admin_export={**request_export,'kind':'administration'}
            self.assertEqual(post('admin_account_export',admin_export,'fixture-other')[0],403)
            code,page=post('admin_account_export',admin_export);self.assertEqual(code,200)
            audit=next(r for r in page['records'] if r['action']=='synthetic_export')
            self.assertEqual(audit['details'],{'previous':'waiting','new':'admitted'})
            self.assertNotIn('actor_id',audit);self.assertNotIn('do not export',json.dumps(page))
            self.assertEqual(post('admin_account_export',{**admin_export,'user_id':self.other})[1]['records'],[])
            account=post('admin_account_export',{**request_export,'kind':'account'})[1]['records'][0]
            self.assertIn('erasure_requested_at',account);self.assertIn('erasure_completed_at',account)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("insert into whatnext_private.feedback_events(discovery_id,user_id,event_type,evaluation,engine_version,idempotency_key) select %s,%s,'usefulness','3','test',gen_random_uuid() from generate_series(1,205)",(result['discovery_id'],self.user))
            cursor={'after_time':None,'after_user':None};events=[]
            while cursor is not None:
                code,page=post('admin_account_export',{'user_id':self.user,'kind':'feedback',**cursor});self.assertEqual(code,200)
                self.assertLessEqual(len(page['records']),100);events.extend(page['records']);cursor=page['next']
            self.assertEqual(len(events),207);self.assertEqual(len(events),len({e['id'] for e in events}))
            self.assertTrue(all('idempotency_key' not in e for e in events))
            reasons={e['evaluation']:e['current'] for e in events if e['event_type']=='reason'}
            self.assertEqual(reasons,{'insufficient_evidence':False,'valuable':True})
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("insert into whatnext_private.case_feedback_refs(case_id,feedback_id) select %s,id from whatnext_private.feedback_events on conflict do nothing",(case['id'],))
                conn.execute("update whatnext_private.feedback_events set comment='private fixture' where event_type='reason'")
                conn.execute("delete from whatnext_private.http_rate_windows where route='admission'")
            case_request={'case_id':case['id'],'after_time':None,'after_user':None}
            self.assertEqual(post('admin_case_observations',case_request,'fixture-other')[0],403)
            self.assertEqual(post('admin_case_observations',case_request,origin='https://attacker.example')[0],403)
            self.assertEqual(post('admin_case_observations',{**case_request,'case_id':str(uuid.uuid4())})[0],404)
            observed=[];cursor={'after_time':None,'after_user':None}
            while cursor is not None:
                code,page=post('admin_case_observations',{'case_id':case['id'],**cursor});self.assertEqual(code,200)
                self.assertLessEqual(len(page['observations']),100);observed.extend(page['observations']);cursor=page['next']
            self.assertEqual(len(observed),207);self.assertEqual(len({o['id'] for o in observed}),207)
            self.assertTrue(all('comment' not in o and 'user_id' not in o for o in observed))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertFalse(conn.execute("select has_function_privilege('authenticated','whatnext_private.admin_case_observations(uuid,timestamptz,uuid)','execute')").fetchone()[0])
                conn.execute("delete from whatnext_private.case_feedback_refs where feedback_id in (select id from whatnext_private.feedback_events where event_type='usefulness')")
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("update whatnext_private.feedback_events set created_at=clock_timestamp()-interval '91 days' where id<>%s",(events[-1]['id'],))
                self.assertFalse(conn.execute("select has_function_privilege('anon','whatnext_private.admin_expire_feedback(uuid)','execute')").fetchone()[0])
                conn.execute("delete from whatnext_private.http_rate_windows where route='admission'")
            self.assertEqual(post('admin_expire_feedback',None,'fixture-other')[0],403)
            self.assertEqual(post('admin_expire_feedback',None,origin='https://attacker.example')[0],403)
            with self.assertRaises(psycopg.IntegrityError):
                with psycopg.connect(DSN,sslmode='verify-full') as conn:
                    conn.execute('select whatnext_private.admin_expire_feedback(%s)',(str(uuid.uuid4()),))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select count(*) from whatnext_private.feedback_events').fetchone()[0],207)
            self.assertEqual([post('admin_expire_feedback',None)[1]['removed'] for _ in range(4)],[100,100,6,0])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select count(*) from whatnext_private.feedback_events').fetchone()[0],1)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.discoveries').fetchone()[0],1)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.case_feedback_refs').fetchone()[0],0)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.feedback_current').fetchone()[0],0)
                self.assertEqual(conn.execute("select sum((details->>'count')::int) from whatnext_private.admin_audit where action='expired_feedback_removed'").fetchone()[0],206)
            target=str(uuid.uuid4());target_discovery=str(uuid.uuid4());target_recommendation=str(uuid.uuid4())
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute('insert into auth.users(id) values(%s)',(target,))
                conn.execute("insert into whatnext_private.beta_users(user_id,auth_user_id,status) values(%s,%s,'admitted')",(target,target))
                conn.execute("insert into whatnext_private.discoveries(id,user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state) values(%s,%s,gen_random_uuid(),decode(repeat('ab',32),'hex'),current_date,date_trunc('month',current_date)::date,'test','en','completed')",(target_discovery,target))
                conn.execute("insert into whatnext_private.recommendation_refs(id,discovery_id) values(%s,%s)",(target_recommendation,target_discovery))
                conn.execute('insert into whatnext_private.case_quotation_refs(case_id,discovery_id,failure_count) values(%s,%s,1)',(quote_case['id'],target_discovery))
                for signal_case in (metadata_case,repeat_case):
                    conn.execute('insert into whatnext_private.case_execution_signal_refs(case_id,discovery_id,signal_count) values(%s,%s,1)',(signal_case['id'],target_discovery))
                conn.execute('update whatnext_private.recommendation_refs set source_date_available=false where id=%s',(target_recommendation,))
                self.assertEqual(conn.execute('select count(*) from whatnext_private.case_source_refs where recommendation_id=%s',(target_recommendation,)).fetchone()[0],1)
                conn.execute("select whatnext_private.record_feedback(%s,%s,%s,'reason','insufficient_evidence','private fixture',%s)",(target,target_discovery,target_recommendation,str(uuid.uuid4())))
                conn.execute("insert into whatnext_private.feedback_events(discovery_id,user_id,event_type,evaluation,engine_version,idempotency_key) select %s,%s,'usefulness','3','test',gen_random_uuid() from generate_series(1,101)",(target_discovery,target))
                conn.execute("update whatnext_private.discoveries set state='reserved' where id=%s",(target_discovery,))
                conn.execute("delete from whatnext_private.http_rate_windows where route='admission'")
            self.assertEqual(post('admin_export_start',{'user_id':target},'fixture-other')[0],403)
            self.assertEqual(post('admin_export_start',{'user_id':target})[0],409)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("update whatnext_private.discoveries set state='completed' where id=%s",(target_discovery,))
            code,created=post('admin_export_start',{'user_id':target});self.assertEqual(code,200)
            request_id=created['request_id']
            code,second=post('admin_export_start',{'user_id':target});self.assertEqual(code,200)
            self.assertEqual(post('admin_erase_account',{'user_id':target}),(200,{'status':'pending_export','removed':0}))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select status,erasure_requested_at from whatnext_private.beta_users where user_id=%s',(target,)).fetchone(),('admitted',None))
                conn.execute("update whatnext_private.feedback_events set created_at=clock_timestamp()-interval '91 days' where user_id=%s",(target,))
            self.assertEqual(post('admin_expire_feedback',None)[0],200)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select count(*) from whatnext_private.feedback_events where user_id=%s',(target,)).fetchone()[0],102)
            review_export={'user_id':target,'request_id':request_id,'after_time':None,'after_user':None,'disclose':False}
            self.assertEqual(post('admin_export_review',review_export,'fixture-other')[0],403)
            self.assertEqual(post('admin_export_review',{**review_export,'user_id':self.other})[0],404)
            self.assertEqual(post('admin_export_review',{**review_export,'disclose':True})[0],404)
            code,export_page=post('admin_export_review',review_export);self.assertEqual(code,200)
            self.assertGreater(len(export_page['items']),0)
            case_entry=next(item for item in export_page['items'] if item['kind']=='case')
            for entry in export_page['items']:
                inspect_export={'user_id':target,'request_id':request_id,'kind':entry['kind'],'id':entry['item_id']}
                self.assertEqual(post('admin_export_text',inspect_export,'fixture-other')[0],403)
                self.assertEqual(post('admin_export_text',inspect_export)[0],200)
                decision={**inspect_export,'rationale':'Synthetic export review','review_date':'2099-12-31','fingerprint':entry['fingerprint'],'excerpt':'SUBJECT_ONLY' if entry==case_entry else None}
                self.assertEqual(post('admin_export_decide',decision,'fixture-other')[0],403)
                self.assertEqual(post('admin_export_decide',decision)[0],200)
            code,disclosed=post('admin_export_review',{**review_export,'disclose':True});self.assertEqual(code,200)
            self.assertEqual(next(item['excerpt'] for item in disclosed['items'] if item['item_id']==case_entry['item_id']),'SUBJECT_ONLY')
            self.assertTrue(all(item['status']=='justified_omission' and item['excerpt'] is None for item in disclosed['items'] if item['item_id']!=case_entry['item_id']))
            self.assertEqual(post('admin_export_review',{**review_export,'request_id':second['request_id'],'disclose':True})[0],404)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("update whatnext_private.investigation_cases set observation=observation||' CHANGED' where id=%s",(case_entry['item_id'],))
                conn.execute("update whatnext_private.discoveries set state='reserved' where id=%s",(target_discovery,))
            self.assertEqual(post('admin_export_review',{**review_export,'disclose':True})[0],404)
            disposal={'user_id':target,'request_id':request_id,'reason':'Synthetic request completed'}
            self.assertEqual(post('admin_export_dispose',disposal,'fixture-other')[0],403)
            self.assertEqual(post('admin_export_dispose',disposal),(200,{'disposed':True}))
            self.assertEqual(post('admin_erase_account',{'user_id':target}),(200,{'status':'pending_export','removed':0}))
            self.assertEqual(post('admin_export_review',review_export)[0],404)
            self.assertEqual(post('admin_export_dispose',{**disposal,'request_id':second['request_id']}),(200,{'disposed':True}))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("delete from whatnext_private.http_rate_windows where route='admission'")
            erase={'user_id':target}
            self.assertEqual(post('admin_erase_account',erase,'fixture-other')[0],403)
            self.assertEqual(post('admin_erase_account',erase,origin='https://attacker.example')[0],403)
            with self.assertRaises(psycopg.IntegrityError):
                with psycopg.connect(DSN,sslmode='verify-full') as conn:
                    conn.execute('select whatnext_private.admin_erase_account_batch(%s,%s)',(str(uuid.uuid4()),target))
            self.assertEqual(post('admin_erase_account',erase),(200,{'status':'pending_execution','removed':0}))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select status from whatnext_private.beta_users where user_id=%s',(target,)).fetchone()[0],'revoked')
                self.assertFalse(conn.execute("select whatnext_private.admin_set_user_state(%s,%s,'revoked','waiting')",(self.user,target)).fetchone()[0])
                self.assertEqual(conn.execute('select count(*) from whatnext_private.feedback_events where user_id=%s',(target,)).fetchone()[0],102)
                self.assertIsNone(conn.execute("select whatnext_private.record_feedback(%s,%s,%s,'reason','insufficient_evidence',null,%s)",(target,target_discovery,target_recommendation,str(uuid.uuid4()))).fetchone()[0])
                conn.execute("update whatnext_private.discoveries set state='interrupted' where id=%s",(target_discovery,))
            self.assertEqual(post('admin_erase_account',erase),(200,{'status':'pending_review','removed':0}))
            review={'user_id':target,'after_time':None,'after_user':None}
            self.assertEqual(post('admin_privacy_review',review,'fixture-other')[0],403)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("update whatnext_private.investigation_cases set observation=observation||' REQUEST_PRIVATE_FRAGMENT OTHER_SUBJECT_EVIDENCE' where id=%s",(quote_case['id'],))
                conn.execute("update whatnext_private.investigation_cases set observation=observation||' ERASE_PRIVATE_FRAGMENT OTHER_SUBJECT_EVIDENCE' where id=%s",(metadata_case['id'],))
            code,page=post('admin_privacy_review',review);self.assertEqual(code,200)
            self.assertGreater(len(page['items']),0);self.assertIsNone(page['next'])
            item=next(item for item in page['items'] if item['kind']=='case' and item['item_id']==quote_case['id'])
            inspect={'user_id':target,'kind':'case','id':item['item_id']}
            self.assertEqual(post('admin_privacy_text',inspect,'fixture-other')[0],403)
            code,content=post('admin_privacy_text',inspect);self.assertEqual(code,200)
            change={**inspect,'action':'redact','field':'observation','fragment':'REQUEST_PRIVATE_FRAGMENT',
                    'rationale':'Synthetic subject-specific review','fingerprint':content['fingerprint']}
            self.assertEqual(post('admin_privacy_apply_text',change,'fixture-other')[0],403)
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                outcomes=list(pool.map(lambda _:post('admin_privacy_apply_text',change),range(2)))
            self.assertEqual(sorted(status for status,_ in outcomes),[200,409])
            self.assertEqual(post('admin_privacy_apply_text',change)[0],409)
            code,content=post('admin_privacy_text',inspect);self.assertEqual(code,200)
            self.assertNotIn('REQUEST_PRIVATE_FRAGMENT',content['fields']['observation'])
            self.assertIn('OTHER_SUBJECT_EVIDENCE',content['fields']['observation'])
            self.assertEqual(len(content['actions']),1);self.assertEqual(content['actions'][0]['action'],'redact')
            self.assertNotIn('REQUEST_PRIVATE_FRAGMENT',json.dumps(content['actions']))
            other_item=next(item for item in page['items'] if item['kind']=='case' and item['item_id']==metadata_case['id'])
            inspect_erase={'user_id':target,'kind':'case','id':other_item['item_id']}
            code,content=post('admin_privacy_text',inspect_erase);self.assertEqual(code,200)
            erase_text={**inspect_erase,'action':'erase','field':'observation','fragment':'ERASE_PRIVATE_FRAGMENT',
                        'rationale':'Synthetic subject-specific erasure','fingerprint':content['fingerprint']}
            self.assertEqual(post('admin_privacy_apply_text',erase_text),(200,{'updated':True}))
            code,content=post('admin_privacy_text',inspect_erase);self.assertEqual(code,200)
            self.assertNotIn('ERASE_PRIVATE_FRAGMENT',content['fields']['observation'])
            self.assertIn('OTHER_SUBJECT_EVIDENCE',content['fields']['observation'])
            self.assertEqual(post('admin_erase_account',erase),(200,{'status':'pending_review','removed':0}))
            code,page=post('admin_privacy_review',review);self.assertEqual(code,200)
            for item in page['items']:
                decision={'user_id':target,'kind':item['kind'],'id':item['item_id'],'rationale':'Synthetic justified retention',
                          'review_date':'2099-12-31','fingerprint':item['fingerprint'],'excerpt':None}
                self.assertEqual(post('admin_privacy_decide',decision,'fixture-other')[0],403)
                self.assertEqual(post('admin_privacy_decide',decision),(200,{'recorded':True}))
            request_review_export={'user_id':target,'kind':'privacy_review','after_time':None,'after_user':None}
            self.assertEqual(post('admin_account_export',request_review_export)[0],401)
            hold={'discovery_id':target_discovery,'category':'accounting','active':True,'rationale':'Synthetic hold','review_date':'2099-12-31'}
            self.assertEqual(post('admin_retention_hold',hold,'fixture-other')[0],403)
            self.assertEqual(post('admin_retention_hold',hold),(200,{'updated':True}))
            self.assertEqual(post('admin_retention_holds',review,'fixture-other')[0],403)
            code,holds=post('admin_retention_holds',review);self.assertEqual(code,200)
            self.assertEqual(len(holds['items']),1);self.assertEqual(holds['items'][0]['rationale'],'Synthetic hold')
            self.assertEqual(post('admin_erase_account',erase),(200,{'status':'pending_retention','removed':0}))
            self.assertEqual(post('admin_retention_hold',{**hold,'active':False,'rationale':None,'review_date':None}),(200,{'updated':True}))
            self.assertEqual(post('admin_erase_account',erase),(200,{'status':'more','removed':100}))
            self.assertEqual(post('admin_erase_account',erase),(200,{'status':'more','removed':2}))
            self.assertEqual(post('admin_erase_account',erase),(200,{'status':'completed','removed':0}))
            self.assertEqual(post('admin_erase_account',erase),(200,{'status':'completed','removed':0}))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select count(*) from whatnext_private.feedback_events where user_id=%s',(target,)).fetchone()[0],0)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.recommendation_refs where discovery_id=%s',(target_discovery,)).fetchone()[0],0)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.case_source_refs where recommendation_id=%s',(target_recommendation,)).fetchone()[0],0)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.case_quotation_refs where discovery_id=%s',(target_discovery,)).fetchone()[0],0)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.case_execution_signal_refs where discovery_id=%s',(target_discovery,)).fetchone()[0],0)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.case_execution_signal_refs where discovery_id=%s',(result['discovery_id'],)).fetchone()[0],2)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.case_quotation_refs where discovery_id=%s',(result['discovery_id'],)).fetchone()[0],1)
                self.assertEqual(conn.execute('select count(*) from whatnext_private.case_source_refs where recommendation_id=%s',(original,)).fetchone()[0],1)
                self.assertEqual(conn.execute("select encode(request_digest,'hex'),state from whatnext_private.discoveries where id=%s",(target_discovery,)).fetchone(),('00'*32,'interrupted'))
                self.assertEqual(conn.execute("select result from whatnext_private.reserve(%s,%s,decode(repeat('ab',32),'hex'),'test','en')",(target,str(uuid.uuid4()))).fetchone()[0],'not_admitted')
                self.assertFalse(conn.execute("select has_function_privilege('authenticated','whatnext_private.admin_erase_account_batch(uuid,uuid)','execute')").fetchone()[0])
                self.assertEqual(conn.execute("select count(*) from whatnext_private.admin_audit where action='account_application_erasure_completed' and target_user_id=%s",(target,)).fetchone()[0],1)
            self.assertEqual(post('admin_prepare_auth_deletion',erase,'fixture-other')[0],403)
            self.assertEqual(post('admin_prepare_auth_deletion',erase,origin='https://attacker.example')[0],403)
            self.assertEqual(post('admin_prepare_auth_deletion',erase),(200,{'status':'quota_period_active'}))
            with self.assertRaises(psycopg.Error):
                with psycopg.connect(DSN,sslmode='verify-full') as conn:
                    conn.execute('delete from auth.users where id=%s',(target,))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("update whatnext_private.discoveries set quota_day=current_date-interval '60 days',quota_month=date_trunc('month',current_date-interval '60 days')::date where id=%s",(target_discovery,))
                self.assertFalse(conn.execute("select has_function_privilege('authenticated','whatnext_private.admin_prepare_auth_deletion(uuid,uuid)','execute')").fetchone()[0])
            self.assertEqual(post('admin_prepare_auth_deletion',erase),(200,{'status':'ready'}))
            self.assertEqual(post('admin_prepare_auth_deletion',erase),(200,{'status':'ready'}))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute("select count(*) from whatnext_private.admin_audit where action='auth_deletion_prepared' and target_user_id=%s",(target,)).fetchone()[0],1)
                conn.execute("update whatnext_private.discoveries set quota_day=current_date,quota_month=date_trunc('month',current_date)::date where id=%s",(target_discovery,))
            with self.assertRaises(psycopg.Error):
                with psycopg.connect(DSN,sslmode='verify-full') as conn:
                    conn.execute('delete from auth.users where id=%s',(target,))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select auth_user_id from whatnext_private.beta_users where user_id=%s',(target,)).fetchone()[0],uuid.UUID(target))
                conn.execute("update whatnext_private.discoveries set quota_day=current_date-interval '60 days',quota_month=date_trunc('month',current_date-interval '60 days')::date where id=%s",(target_discovery,))
                conn.execute('delete from auth.users where id=%s',(target,))
                self.assertEqual(conn.execute('select auth_user_id,status from whatnext_private.beta_users where user_id=%s',(target,)).fetchone(),(None,'revoked'))
                self.assertEqual(conn.execute('select count(*) from whatnext_private.discoveries where id=%s',(target_discovery,)).fetchone()[0],1)
                self.assertEqual(conn.execute('select whatnext_private.admit(%s)',(target,)).fetchone()[0],'revoked')
            self.assertEqual(post('admin_prepare_auth_deletion',erase),(200,{'status':'identity_absent'}))
            former_actor=str(uuid.uuid4())
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute('insert into auth.users(id) values(%s)',(former_actor,))
                conn.execute("insert into whatnext_private.beta_users(user_id,auth_user_id,status,erasure_requested_at,erasure_completed_at) values(%s,%s,'revoked',clock_timestamp(),clock_timestamp())",(former_actor,former_actor))
                conn.execute("insert into whatnext_private.admin_audit(actor_id,action) values(%s,'fixture_former_owner')",(former_actor,))
                self.assertEqual(conn.execute('select whatnext_private.admin_prepare_auth_deletion(%s,%s)',(former_actor,former_actor)).fetchone()[0],'unavailable')
            self.assertEqual(post('admin_prepare_auth_deletion',{'user_id':former_actor}),(200,{'status':'actor_review_required'}))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("delete from whatnext_private.http_rate_windows where route='admission'")
            billing={'provider':'openai','month':'2026-01'}
            self.assertEqual(post('admin_billing_get',billing,'fixture-other')[0],403)
            self.assertEqual(post('admin_billing_get',billing,origin='https://attacker.example')[0],403)
            self.assertEqual(post('admin_billing_get',{'provider':'openai','month':'2026-13'})[0],401)
            code,initial=post('admin_billing_get',billing);self.assertEqual(code,200);self.assertIsNone(initial['observation'])
            record={**billing,'expected':0,'total_microusd':125000,'source':'invoice'}
            self.assertEqual(post('admin_billing_record',{**record,'total_microusd':True})[0],401)
            with self.assertRaises(psycopg.IntegrityError):
                with psycopg.connect(DSN,sslmode='verify-full') as conn:
                    conn.execute("select whatnext_private.admin_record_billing_observation(%s,'openai','2026-01-01',0,125000,'invoice')",(str(uuid.uuid4()),))
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                outcomes=list(pool.map(lambda _:post('admin_billing_record',record)[0],range(2)))
            self.assertEqual(sorted(outcomes),[200,409])
            self.assertEqual(post('admin_billing_record',{**record,'expected':1,'total_microusd':150000,'source':'dashboard'}),(200,{'recorded':True}))
            code,current=post('admin_billing_get',billing);self.assertEqual(code,200)
            self.assertEqual((current['observation']['revision'],current['observation']['total_microusd'],current['observation']['source_type']),(2,150000,'dashboard'))
            self.assertEqual([x['revision'] for x in current['history']],[2,1])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute("select array_agg(total_microusd order by revision) from whatnext_private.billing_observations where provider='openai'").fetchone()[0],[125000,150000])
                self.assertFalse(conn.execute("select has_function_privilege('authenticated','whatnext_private.admin_record_billing_observation(uuid,text,date,bigint,bigint,text)','execute')").fetchone()[0])
                self.assertEqual(conn.execute('select confirmed_cost_microusd,estimated_cost_microusd from whatnext_private.discoveries where id=%s',(result['discovery_id'],)).fetchone(),(None,None))
                conn.execute("update whatnext_private.beta_users set status='admitted',auth_user_id=user_id where user_id=%s",(self.other,))
                conn.execute('update whatnext_private.beta_settings set user_daily=100,user_monthly=100,global_daily=100,global_monthly=100')
            # Exercise the actual packaged request path at the individual daily boundary.
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                count=conn.execute("select count(*) from whatnext_private.discoveries where user_id=%s and quota_day=(clock_timestamp() at time zone 'Europe/Paris')::date",(self.other,)).fetchone()[0]
                conn.execute("insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state) values(%s,gen_random_uuid(),decode(repeat('ab',32),'hex'),(clock_timestamp() at time zone 'Europe/Paris')::date,date_trunc('month',clock_timestamp() at time zone 'Europe/Paris')::date,'quota-fixture','en','completed')",(self.other,))
                conn.execute('update whatnext_private.beta_settings set user_daily=%s',(count+1,))
                conn.execute("delete from whatnext_private.http_rate_windows where route='admission'")
            quota_request={'processing_acknowledged':True,'project':'Synthetic scheduling quota boundary test.','idempotency_key':str(uuid.uuid4())}
            before=len(calls);code,denied=post('discover',quota_request,'fixture-other')
            self.assertEqual((code,denied['reason']),(429,'quota_exhausted'))
            self.assertEqual(len(calls),before)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select count(*) from whatnext_private.discoveries where idempotency_key=%s',(quota_request['idempotency_key'],)).fetchone()[0],0)
                conn.execute('update whatnext_private.beta_settings set user_daily=100')
            interrupted={'processing_acknowledged':True,'project':'SYNTHETIC_STAGE_SHUTDOWN clinic planning test project.','idempotency_key':str(uuid.uuid4())}
            before=len(calls);code,_=post('discover',interrupted,'fixture-other')
            self.assertEqual(code,503);self.assertEqual(calls[before:],['model'])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select state,planning_calls,search_calls,assessment_calls,usage_status from whatnext_private.discoveries where user_id=%s and idempotency_key=%s',(self.other,interrupted['idempotency_key'])).fetchone(),('failed',1,0,0,'uncertain'))
                conn.execute('update whatnext_private.beta_settings set discovery_enabled=true')
            # Inject storage failures at the packaged adapter boundary while
            # retaining real PostgreSQL reservations and ledger verification.
            before=len(calls)
            outage={'processing_acknowledged':True,'project':'Synthetic pre-execution storage outage test.','idempotency_key':str(uuid.uuid4())}
            with patch.object(api.beta_ledger.Ledger,'reserve',side_effect=ConnectionError('synthetic outage')):
                self.assertEqual(post('discover',outage,'fixture-other')[0],503)
            self.assertEqual(len(calls),before)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select count(*) from whatnext_private.discoveries where idempotency_key=%s',(outage['idempotency_key'],)).fetchone()[0],0)
            outage={'processing_acknowledged':True,'project':'Synthetic post-planning storage outage test.','idempotency_key':str(uuid.uuid4())}
            original_consume=api.beta_ledger.Ledger.consume
            def unavailable_search(ledger,user,discovery,attempt,lease,stage):
                if stage=='search': raise ConnectionError('synthetic outage')
                return original_consume(ledger,user,discovery,attempt,lease,stage)
            with patch.object(api.beta_ledger.Ledger,'consume',unavailable_search):
                self.assertEqual(post('discover',outage,'fixture-other')[0],503)
            self.assertEqual(calls[before:],['model'])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select state,planning_calls,search_calls,assessment_calls,usage_status from whatnext_private.discoveries where user_id=%s and idempotency_key=%s',(self.other,outage['idempotency_key'])).fetchone(),('failed',1,0,0,'uncertain'))
            timeout_request={'processing_acknowledged':True,'project':'SYNTHETIC_PROVIDER_TIMEOUT clinic planning project.','idempotency_key':str(uuid.uuid4())}
            before=len(calls);self.assertEqual(post('discover',timeout_request,'fixture-other')[0],400)
            self.assertEqual(calls[before:],['model'])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select state,planning_calls,search_calls,assessment_calls,usage_status from whatnext_private.discoveries where user_id=%s and idempotency_key=%s',(self.other,timeout_request['idempotency_key'])).fetchone(),('failed',1,0,0,'uncertain'))
            accounting={'processing_acknowledged':True,'project':'Synthetic accounting write failure test.','idempotency_key':str(uuid.uuid4())}
            before=len(calls)
            with patch.object(api.beta_ledger.Ledger,'record_model_usage',return_value=False):
                self.assertEqual(post('discover',accounting,'fixture-other')[0],503)
            self.assertEqual(calls[before:],['model'])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select state,planning_calls,search_calls,assessment_calls,usage_status from whatnext_private.discoveries where user_id=%s and idempotency_key=%s',(self.other,accounting['idempotency_key'])).fetchone(),('failed',1,0,0,'uncertain'))
            denied_assessment={'processing_acknowledged':True,'project':'Synthetic assessment allowance failure test.','idempotency_key':str(uuid.uuid4())}
            def unavailable_assessment(ledger,user,discovery,attempt,lease,stage):
                if stage=='assessment': return False
                return original_consume(ledger,user,discovery,attempt,lease,stage)
            before=len(calls)
            with patch.object(api.beta_ledger.Ledger,'consume',unavailable_assessment):
                self.assertEqual(post('discover',denied_assessment,'fixture-other')[0],503)
            self.assertEqual(calls[before:],['model','search'])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select state,planning_calls,search_calls,assessment_calls,usage_status from whatnext_private.discoveries where user_id=%s and idempotency_key=%s',(self.other,denied_assessment['idempotency_key'])).fetchone(),('failed',1,1,0,'uncertain'))
            guarded={'processing_acknowledged':True,'project':'SYNTHETIC_GUARD clinic planning test project.\nClient: SYNTHETIC_PRIVATE_ORCHID','idempotency_key':str(uuid.uuid4())}
            captured_guard=io.StringIO()
            before=len(calls)
            with contextlib.redirect_stdout(captured_guard),contextlib.redirect_stderr(captured_guard):
                code,blocked=post('discover',guarded,'fixture-other')
            self.assertEqual((code,blocked['reason']),(422,'search_query_blocked'))
            self.assertEqual(calls[before:],['model']);self.assertNotIn('SYNTHETIC_PRIVATE_ORCHID',json.dumps(blocked));self.assertNotIn('SYNTHETIC_PRIVATE_ORCHID',captured_guard.getvalue())
            self.assertIn('SYNTHETIC_PRIVATE_ORCHID',prompts[-1])
            self.assertEqual(post('discover',guarded,'fixture-other')[0],409)
            self.assertEqual(calls[before:],['model'])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select state,planning_calls,search_calls,usage_status from whatnext_private.discoveries where user_id=%s and idempotency_key=%s',(self.other,guarded['idempotency_key'])).fetchone(),('failed',1,0,'uncertain'))
                self.assertEqual(conn.execute("select m.stage,m.input_tokens,m.output_tokens,m.cached_input_tokens from whatnext_private.model_usage_reports m join whatnext_private.discovery_attempts a on a.id=m.attempt_id join whatnext_private.discoveries d on d.id=a.discovery_id where d.user_id=%s and d.idempotency_key=%s",(self.other,guarded['idempotency_key'])).fetchone(),('planning',120,40,20))
                tables=conn.execute("select tablename from pg_catalog.pg_tables where schemaname='whatnext_private'").fetchall()
                retained=''.join(conn.execute(sql.SQL('select coalesce(json_agg(t)::text,\'\') from whatnext_private.{} t').format(sql.Identifier(name))).fetchone()[0] for (name,) in tables)
                self.assertNotIn('SYNTHETIC_PRIVATE_ORCHID',retained)
            clarification={'processing_acknowledged':True,'project':'SYNTHETIC_CLARIFICATION clinic planning project.','idempotency_key':str(uuid.uuid4())}
            before=len(calls);code,question=post('discover',clarification,'fixture-other')
            self.assertEqual(code,200);self.assertEqual(len(question['clarifications']),1)
            self.assertEqual(calls[before:],['model'])
            continuation={**clarification,'discovery_id':question['discovery_id'],'clarification':'Synthetic staffing constraint'}
            ack_before=len(calls)
            self.assertEqual(post('discover',{**continuation,'processing_acknowledged':False},'fixture-other')[1]['reason'],'processing_acknowledgment_required')
            self.assertEqual(calls[ack_before:],[])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                # Model a continuation that crosses both a quota day and month.
                # The actual database clock and reservation remain authoritative;
                # only this disposable fixture's original attribution is aged.
                conn.execute("update whatnext_private.discoveries set quota_day=(clock_timestamp() at time zone 'Europe/Paris')::date-40,quota_month=date_trunc('month',(clock_timestamp() at time zone 'Europe/Paris')-interval '40 days')::date where id=%s",(question['discovery_id'],))
                original_period=conn.execute('select quota_day,quota_month from whatnext_private.discoveries where id=%s',(question['discovery_id'],)).fetchone()
            active={**clarification,'idempotency_key':str(uuid.uuid4())}
            code,blocked_active=post('discover',active,'fixture-other')
            self.assertEqual((code,blocked_active['reason']),(409,'active'))
            self.assertEqual(post('discover',{**continuation,'project':clarification['project']+' changed'},'fixture-other')[0],409)
            self.assertEqual(post('discover',continuation,'fixture-user')[0],409)
            self.assertEqual(calls[before:],['model'])
            code,completed=post('discover',continuation,'fixture-other')
            self.assertEqual(code,200);self.assertEqual(completed['discovery_id'],question['discovery_id'])
            self.assertEqual(calls[before:],['model','model','search','model'])
            self.assertEqual(post('discover',continuation,'fixture-other')[0],409)
            self.assertEqual(calls[before:],['model','model','search','model'])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select state,planning_calls,search_calls,assessment_calls,quota_day,quota_month from whatnext_private.discoveries where id=%s',(question['discovery_id'],)).fetchone(),('completed',2,1,1,*original_period))
                self.assertEqual(conn.execute('select count(*) from whatnext_private.discovery_attempts where discovery_id=%s',(question['discovery_id'],)).fetchone()[0],2)
            expired={**clarification,'idempotency_key':str(uuid.uuid4())}
            before=len(calls);code,question=post('discover',expired,'fixture-other')
            self.assertEqual(code,200);self.assertEqual(calls[before:],['model'])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                conn.execute("update whatnext_private.discoveries set clarification_expires_at=clock_timestamp()-interval '1 second' where id=%s",(question['discovery_id'],))
            self.assertEqual(post('discover',{**expired,'discovery_id':question['discovery_id'],'clarification':'Synthetic constraint'},'fixture-other')[0],409)
            self.assertEqual(calls[before:],['model'])
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select state,planning_calls,usage_status from whatnext_private.discoveries where id=%s',(question['discovery_id'],)).fetchone(),('interrupted',1,'uncertain'))
            for language in ('fr','en'):
                before=len(prompts)
                code,localized=post('discover',{'processing_acknowledged':True,'project':'A synthetic clinic requires scheduling support.',
                    'language':language,'idempotency_key':str(uuid.uuid4())},'fixture-other')
                self.assertEqual(code,200)
                self.assertEqual(localized['recommendations'][0]['source_quote'],quote)
                self.assertEqual(len(prompts[before:]),2)
                self.assertTrue(all(('in French' if language=='fr' else 'in English') in prompt for prompt in prompts[before:]))
                self.assertIn('Do not translate source_quote',prompts[-1])
                self.assertIn('fournisseur de recherche' if language=='fr' else 'search-provider',localized['notice'])
            self.assertEqual(post('admin_shutdown',None,'fixture-other')[0],403)
            self.assertEqual(post('admin_shutdown',None,origin='https://attacker.example')[0],403)
            with self.assertRaises(psycopg.IntegrityError):
                with psycopg.connect(DSN,sslmode='verify-full') as conn:
                    conn.execute('select whatnext_private.admin_shutdown(%s)',(str(uuid.uuid4()),))
            with psycopg.connect(DSN,sslmode='verify-full',autocommit=True) as conn:
                self.assertTrue(conn.execute('select discovery_enabled from whatnext_private.beta_settings').fetchone()[0])
                conn.execute("insert into whatnext_private.http_rate_windows(route,window_start,uses) values('admission',date_trunc('minute',clock_timestamp()),60) on conflict(route,window_start) do update set uses=60")
            self.assertEqual(post('admin_shutdown',None),(200,{'changed':True}))
            self.assertEqual(post('admin_shutdown',None),(200,{'changed':False}))
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute("select count(*) from whatnext_private.admin_audit where actor_id=%s and action='discovery_shutdown'",(self.user,)).fetchone()[0],1)
                self.assertFalse(conn.execute('select discovery_enabled from whatnext_private.beta_settings').fetchone()[0])
                conn.execute("delete from whatnext_private.http_rate_windows where route='admission'")
            shutdown_request={'processing_acknowledged':True,'project':'Synthetic scheduling shutdown boundary test.','idempotency_key':str(uuid.uuid4())}
            before=len(calls);code,denied=post('discover',shutdown_request,'fixture-other')
            self.assertEqual(code,503);self.assertEqual(len(calls),before)
            with psycopg.connect(DSN,sslmode='verify-full') as conn:
                self.assertEqual(conn.execute('select count(*) from whatnext_private.discoveries where idempotency_key=%s',(shutdown_request['idempotency_key'],)).fetchone()[0],0)



if __name__=='__main__': unittest.main(verbosity=2)
