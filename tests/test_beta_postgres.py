"""Integration checks against a disposable PostgreSQL container, never production.

Run with NEXTWISE_BETA_TEST_CONTAINER naming a disposable container. The test
creates and destroys a dedicated database inside that container.
"""
import concurrent.futures
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import unittest
import uuid

CONTAINER = os.environ.get('NEXTWISE_BETA_TEST_CONTAINER')
MIGRATIONS = sorted((Path(__file__).resolve().parents[1] / 'supabase/migrations').glob('*.sql'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'deploy/vercel_demo'))
import beta_workflow
import beta_ledger
import beta_identity
import online
import httpx


@unittest.skipUnless(CONTAINER, 'requires an explicitly named disposable PostgreSQL container')
class BetaPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.database = 'beta_test_' + uuid.uuid4().hex
        cls.exec_sql('postgres', 'create database ' + cls.database)
        cls.addClassCleanup(cls.drop_database)
        cls.exec_sql(cls.database, '''
          create role anon; create role authenticated; create role service_role;
          create schema auth; create table auth.users(id uuid primary key);
        ''')
        for migration in MIGRATIONS:
            cls.exec_sql(cls.database, migration.read_text(encoding='utf-8'))

    @classmethod
    def drop_database(cls):
        cls.exec_sql('postgres', 'drop database ' + cls.database)
        cls.exec_sql('postgres', 'drop role anon; drop role authenticated; drop role service_role')

    @staticmethod
    def exec_sql(db, sql, check=True):
        return subprocess.run(['docker', 'exec', '-i', CONTAINER, 'psql', '-X', '-qAt', '-v', 'ON_ERROR_STOP=1', '-U', 'postgres', '-d', db],
                              input=sql, text=True, capture_output=True, check=check)

    def sql(self, sql, check=True):
        return self.exec_sql(self.database, sql, check)

    def test_usage_retention_preserves_reporting_and_protected_records(self):
        self.sql("""
        begin;
        do $$
        declare u uuid:=gen_random_uuid(); actor uuid:=gen_random_uuid(); other_user uuid:=gen_random_uuid(); d uuid; a uuid; f uuid;
          protected uuid; other_disc uuid; export_request uuid; current_period uuid; recent uuid; active_disc uuid; c uuid:=gen_random_uuid(); b jsonb; m jsonb; o jsonb; n integer;
        begin
          insert into auth.users(id) values(u),(actor),(other_user);
          insert into whatnext_private.beta_users(user_id,auth_user_id,status) values(u,u,'admitted'),(other_user,other_user,'admitted');
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state,usage_status,created_at,completed_at,planning_calls,search_calls,confirmed_cost_microusd)
            values(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),date '2020-01-05',date '2020-01-01','retention-test','en','completed','confirmed',clock_timestamp()-interval '100 days',clock_timestamp()-interval '99 days',1,1,123) returning id into d;
          insert into whatnext_private.discovery_attempts(discovery_id,sequence,planning_allowance,assessment_allowance,search_allowance,state,usage_status)
            values(d,1,1,1,3,'completed','confirmed') returning id into a;
          insert into whatnext_private.model_usage_reports(attempt_id,stage,input_tokens,output_tokens,cached_input_tokens) values(a,'planning',100,20,null);
          update whatnext_private.discovery_attempts set created_at=clock_timestamp()-interval '99 days' where id=a;
          update whatnext_private.model_usage_reports set received_at=clock_timestamp()-interval '99 days' where attempt_id=a;
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state,usage_status,created_at,completed_at)
            values(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),date '2020-01-05',date '2020-01-01','retention-test','en','completed','uncertain',clock_timestamp()-interval '100 days',clock_timestamp()-interval '99 days') returning id into protected;
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state,usage_status,created_at,completed_at)
            values(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),current_date,date_trunc('month',current_date)::date,'retention-test','en','completed','confirmed',clock_timestamp()-interval '100 days',clock_timestamp()-interval '99 days') returning id into current_period;
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state,usage_status,created_at,completed_at)
            values(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),date '2020-01-05',date '2020-01-01','retention-test','en','completed','confirmed',clock_timestamp()-interval '89 days',clock_timestamp()-interval '89 days') returning id into recent;
          insert into whatnext_private.investigation_cases(id,investigator,trigger_code,engine_version,observation) values(c,'evidence','synthetic-retention','retention-test','Shared evidence');
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state,usage_status,created_at,completed_at)
            values(other_user,gen_random_uuid(),decode(repeat('ab',32),'hex'),date '2020-01-05',date '2020-01-01','retention-test','en','completed','uncertain',clock_timestamp()-interval '100 days',clock_timestamp()-interval '99 days') returning id into other_disc;
          insert into whatnext_private.case_quotation_refs values(c,d,1),(c,other_disc,1);
          if not whatnext_private.admin_set_retention_hold(actor,d,'accounting',true,'Synthetic accounting exception',current_date+30) then raise exception 'hold creation failed'; end if;
          if not whatnext_private.admin_set_retention_hold(actor,d,'security',true,'Synthetic security exception',current_date+30)
            or not whatnext_private.admin_set_retention_hold(actor,d,'legal',true,'Synthetic legal exception',current_date+30) then raise exception 'other hold creation failed'; end if;
          if whatnext_private.admin_expire_usage(actor)<>0 then raise exception 'held record removed'; end if;
          if not whatnext_private.admin_set_retention_hold(actor,d,'accounting',false,null,null) then raise exception 'hold release failed'; end if;
          if whatnext_private.admin_expire_usage(actor)<>0 then raise exception 'remaining holds ignored'; end if;
          if not whatnext_private.admin_set_retention_hold(actor,d,'security',false,null,null)
            or not whatnext_private.admin_set_retention_hold(actor,d,'legal',false,null,null) then raise exception 'other hold release failed'; end if;
          insert into whatnext_private.feedback_events(discovery_id,user_id,event_type,evaluation,engine_version,idempotency_key,created_at)
            values(d,u,'reason','valuable','retention-test',gen_random_uuid(),clock_timestamp()-interval '100 days') returning id into f;
          insert into whatnext_private.case_feedback_refs values(c,f);
          export_request:=whatnext_private.admin_start_privacy_export(actor,other_user);
          if export_request is null then raise exception 'other subject request failed'; end if;
          perform whatnext_private.admin_expire_feedback(actor);
          if not exists(select 1 from whatnext_private.feedback_events where id=f) then raise exception 'other subject review lost feedback'; end if;
          if whatnext_private.admin_expire_usage(actor)<>0 then raise exception 'shared pending review evidence removed'; end if;
          if not whatnext_private.admin_dispose_privacy_export(actor,other_user,export_request,'Synthetic review completed') then raise exception 'request disposal failed'; end if;
          update whatnext_private.beta_users set erasure_requested_at=clock_timestamp() where user_id=other_user;
          perform whatnext_private.admin_expire_feedback(actor);
          if not exists(select 1 from whatnext_private.feedback_events where id=f) or whatnext_private.admin_expire_usage(actor)<>0 then
            raise exception 'uncaptured erasure review lost shared evidence'; end if;
          update whatnext_private.beta_users set erasure_requested_at=null where user_id=other_user;
          perform whatnext_private.admin_expire_feedback(actor);
          if exists(select 1 from whatnext_private.feedback_events where id=f) then raise exception 'disposed shared review retained feedback'; end if;
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state,usage_status,created_at,completed_at)
            values(other_user,gen_random_uuid(),decode(repeat('ab',32),'hex'),date '2020-01-05',date '2020-01-01','retention-test','en','running','confirmed',clock_timestamp()-interval '100 days',clock_timestamp()-interval '99 days') returning id into active_disc;
          b:=whatnext_private.admin_billing_observation('openai',date '2020-01-01');
          m:=whatnext_private.admin_model_usage_overview(); o:=whatnext_private.admin_overview();
          begin
            perform whatnext_private.admin_expire_usage(gen_random_uuid());
            raise exception 'missing audit actor accepted';
          exception when foreign_key_violation then null; end;
          if not exists(select 1 from whatnext_private.discoveries where id=d) then raise exception 'failed batch did not roll back'; end if;
          n:=whatnext_private.admin_expire_usage(actor);
          if n<>1 or exists(select 1 from whatnext_private.discoveries where id=d)
            or not exists(select 1 from whatnext_private.discoveries where id=protected)
            or not exists(select 1 from whatnext_private.discoveries where id=current_period)
            or not exists(select 1 from whatnext_private.discoveries where id=recent)
            or not exists(select 1 from whatnext_private.discoveries where id=active_disc) then raise exception 'incorrect retention eligibility: %',n; end if;
          if not exists(select 1 from whatnext_private.admin_audit where actor_id=actor and action='expired_usage_removed' and details->>'count'='1')
            then raise exception 'retention batch not audited'; end if;
          if not exists(select 1 from whatnext_private.case_quotation_refs where case_id=c and discovery_id=other_disc)
            or (select count(*) from whatnext_private.retention_holds where original_discovery_id=d and released_at is not null and discovery_id is null)<>3
            then raise exception 'shared evidence or released hold history lost'; end if;
          if b is distinct from whatnext_private.admin_billing_observation('openai',date '2020-01-01')
            or m is distinct from whatnext_private.admin_model_usage_overview()
            or o is distinct from whatnext_private.admin_overview() then raise exception 'reporting changed'; end if;
          if whatnext_private.admin_expire_usage(actor)<>0 then raise exception 'repeat removed unexpected record'; end if;
          update whatnext_private.beta_users set erasure_requested_at=clock_timestamp(),erasure_completed_at=clock_timestamp() where user_id=u;
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state,usage_status,created_at,completed_at)
            values(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),date '2020-01-05',date '2020-01-01','retention-test','en','completed','confirmed',clock_timestamp()-interval '100 days',clock_timestamp()-interval '99 days') returning id into d;
          n:=whatnext_private.admin_expire_usage(actor);
          if n<>1 or exists(select 1 from whatnext_private.discoveries where id=d) then
            raise exception 'completed erasure prevented later retention'; end if;
        end $$;
        rollback;
        """)
        denied=self.sql("set role authenticated; select whatnext_private.admin_expire_usage(gen_random_uuid())",check=False)
        self.assertNotEqual(denied.returncode,0)

    def test_usage_retention_concurrent_batches(self):
        user,actor=str(uuid.uuid4()),str(uuid.uuid4())
        self.sql("""
          insert into auth.users(id) values ('%s'),('%s');
          insert into whatnext_private.beta_users(user_id,auth_user_id,status) values ('%s','%s','admitted');
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state,usage_status,created_at,completed_at)
            select '%s',gen_random_uuid(),decode(repeat('ab',32),'hex'),date '2001-01-05',date '2001-01-01','concurrent-retention','en','completed','confirmed',clock_timestamp()-interval '100 days',clock_timestamp()-interval '99 days' from generate_series(1,12);
        """%(user,actor,user,user,user))
        try:
            def read_totals():
                return [int(self.sql("select whatnext_private.admin_billing_observation('openai',date '2001-01-01')->>'quota_month_discoveries'").stdout.strip()) for _ in range(5)]
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
                readers=pool.submit(read_totals)
                operations=[pool.submit(lambda:int(self.sql("select whatnext_private.admin_expire_usage('%s')"%actor).stdout.strip())) for _ in range(2)]
                counts=[future.result() for future in operations]
                self.assertEqual(readers.result(),[12]*5)
            self.assertEqual(sorted(counts),[2,10])
            self.assertEqual(self.sql("select discoveries from whatnext_private.retention_monthly_totals where quota_month=date '2001-01-01'").stdout.strip(),'12')
            self.assertEqual(self.sql("select count(*) from whatnext_private.discoveries where user_id='%s'"%user).stdout.strip(),'0')
        finally:
            self.sql("delete from whatnext_private.admin_audit where actor_id='%s'; delete from whatnext_private.retention_monthly_totals where quota_month=date '2001-01-01'; delete from whatnext_private.discoveries where user_id='%s'; delete from whatnext_private.beta_users where user_id='%s'; delete from auth.users where id in ('%s','%s')"%(actor,user,user,user,actor))

    def test_independent_privacy_export_requests(self):
        self.sql("""
        begin;
        do $$
        declare u uuid:=gen_random_uuid(); reviewer uuid:=gen_random_uuid(); other_user uuid:=gen_random_uuid();
          d uuid; f uuid; c uuid:=gen_random_uuid(); new_case uuid:=gen_random_uuid(); first_request uuid; second_request uuid; page jsonb; fingerprint text;
        begin
          insert into auth.users(id) values(u),(reviewer),(other_user);
          insert into whatnext_private.beta_users(user_id,auth_user_id,status) values(u,u,'admitted'),(other_user,other_user,'admitted');
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state)
            values(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),current_date,date_trunc('month',current_date)::date,'export-fixture','en','completed') returning id into d;
          insert into whatnext_private.investigation_cases(id,investigator,trigger_code,engine_version,observation)
            values(c,'evidence','synthetic','export-fixture','SUBJECT and OTHER');
          insert into whatnext_private.case_quotation_refs values(c,d,1);
          insert into whatnext_private.feedback_events(discovery_id,user_id,event_type,evaluation,engine_version,idempotency_key,created_at)
            values(d,u,'reason','valuable','export-fixture',gen_random_uuid(),clock_timestamp()-interval '91 days') returning id into f;
          insert into whatnext_private.case_feedback_refs values(c,f);
          first_request:=whatnext_private.admin_start_privacy_export(reviewer,u);
          second_request:=whatnext_private.admin_start_privacy_export(reviewer,u);
          if first_request is null or first_request=second_request then raise exception 'request creation failed'; end if;
          if whatnext_private.admin_erase_account_batch(reviewer,u)->>'status'<>'pending_export'
            or exists(select 1 from whatnext_private.beta_users where user_id=u and (status<>'admitted' or erasure_requested_at is not null)) then
            raise exception 'erasure disrupted pending export'; end if;
          perform whatnext_private.admin_expire_feedback(reviewer);
          if not exists(select 1 from whatnext_private.feedback_events where id=f)
            or not exists(select 1 from whatnext_private.case_feedback_refs where feedback_id=f) then
            raise exception 'export review evidence was removed'; end if;
          if whatnext_private.admin_privacy_export_page(other_user,first_request,null,null,true) is not null
            or whatnext_private.admin_privacy_export_text(other_user,first_request,'case',c) is not null then
            raise exception 'cross-subject access'; end if;
          page:=whatnext_private.admin_privacy_export_page(u,first_request,null,null,false);
          if jsonb_array_length(page)<>1 or page->0->>'status'<>'pending_review' then raise exception 'inventory failed: %',page; end if;
          fingerprint:=page->0->>'fingerprint';
          if not whatnext_private.admin_privacy_export_decide(reviewer,u,first_request,'case',c,'Synthetic decision',current_date+1,fingerprint,'SUBJECT') then
            raise exception 'decision failed'; end if;
          page:=whatnext_private.admin_privacy_export_page(u,first_request,null,null,true);
          if page->0->>'excerpt'<>'SUBJECT' or page::text like '%OTHER%' then raise exception 'unsafe disclosure'; end if;
          update whatnext_private.discoveries set state='reserved' where id=d;
          if whatnext_private.admin_privacy_export_page(u,first_request,null,null,true) is not null then raise exception 'active execution disclosed'; end if;
          update whatnext_private.discoveries set state='completed' where id=d;
          update whatnext_private.beta_users set erasure_requested_at=clock_timestamp() where user_id=u;
          if whatnext_private.admin_privacy_export_page(u,first_request,null,null,true) is not null then raise exception 'detached export disclosed'; end if;
          update whatnext_private.beta_users set erasure_requested_at=null where user_id=u;
          insert into whatnext_private.investigation_cases(id,investigator,trigger_code,engine_version,observation)
            values(new_case,'evidence','synthetic-new','export-fixture','NEW SUBJECT MATERIAL');
          insert into whatnext_private.case_quotation_refs values(new_case,d,1);
          if whatnext_private.admin_privacy_export_page(u,first_request,null,null,true) is not null then
            raise exception 'new subject material omitted'; end if;
          delete from whatnext_private.case_quotation_refs where case_id=new_case and discovery_id=d;
          page:=whatnext_private.admin_privacy_export_page(u,second_request,null,null,true);
          if page is not null then raise exception 'decision reused'; end if;
          update whatnext_private.investigation_cases set observation='CHANGED' where id=c;
          page:=whatnext_private.admin_privacy_export_page(u,first_request,null,null,true);
          if page is not null then raise exception 'stale disclosure'; end if;
          if whatnext_private.admin_privacy_export_decide(reviewer,u,first_request,'case',c,'Synthetic decision',current_date+1,fingerprint,'SUBJECT') then
            raise exception 'stale decision accepted'; end if;
          if not whatnext_private.admin_dispose_privacy_export(reviewer,u,first_request,'Synthetic request closed') then raise exception 'disposal failed'; end if;
          if whatnext_private.admin_erase_account_batch(reviewer,u)->>'status'<>'pending_export' then raise exception 'second export did not block erasure'; end if;
          if whatnext_private.admin_privacy_export_page(u,first_request,null,null,false) is not null then raise exception 'disposed request available'; end if;
          perform whatnext_private.admin_expire_feedback(reviewer);
          if not exists(select 1 from whatnext_private.feedback_events where id=f) then raise exception 'other request did not protect feedback'; end if;
          if not whatnext_private.admin_dispose_privacy_export(reviewer,u,second_request,'Synthetic request closed') then raise exception 'second disposal failed'; end if;
          perform whatnext_private.admin_expire_feedback(reviewer);
          if exists(select 1 from whatnext_private.feedback_events where id=f) then raise exception 'disposed requests retained feedback'; end if;
        end $$;
        rollback;
        """)
        denied=self.sql("set role authenticated; select whatnext_private.admin_start_privacy_export(gen_random_uuid(),gen_random_uuid())",check=False)
        self.assertNotEqual(denied.returncode,0)
        denied=self.sql('set role service_role; select * from whatnext_private.privacy_export_decisions',check=False)
        self.assertNotEqual(denied.returncode,0)

    def test_00_closed_defaults(self):
        value = self.sql('select registration_enabled,discovery_enabled,financial_exposure_accepted from whatnext_private.beta_settings').stdout.strip()
        self.assertEqual(value, 'f|f|f')
        u, key = str(uuid.uuid4()), str(uuid.uuid4())
        self.sql("insert into auth.users(id) values ('%s')" % u)
        self.assertEqual(self.sql("select whatnext_private.admit('%s')" % u).stdout.strip(), 'waiting')
        self.sql("update whatnext_private.beta_users set status='admitted' where user_id='%s'" % u)
        self.sql('update whatnext_private.beta_settings set discovery_enabled=true')
        result = self.sql("select result from whatnext_private.reserve('%s','%s',decode(repeat('ab',32),'hex'),'test','en')" % (u,key)).stdout.strip()
        self.assertEqual(result, 'disabled')
        self.sql("delete from whatnext_private.beta_users where user_id='%s'; delete from auth.users where id='%s'; update whatnext_private.beta_settings set discovery_enabled=false" % (u,u))

    def test_privacy_candidate_inventory_is_subject_scoped_and_protected(self):
        self.sql("""
        do $$
        declare u uuid:=gen_random_uuid(); v uuid:=gen_random_uuid(); d uuid; d2 uuid; rec uuid; f uuid; f2 uuid;
          c uuid:=gen_random_uuid(); other_case uuid:=gen_random_uuid(); e uuid:=gen_random_uuid(); e2 uuid:=gen_random_uuid(); result jsonb;
        begin
          insert into auth.users(id) values(u),(v);
          insert into whatnext_private.beta_users(user_id,auth_user_id,status) values(u,u,'admitted'),(v,v,'admitted');
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state)
            values(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),current_date,date_trunc('month',current_date)::date,'privacy-inventory','en','completed') returning id into d;
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state)
            values(v,gen_random_uuid(),decode(repeat('ab',32),'hex'),current_date,date_trunc('month',current_date)::date,'privacy-inventory','en','completed') returning id into d2;
          insert into whatnext_private.investigation_cases(id,investigator,trigger_code,engine_version,observation)
            values(c,'evidence','synthetic','privacy-inventory','PRIVATE_CASE_TEXT | OTHER_SUBJECT_EVIDENCE'),(other_case,'evidence','synthetic-other','privacy-inventory','OTHER_PRIVATE_CASE');
          insert into whatnext_private.recommendation_refs(discovery_id) values(d) returning id into rec;
          insert into whatnext_private.feedback_events(discovery_id,recommendation_id,user_id,event_type,evaluation,engine_version,idempotency_key)
            values(d,rec,u,'reason','valuable','privacy-inventory',gen_random_uuid()) returning id into f;
          insert into whatnext_private.case_feedback_refs values(c,f);
          insert into whatnext_private.case_source_refs values(c,rec);
          insert into whatnext_private.case_quotation_refs values(c,d,1),(other_case,d2,1);
          insert into whatnext_private.case_execution_signal_refs values(c,d,1);
          insert into whatnext_private.evolution_records(id,case_id,record_type,generalized_finding)
            values(e,c,'fixture','PRIVATE_EVOLUTION_TEXT'),(e2,other_case,'fixture','OTHER_EVOLUTION');
          insert into whatnext_private.evolution_related_cases(evolution_id,case_id) values(e2,c);
          result:=whatnext_private.admin_privacy_case_candidates(u,null,null);
          if jsonb_array_length(result)<>1 or result->0->>'id'<>c::text
             or not (result->0->'evolution_ids' @> jsonb_build_array(e,e2))
             or result::text like '%PRIVATE_%' then raise exception 'incorrect candidate scope'; end if;
          result:=whatnext_private.admin_privacy_case_candidates(v,null,null);
          if jsonb_array_length(result)<>1 or result->0->>'id'<>other_case::text then raise exception 'cross-user candidates'; end if;
          if whatnext_private.admin_privacy_case_candidates(u,clock_timestamp(),null) is not null then raise exception 'invalid cursor'; end if;
          insert into whatnext_private.case_quotation_refs values(c,d2,1);
          begin
            perform whatnext_private.admin_erase_account_batch(v,u);
            raise exception using message='fixture rollback', errcode='P0002';
          exception when sqlstate 'P0002' then null;
          end;
          if (select erasure_requested_at from whatnext_private.beta_users where user_id=u) is not null
             or exists(select 1 from whatnext_private.privacy_erasure_reviews where user_id=u)
             then raise exception 'capture did not roll back'; end if;
          result:=whatnext_private.admin_erase_account_batch(v,u);
          if result->>'status'<>'pending_review' then raise exception 'review must block erasure: %',result; end if;
          if (select count(*) from whatnext_private.privacy_erasure_review_items i
              join whatnext_private.privacy_erasure_reviews r on r.id=i.review_id where r.user_id=u)<>3
            or not exists(select 1 from whatnext_private.case_feedback_refs where feedback_id=f)
            or not exists(select 1 from whatnext_private.case_quotation_refs where case_id=c and discovery_id=d2)
            or (select erasure_completed_at from whatnext_private.beta_users where user_id=u) is not null
            then raise exception 'capture or shared evidence was lost'; end if;
          result:=whatnext_private.admin_erase_account_batch(v,u);
          if result->>'status'<>'pending_review' then raise exception 'repeat must remain pending'; end if;
          update whatnext_private.feedback_events set created_at=clock_timestamp()-interval '91 days' where id=f;
          perform whatnext_private.admin_expire_feedback(v);
          if not exists(select 1 from whatnext_private.feedback_events where id=f) then
            raise exception 'retention removed pending review evidence'; end if;
          insert into whatnext_private.feedback_events(discovery_id,user_id,event_type,evaluation,engine_version,idempotency_key,created_at)
            values(d2,v,'reason','valuable','privacy-inventory',gen_random_uuid(),clock_timestamp()-interval '91 days') returning id into f2;
          if not whatnext_private.admin_set_retention_hold(u,d2,'legal',true,'Synthetic hold',current_date+30) then raise exception 'second hold failed'; end if;
          perform whatnext_private.admin_expire_feedback(u);
          if not exists(select 1 from whatnext_private.feedback_events where id=f2) then raise exception 'retention removed held feedback'; end if;
          if not whatnext_private.admin_set_retention_hold(u,d2,'legal',false,null,null) then raise exception 'second hold release failed'; end if;
          perform whatnext_private.admin_expire_feedback(u);
          if exists(select 1 from whatnext_private.feedback_events where id=f2) then raise exception 'released feedback not eligible'; end if;
          result:=whatnext_private.admin_privacy_review_text(u,'case',c);
          if result->'fields'->>'observation'<>'PRIVATE_CASE_TEXT | OTHER_SUBJECT_EVIDENCE'
             or whatnext_private.admin_privacy_review_text(v,'case',c) is not null then raise exception 'review text scope failed'; end if;
          if whatnext_private.admin_privacy_apply_text(v,u,'case',c,'redact','observation','PRIVATE_CASE_TEXT','Synthetic privacy review',repeat('0',64))
             then raise exception 'stale edit accepted'; end if;
          if whatnext_private.admin_privacy_apply_text(v,u,'case',c,'erase','observation','PRIVATE_CASE_TEXT','PRIVATE_CASE_TEXT',result->>'fingerprint')
             then raise exception 'fragment accepted in rationale'; end if;
          if whatnext_private.admin_privacy_apply_text(v,u,'case',c,'erase','observation','E','Synthetic privacy review',result->>'fingerprint')
             then raise exception 'ambiguous fragment accepted'; end if;
          begin
            if not whatnext_private.admin_privacy_apply_text(v,u,'case',c,'redact','observation','PRIVATE_CASE_TEXT','Synthetic privacy review',result->>'fingerprint')
              then raise exception 'rollback fixture failed'; end if;
            raise exception using message='fixture rollback', errcode='P0002';
          exception when sqlstate 'P0002' then null;
          end;
          if (select observation from whatnext_private.investigation_cases where id=c)<>'PRIVATE_CASE_TEXT | OTHER_SUBJECT_EVIDENCE'
             or exists(select 1 from whatnext_private.privacy_review_text_actions) then raise exception 'text edit did not roll back'; end if;
          if not whatnext_private.admin_privacy_apply_text(v,u,'case',c,'redact','observation','PRIVATE_CASE_TEXT','Synthetic privacy review',result->>'fingerprint')
             then raise exception 'redaction failed'; end if;
          if (select observation from whatnext_private.investigation_cases where id=c)<>'[REDACTED] | OTHER_SUBJECT_EVIDENCE'
             or (whatnext_private.admin_erase_account_batch(v,u)->>'status')<>'pending_review'
             then raise exception 'redaction removed other evidence or bypassed review'; end if;
          result:=whatnext_private.admin_privacy_review_text(u,'evolution',e);
          if not whatnext_private.admin_privacy_apply_text(v,u,'evolution',e,'erase','generalized_finding','PRIVATE_EVOLUTION_TEXT','Synthetic privacy review',result->>'fingerprint')
             then raise exception 'evolution erasure failed'; end if;
          if (select generalized_finding from whatnext_private.evolution_records where id=e)<>''
             or (select generalized_finding from whatnext_private.evolution_records where id=e2)<>'OTHER_EVOLUTION'
             then raise exception 'evolution erasure changed unrelated evidence'; end if;
          if exists(select 1 from whatnext_private.privacy_review_text_actions where rationale like '%PRIVATE_%')
             or exists(select 1 from whatnext_private.admin_audit where details::text like '%PRIVATE_CASE_TEXT%')
             then raise exception 'fragment copied into audit'; end if;
          if not whatnext_private.admin_privacy_review_decide(v,u,'case',c,'Synthetic accounting exception',current_date+30,whatnext_private.privacy_review_fingerprint('case',c),'Approved synthetic excerpt') then
            raise exception 'case decision failed'; end if;
          result:=whatnext_private.admin_privacy_review_export(u,null,null);
          if result::text not like '%Approved synthetic excerpt%' or result::text like '%PRIVATE_CASE_TEXT%'
            or whatnext_private.admin_privacy_review_export(v,null,null)<>'[]'::jsonb then
            raise exception 'review export isolation failed'; end if;
          update whatnext_private.investigation_cases set observation='SYNTHETIC_CHANGED' where id=c;
          result:=whatnext_private.admin_privacy_review_export(u,null,null);
          if result::text like '%Approved synthetic excerpt%' then raise exception 'stale excerpt disclosed'; end if;
          if not whatnext_private.admin_privacy_review_decide(v,u,'case',c,'Synthetic exception',current_date+30,whatnext_private.privacy_review_fingerprint('case',c),null)
            or not whatnext_private.admin_privacy_review_decide(v,u,'evolution',e,'Synthetic exception',current_date+30,whatnext_private.privacy_review_fingerprint('evolution',e),null)
            or not whatnext_private.admin_privacy_review_decide(v,u,'evolution',e2,'Synthetic exception',current_date+30,whatnext_private.privacy_review_fingerprint('evolution',e2),null)
            then raise exception 'review decision failed'; end if;
          if (select disposition from whatnext_private.privacy_review_decisions where item_id=e)<>'erase'
             or (select disposition from whatnext_private.privacy_review_decisions where item_id=e2)<>'retain'
             then raise exception 'final decisions did not retain the reviewed outcomes'; end if;
          if not whatnext_private.admin_set_retention_hold(v,d,'accounting',true,'Synthetic accounting hold',current_date+30)
            then raise exception 'hold creation failed'; end if;
          update whatnext_private.retention_holds set review_date=current_date-1 where discovery_id=d and released_at is null;
          result:=whatnext_private.admin_erase_account_batch(v,u);
          if result->>'status'<>'pending_retention' or not exists(select 1 from whatnext_private.feedback_events where id=f)
            then raise exception 'hold failed to protect erasure'; end if;
          if not whatnext_private.admin_set_retention_hold(v,d,'accounting',false,null,null)
            then raise exception 'hold release failed'; end if;
          result:=whatnext_private.admin_erase_account_batch(v,u);
          if result->>'status'<>'more' then raise exception 'reviewed erasure did not proceed: %',result; end if;
          result:=whatnext_private.admin_erase_account_batch(v,u);
          if result->>'status'<>'completed' or not exists(select 1 from whatnext_private.case_quotation_refs where case_id=c and discovery_id=d2)
            then raise exception 'reviewed erasure or other subject evidence failed'; end if;
        end $$;
        """)
        denied=self.sql("set role authenticated; select whatnext_private.admin_privacy_case_candidates(gen_random_uuid(),null,null)",check=False)
        self.assertNotEqual(denied.returncode,0)
        denied=self.sql('set role service_role; select * from whatnext_private.privacy_erasure_review_items',check=False)
        self.assertNotEqual(denied.returncode,0)
        denied=self.sql("set role authenticated; select whatnext_private.admin_privacy_review_text(gen_random_uuid(),'case',gen_random_uuid())",check=False)
        self.assertNotEqual(denied.returncode,0)
        denied=self.sql('set role service_role; select * from whatnext_private.privacy_review_text_actions',check=False)
        self.assertNotEqual(denied.returncode,0)

    def test_http_global_rate_limit_and_privileges(self):
        self.sql("""
        do $$ begin
          for n in 1..60 loop
            if not whatnext_private.take_http_allowance('auth_start') then raise exception 'early rate limit'; end if;
          end loop;
          if whatnext_private.take_http_allowance('auth_start') then raise exception 'limit exceeded'; end if;
          if whatnext_private.take_http_allowance('unknown') then raise exception 'unknown route'; end if;
        end $$;
        """)
        denied=self.sql("set role authenticated; select whatnext_private.take_http_allowance('auth_start')",check=False)
        self.assertNotEqual(denied.returncode,0)
        denied=self.sql('set role authenticated; select whatnext_private.admin_overview()',check=False)
        self.assertNotEqual(denied.returncode,0)
        denied=self.sql("set role authenticated; select whatnext_private.admin_update_limits(gen_random_uuid(),1,1,1,1,1,1)",check=False)
        self.assertNotEqual(denied.returncode,0)
        denied=self.sql("set role authenticated; select whatnext_private.admin_set_user_state(gen_random_uuid(),gen_random_uuid(),'admitted','suspended')",check=False)
        self.assertNotEqual(denied.returncode,0)
        denied=self.sql('set role authenticated; select whatnext_private.admin_users()',check=False)
        self.assertNotEqual(denied.returncode,0)
        allowed=self.sql('set role service_role; select whatnext_private.admin_overview() is not null')
        self.assertEqual(allowed.stdout.strip(),'t')

    def test_concurrent_admission_reservation_and_permissions(self):
        users = [str(uuid.uuid4()) for _ in range(8)]
        self.sql("insert into auth.users(id) values " + ','.join("('%s')" % u for u in users))
        self.sql('update whatnext_private.beta_settings set registration_enabled=true, max_admitted=1')
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(lambda u: self.sql("select whatnext_private.admit('%s')" % u), users))
        self.assertEqual(self.sql("select count(*) from whatnext_private.beta_users where status='admitted'").stdout.strip(), '1')
        self.assertEqual(self.sql("select count(*) from whatnext_private.beta_users where status='waiting'").stdout.strip(), '7')
        self.sql("update whatnext_private.beta_settings set max_admitted=8, discovery_enabled=true, financial_exposure_accepted=true, global_daily=1")
        self.sql("select whatnext_private.admit('%s')" % users[0])
        keys = [str(uuid.uuid4()) for _ in users]
        def reserve(pair):
            u, key = pair
            return self.sql("select result from whatnext_private.reserve('%s','%s',decode(repeat('ab',32),'hex'),'test','en')" % (u,key)).stdout.strip()
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(reserve, zip(users, keys)))
        self.assertEqual(results.count('reserved'), 1)
        self.assertEqual(results.count('quota_exhausted'), 7)
        winner = results.index('reserved')
        self.assertEqual(reserve((users[winner],keys[winner])), 'existing')
        conflict = self.sql("select result from whatnext_private.reserve('%s','%s',decode(repeat('cd',32),'hex'),'test','en')" % (users[winner],keys[winner])).stdout.strip()
        self.assertEqual(conflict, 'idempotency_conflict')
        denied = self.sql("set role authenticated; select whatnext_private.admit('%s')" % users[0], check=False)
        self.assertNotEqual(denied.returncode, 0)
        denied = self.sql('set role anon; select * from whatnext_private.discoveries', check=False)
        self.assertNotEqual(denied.returncode, 0)
        allowed = self.sql("set role service_role; select whatnext_private.admit_with_legal('%s',true)" % users[0])
        self.assertEqual(allowed.stdout.strip(), 'admitted')
        self.assertNotEqual(self.sql("set role service_role; select whatnext_private.admit('%s')" % users[0],check=False).returncode,0)
        denied = self.sql('set role service_role; select * from whatnext_private.discoveries', check=False)
        self.assertNotEqual(denied.returncode, 0)
        self.assertEqual(self.sql("select count(*) from whatnext_private.discovery_attempts").stdout.strip(), '1')

    def test_execution_allowances_and_clarification(self):
        user, other, key, lease = (str(uuid.uuid4()) for _ in range(4))
        self.sql("insert into auth.users(id) values ('%s'),('%s')" % (user, other))
        self.sql("update whatnext_private.beta_settings set registration_enabled=true, discovery_enabled=true, financial_exposure_accepted=true, max_admitted=20, global_daily=20")
        self.sql("select whatnext_private.admit('%s')" % user)
        digest = "decode(repeat('ef',32),'hex')"
        row = self.sql("select discovery_id,attempt_id from whatnext_private.reserve('%s','%s',%s,'test','fr')" % (user,key,digest)).stdout.strip()
        discovery, attempt = row.split('|')
        def claim(owner, token):
            return self.sql("select whatnext_private.claim_attempt('%s','%s','%s','%s')" % (owner,discovery,attempt,token)).stdout.strip()
        leases = [str(uuid.uuid4()) for _ in range(4)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            claims = list(pool.map(lambda token: claim(user,token),leases))
        self.assertEqual(claims.count('t'), 1)
        lease = leases[claims.index('t')]
        def stage(name):
            return self.sql("select whatnext_private.consume_stage('%s','%s','%s','%s','%s')" % (user,discovery,attempt,lease,name)).stdout.strip()
        self.assertEqual(stage('search'), 'f')
        self.assertEqual(stage('planning'), 't')
        self.assertEqual(stage('planning'), 'f')
        def report(owner, token, input_tokens, cached):
            return self.sql("select whatnext_private.record_model_usage('%s','%s','%s','%s','planning',%s,40,%s)" %
                            (owner,discovery,attempt,token,input_tokens,cached)).stdout.strip()
        self.assertEqual(report(other,lease,'120','20'),'f')
        self.assertEqual(report(user,str(uuid.uuid4()),'120','20'),'f')
        self.assertEqual(report(user,lease,'120','121'),'f')
        self.assertEqual(report(user,lease,'120','20'),'t')
        self.assertEqual(report(user,lease,'120','20'),'f')
        self.assertEqual(self.sql("select whatnext_private.finish_attempt('%s','%s','%s','%s','clarification')" % (user,discovery,attempt,lease)).stdout.strip(), 't')
        self.assertEqual(self.sql("select coalesce(whatnext_private.continue_discovery('%s','%s',%s)::text,'rejected')" % (other,discovery,digest)).stdout.strip(), 'rejected')
        self.assertEqual(self.sql("select coalesce(whatnext_private.continue_discovery('%s','%s',decode(repeat('aa',32),'hex'))::text,'rejected')" % (user,discovery)).stdout.strip(), 'rejected')
        attempt2 = self.sql("select whatnext_private.continue_discovery('%s','%s',%s)" % (user,discovery,digest)).stdout.strip()
        self.assertEqual(self.sql("select coalesce(whatnext_private.continue_discovery('%s','%s',%s)::text,'rejected')" % (user,discovery,digest)).stdout.strip(), 'rejected')
        self.assertEqual(self.sql("select whatnext_private.claim_attempt('%s','%s','%s','%s')" % (user,discovery,attempt2,lease)).stdout.strip(), 't')
        attempt = attempt2
        self.assertEqual(stage('planning'), 't')
        self.assertEqual(self.sql("select whatnext_private.record_model_usage('%s','%s','%s','%s','planning',null,null,null)" % (user,discovery,attempt,lease)).stdout.strip(),'t')
        self.assertEqual(self.sql("select count(*) from whatnext_private.model_usage_reports where attempt_id='%s' and input_tokens is null and output_tokens is null" % attempt).stdout.strip(),'1')
        self.assertNotEqual(self.sql('set role authenticated; select * from whatnext_private.model_usage_reports',check=False).returncode,0)
        self.assertEqual([stage('search') for _ in range(4)], ['t','t','t','f'])
        self.assertEqual(stage('assessment'), 't')
        self.assertEqual(stage('assessment'), 'f')
        self.assertEqual(self.sql("select whatnext_private.finish_attempt('%s','%s','%s','%s','clarification')" % (user,discovery,attempt,lease)).stdout.strip(), 'f')
        self.assertEqual(self.sql("select cardinality(whatnext_private.complete_with_refs('%s','%s','%s','%s',array['novelty_unverified']))" % (user,discovery,attempt,lease)).stdout.strip(), '1')
        self.assertEqual(self.sql("select count(*) from whatnext_private.recommendation_refs where discovery_id='%s'" % discovery).stdout.strip(), '1')

    def test_execution_signal_concurrent_deduplication(self):
        users=[str(uuid.uuid4()) for _ in range(2)]
        self.sql("insert into auth.users(id) values " + ','.join("('%s')" % u for u in users))
        self.sql('update whatnext_private.beta_settings set registration_enabled=true, discovery_enabled=true, financial_exposure_accepted=true, max_admitted=100, global_daily=100, global_monthly=1000')
        executions=[]
        for user in users:
            self.assertEqual(self.sql("select whatnext_private.admit('%s')" % user).stdout.strip(),'admitted')
            discovery,attempt=self.sql("select discovery_id,attempt_id from whatnext_private.reserve('%s','%s',decode(repeat('aa',32),'hex'),'signal-concurrent','en')" % (user,uuid.uuid4())).stdout.strip().split('|')
            lease=str(uuid.uuid4())
            self.assertEqual(self.sql("select whatnext_private.claim_attempt('%s','%s','%s','%s')" % (user,discovery,attempt,lease)).stdout.strip(),'t')
            for stage in ('planning','search','assessment'):
                self.assertEqual(self.sql("select whatnext_private.consume_stage('%s','%s','%s','%s','%s')" % (user,discovery,attempt,lease,stage)).stdout.strip(),'t')
            executions.append((user,discovery,attempt,lease))
        def finish(args):
            return self.sql("select cardinality(whatnext_private.complete_with_investigation_signals('%s','%s','%s','%s',array['novelty_unverified'],array[false],1,1,1))" % args).stdout.strip()
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(finish,executions)),['1','1'])
        for trigger,table in [('quotation_validation_failure','case_quotation_refs'),('inconsistent_source_metadata','case_execution_signal_refs'),('repeated_recommendation_reference','case_execution_signal_refs')]:
            rows=self.sql("select count(distinct c.id),count(r.discovery_id) from whatnext_private.investigation_cases c join whatnext_private.%s r on r.case_id=c.id where c.engine_version='signal-concurrent' and c.trigger_code='%s'" % (table,trigger)).stdout.strip()
            self.assertEqual(rows,'1|2')
        rows=self.sql("select count(distinct c.id),count(r.recommendation_id) from whatnext_private.investigation_cases c join whatnext_private.case_source_refs r on r.case_id=c.id where c.engine_version='signal-concurrent' and c.trigger_code='missing_source_date'").stdout.strip()
        self.assertEqual(rows,'1|2')

    def test_short_result_counts_create_no_investigation(self):
        self.sql('update whatnext_private.beta_settings set registration_enabled=true, discovery_enabled=true, financial_exposure_accepted=true, max_admitted=100, global_daily=100, global_monthly=1000')
        for count in (0,1,2):
            user,key,lease=(str(uuid.uuid4()) for _ in range(3))
            self.sql("insert into auth.users(id) values ('%s')" % user)
            self.assertEqual(self.sql("select whatnext_private.admit('%s')" % user).stdout.strip(),'admitted')
            discovery,attempt=self.sql("select discovery_id,attempt_id from whatnext_private.reserve('%s','%s',decode(repeat('aa',32),'hex'),'short-results','en')" % (user,key)).stdout.strip().split('|')
            self.assertEqual(self.sql("select whatnext_private.claim_attempt('%s','%s','%s','%s')" % (user,discovery,attempt,lease)).stdout.strip(),'t')
            for stage in ('planning','search','assessment'):
                self.assertEqual(self.sql("select whatnext_private.consume_stage('%s','%s','%s','%s','%s')" % (user,discovery,attempt,lease,stage)).stdout.strip(),'t')
            query="select cardinality(whatnext_private.complete_with_investigation_signals('%s','%s','%s','%s',array_fill('novelty_unverified'::text,array[%d]),array_fill(true,array[%d]),0,0,0))" % (user,discovery,attempt,lease,count,count)
            self.assertEqual(self.sql(query).stdout.strip(),str(count))
        self.assertEqual(self.sql("select count(*) from whatnext_private.investigation_cases where engine_version='short-results'").stdout.strip(),'0')

    def test_timezone_and_expired_lease(self):
        self.sql("""
        do $$
        declare u uuid := gen_random_uuid(); k uuid := gen_random_uuid(); l uuid := gen_random_uuid();
          d uuid; a uuid; ok boolean;
        begin
          if (timestamptz '2026-03-29 00:30:00+00' at time zone 'Europe/Paris')::date <> date '2026-03-29'
             or (timestamptz '2026-10-25 01:30:00+00' at time zone 'Europe/Paris')::date <> date '2026-10-25'
             or (timestamptz '2026-12-31 23:30:00+00' at time zone 'Europe/Paris')::date <> date '2027-01-01' then
            raise exception 'timezone boundary';
          end if;
          -- Test both sides of each 2026 DST transition and local midnight,
          -- including a month boundary. The repeated autumn hour must not
          -- change the quota day or month.
          if exists (
            select 1 from (values
              (timestamptz '2026-03-28 22:59:59+00', timestamp '2026-03-28 23:59:59'),
              (timestamptz '2026-03-28 23:00:00+00', timestamp '2026-03-29 00:00:00'),
              (timestamptz '2026-03-29 00:59:59+00', timestamp '2026-03-29 01:59:59'),
              (timestamptz '2026-03-29 01:00:00+00', timestamp '2026-03-29 03:00:00'),
              (timestamptz '2026-10-25 00:30:00+00', timestamp '2026-10-25 02:30:00'),
              (timestamptz '2026-10-25 01:30:00+00', timestamp '2026-10-25 02:30:00'),
              (timestamptz '2026-10-31 22:59:59+00', timestamp '2026-10-31 23:59:59'),
              (timestamptz '2026-10-31 23:00:00+00', timestamp '2026-11-01 00:00:00')
            ) as boundary(utc_time,expected_local)
            where (utc_time at time zone 'Europe/Paris') <> expected_local
               or date_trunc('month',utc_time at time zone 'Europe/Paris')::date
                  <> date_trunc('month',expected_local)::date
          ) then raise exception 'Paris DST or rollover conversion'; end if;
          insert into auth.users(id) values(u);
          update whatnext_private.beta_settings set registration_enabled=true, discovery_enabled=true, financial_exposure_accepted=true, max_admitted=30,global_daily=30;
          perform whatnext_private.admit(u);
          select discovery_id,attempt_id into d,a from whatnext_private.reserve(u,k,decode(repeat('aa',32),'hex'),'test','en');
          ok := whatnext_private.claim_attempt(u,d,a,l);
          if not ok then raise exception 'claim failed'; end if;
          ok := whatnext_private.consume_stage(u,d,a,l,'planning');
          if not ok then raise exception 'planning failed'; end if;
          update whatnext_private.discovery_attempts set lease_expires_at=clock_timestamp()-interval '1 second' where id=a;
          if whatnext_private.consume_stage(u,d,a,l,'search') then raise exception 'expired lease accepted'; end if;
          perform whatnext_private.reconcile_expired();
          if not exists(select 1 from whatnext_private.discoveries where id=d and state='interrupted' and usage_status='uncertain') then
            raise exception 'uncertain usage not retained';
          end if;
          u := gen_random_uuid(); k := gen_random_uuid();
          insert into auth.users(id) values(u);
          perform whatnext_private.admit(u);
          select discovery_id,attempt_id into d,a from whatnext_private.reserve(u,k,decode(repeat('aa',32),'hex'),'test','en');
          update whatnext_private.discovery_attempts set created_at=clock_timestamp()-interval '4 minutes' where id=a;
          perform whatnext_private.reconcile_expired();
          if not exists(select 1 from whatnext_private.discoveries where id=d and state='interrupted' and usage_status='uncertain') then
            raise exception 'abandoned reservation not reconciled';
          end if;
        end $$;
        """)

    def test_reconciliation_skips_locked_discovery_and_preserves_usage(self):
        user, other, first, second = (str(uuid.uuid4()) for _ in range(4))
        self.sql("""
          insert into auth.users(id) values ('%s'),('%s');
          insert into whatnext_private.beta_users(user_id,status) values ('%s','admitted'),('%s','admitted');
          insert into whatnext_private.discoveries(id,user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state,planning_calls,usage_status)
            values ('%s','%s',gen_random_uuid(),decode(repeat('ab',32),'hex'),current_date,date_trunc('month',current_date)::date,'test','en','running',1,'uncertain'),
                   ('%s','%s',gen_random_uuid(),decode(repeat('ab',32),'hex'),current_date,date_trunc('month',current_date)::date,'test','en','reserved',0,'reserved');
          insert into whatnext_private.discovery_attempts(discovery_id,sequence,planning_allowance,assessment_allowance,search_allowance,state,planning_calls,lease_expires_at,created_at)
            values ('%s',1,1,1,3,'running',1,clock_timestamp()-interval '1 minute',clock_timestamp()-interval '4 minutes'),
                   ('%s',1,1,1,3,'reserved',0,null,clock_timestamp()-interval '4 minutes');
        """ % (user,other,user,other,first,user,second,other,first,second))
        lock_sql="begin; select id from whatnext_private.discoveries where id='%s' for update; select pg_advisory_xact_lock(296293); select pg_sleep(6); commit;" % first
        process=subprocess.Popen(['docker','exec','-i',CONTAINER,'psql','-X','-qAt','-v','ON_ERROR_STOP=1','-U','postgres','-d',self.database],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True)
        process.stdin.write(lock_sql);process.stdin.close()
        try:
            for _ in range(30):
                if self.sql('select pg_try_advisory_lock(296293)').stdout.strip()=='f': break
                time.sleep(.1)
            else: self.fail('fixture did not acquire discovery lock')
            self.sql("set statement_timeout='2s'; select whatnext_private.reconcile_expired()")
            self.assertEqual(self.sql("select state||'|'||usage_status||'|'||planning_calls from whatnext_private.discoveries where id='%s'" % first).stdout.strip(),'running|uncertain|1')
            self.assertEqual(self.sql("select state||'|'||usage_status from whatnext_private.discoveries where id='%s'" % second).stdout.strip(),'interrupted|uncertain')
        finally:
            process.wait(timeout=15)
            if process.returncode: self.fail(process.stderr.read())
            process.stderr.close()
        self.sql('select whatnext_private.reconcile_expired()')
        self.assertEqual(self.sql("select state||'|'||usage_status||'|'||planning_calls from whatnext_private.discoveries where id='%s'" % first).stdout.strip(),'interrupted|uncertain|1')

    def test_quota_day_and_month_attribution(self):
        self.sql("""
        do $$
        declare u uuid := gen_random_uuid(); v uuid := gen_random_uuid();
          day_value date := (clock_timestamp() at time zone 'Europe/Paris')::date;
          month_value date := date_trunc('month',day_value::timestamp)::date;
          d uuid; result_value text;
        begin
          insert into auth.users(id) values(u),(v);
          update whatnext_private.beta_settings set registration_enabled=true, discovery_enabled=true,
            financial_exposure_accepted=true, max_admitted=100, user_daily=1, user_monthly=100,
            global_daily=1000, global_monthly=1000, quota_timezone='Europe/Paris';
          perform whatnext_private.admit(u); perform whatnext_private.admit(v);
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state)
            values(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),day_value-1,
                   date_trunc('month',(day_value-1)::timestamp)::date,'test','en','completed');
          select result,discovery_id into result_value,d from whatnext_private.reserve(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),'test','en');
          if result_value <> 'reserved' then raise exception 'previous day counted against daily quota: %',result_value; end if;
          if not exists(select 1 from whatnext_private.discoveries where id=d and quota_day=day_value and quota_month=month_value) then
            raise exception 'reservation attributed to wrong period';
          end if;
          update whatnext_private.discoveries set state='completed' where id=d;
          select result into result_value from whatnext_private.reserve(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),'test','en');
          if result_value <> 'quota_exhausted' then raise exception 'daily quota not enforced: %',result_value; end if;
          update whatnext_private.beta_settings set user_daily=100,user_monthly=1;
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state)
            values(v,gen_random_uuid(),decode(repeat('ab',32),'hex'),month_value-1,
                   (month_value-interval '1 month')::date,'test','en','completed');
          select result,discovery_id into result_value,d from whatnext_private.reserve(v,gen_random_uuid(),decode(repeat('ab',32),'hex'),'test','en');
          if result_value <> 'reserved' then raise exception 'previous month counted against monthly quota: %',result_value; end if;
          update whatnext_private.discoveries set state='completed' where id=d;
          select result into result_value from whatnext_private.reserve(v,gen_random_uuid(),decode(repeat('ab',32),'hex'),'test','en');
          if result_value <> 'quota_exhausted' then raise exception 'monthly quota not enforced: %',result_value; end if;
        end $$;
        """)

    def test_global_daily_and_monthly_boundaries(self):
        self.sql("""
        do $$
        declare u uuid:=gen_random_uuid(); v uuid:=gen_random_uuid(); d uuid; verdict text;
          day_value date:=(clock_timestamp() at time zone 'Europe/Paris')::date;
          month_value date:=date_trunc('month',day_value::timestamp)::date;
          daily_count integer; monthly_count integer;
        begin
          insert into auth.users(id) values(u),(v);
          select count(*) into daily_count from whatnext_private.discoveries where quota_day=day_value;
          select count(*) into monthly_count from whatnext_private.discoveries where quota_month=month_value;
          update whatnext_private.beta_settings set registration_enabled=true, discovery_enabled=true,
            financial_exposure_accepted=true, max_admitted=100, user_daily=1000,user_monthly=1000,
            global_daily=daily_count+1,global_monthly=monthly_count+10,quota_timezone='Europe/Paris';
          perform whatnext_private.admit(u); perform whatnext_private.admit(v);
          select result,discovery_id into verdict,d from whatnext_private.reserve(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),'global-boundary','en');
          if verdict<>'reserved' then raise exception 'last daily slot rejected: %',verdict; end if;
          update whatnext_private.discoveries set state='completed' where id=d;
          select result into verdict from whatnext_private.reserve(v,gen_random_uuid(),decode(repeat('ab',32),'hex'),'global-boundary','en');
          if verdict<>'quota_exhausted' then raise exception 'global daily limit bypassed: %',verdict; end if;
          update whatnext_private.beta_settings set global_daily=daily_count+10,global_monthly=monthly_count+1;
          select result into verdict from whatnext_private.reserve(v,gen_random_uuid(),decode(repeat('ab',32),'hex'),'global-boundary','en');
          if verdict<>'quota_exhausted' then raise exception 'global monthly limit bypassed: %',verdict; end if;
        end $$;
        """)

    def test_legal_admission_gate_keeps_existing_access_without_promoting(self):
        admitted,waiting,new_user=(str(uuid.uuid4()) for _ in range(3))
        self.sql("insert into auth.users(id) values ('%s'),('%s'),('%s')" % (admitted,waiting,new_user))
        self.sql("insert into whatnext_private.beta_users(user_id,auth_user_id,status) values ('%s','%s','admitted'),('%s','%s','waiting')" % (admitted,admitted,waiting,waiting))
        self.sql('update whatnext_private.beta_settings set registration_enabled=true,max_admitted=1000')
        self.assertEqual(self.sql("set role service_role; select whatnext_private.admit_with_legal('%s',false)" % admitted).stdout.strip(),'admitted')
        self.assertEqual(self.sql("set role service_role; select whatnext_private.admit_with_legal('%s',false)" % waiting).stdout.strip(),'waiting')
        self.assertEqual(self.sql("set role service_role; select whatnext_private.admit_with_legal('%s',false)" % new_user).stdout.strip(),'legal_unavailable')
        self.assertEqual(self.sql("select count(*) from whatnext_private.beta_users where user_id='%s'" % new_user).stdout.strip(),'0')
        self.assertEqual(self.sql("set role service_role; select whatnext_private.admit_with_legal('%s',true)" % waiting).stdout.strip(),'admitted')
        self.assertNotEqual(self.sql("set role authenticated; select whatnext_private.admit_with_legal('%s',true)" % new_user,check=False).returncode,0)

    def test_shutdown_stops_each_provider_stage(self):
        self.sql("""
        do $$
        declare u uuid := gen_random_uuid(); d uuid; a uuid; l uuid := gen_random_uuid();
        begin
          insert into auth.users(id) values(u);
          update whatnext_private.beta_settings set registration_enabled=true, discovery_enabled=true,
            financial_exposure_accepted=true, max_admitted=100, user_daily=100,user_monthly=100,
            global_daily=1000,global_monthly=1000;
          perform whatnext_private.admit(u);
          select discovery_id,attempt_id into d,a from whatnext_private.reserve(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),'test','en');
          if not whatnext_private.claim_attempt(u,d,a,l) then raise exception 'claim failed'; end if;
          update whatnext_private.beta_settings set discovery_enabled=false;
          if whatnext_private.consume_stage(u,d,a,l,'planning') then raise exception 'planning passed shutdown'; end if;
          update whatnext_private.beta_settings set discovery_enabled=true;
          if not whatnext_private.consume_stage(u,d,a,l,'planning') then raise exception 'planning failed'; end if;
          update whatnext_private.beta_settings set financial_exposure_accepted=false;
          if whatnext_private.consume_stage(u,d,a,l,'search') then raise exception 'search passed shutdown'; end if;
          update whatnext_private.beta_settings set financial_exposure_accepted=true;
          if not whatnext_private.consume_stage(u,d,a,l,'search') then raise exception 'search failed'; end if;
          update whatnext_private.beta_settings set discovery_enabled=false;
          if whatnext_private.consume_stage(u,d,a,l,'assessment') then raise exception 'assessment passed shutdown'; end if;
          if not exists(select 1 from whatnext_private.discoveries where id=d and planning_calls=1 and search_calls=1 and assessment_calls=0) then
            raise exception 'blocked stage changed accounting';
          end if;
        end $$;
        """)

    def test_feedback_ownership_and_current_values(self):
        self.sql("""
        do $$
        declare u uuid := gen_random_uuid(); v uuid := gen_random_uuid(); d uuid; r uuid;
          k uuid := gen_random_uuid(); e uuid; e2 uuid;
        begin
          insert into auth.users(id) values(u),(v);
          insert into whatnext_private.beta_users(user_id,status) values(u,'admitted'),(v,'admitted');
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state)
            values(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),current_date,date_trunc('month',current_date)::date,'test','en','completed') returning id into d;
          insert into whatnext_private.recommendation_refs(discovery_id) values(d) returning id into r;
          e := whatnext_private.record_feedback(u,d,r,'reason','valuable',null,k);
          if e is null or e <> whatnext_private.record_feedback(u,d,r,'reason','valuable',null,k) then raise exception 'idempotency'; end if;
          if whatnext_private.record_feedback(v,d,r,'reason','valuable',null,gen_random_uuid()) is not null then raise exception 'cross-user'; end if;
          if whatnext_private.record_feedback(u,d,gen_random_uuid(),'reason','valuable',null,gen_random_uuid()) is not null then raise exception 'fabricated ref'; end if;
          if whatnext_private.record_feedback(u,d,r,'reason','valuable',repeat('x',501),gen_random_uuid()) is not null then raise exception 'comment bound'; end if;
          e2 := whatnext_private.record_feedback(u,d,r,'reason','not_relevant',null,gen_random_uuid());
          if e2 is null or (select count(*) from whatnext_private.feedback_current where discovery_id=d) <> 1
             or (select count(*) from whatnext_private.feedback_events where discovery_id=d) <> 2 then raise exception 'current/history'; end if;
          perform whatnext_private.record_feedback(u,d,r,'reason','not_relevant',null,gen_random_uuid());
          if (select count(*) from whatnext_private.investigation_cases where investigator='relevance' and trigger_code='relevance_concern' and engine_version='test') <> 1
             or (select count(*) from whatnext_private.case_feedback_refs f join whatnext_private.investigation_cases c on c.id=f.case_id
                 where c.investigator='relevance' and c.trigger_code='relevance_concern' and c.engine_version='test') <> 2
             or exists(select 1 from whatnext_private.investigation_cases where investigator='relevance' and (hypothesis is not null or human_validated or review_status<>'open')) then
             raise exception 'signal deduplication or review boundary'; end if;
          perform whatnext_private.record_feedback(u,d,null,'feasibility','2',null,gen_random_uuid());
          perform whatnext_private.record_feedback(u,d,null,'feasibility','1',null,gen_random_uuid());
          perform whatnext_private.record_feedback(u,d,null,'feasibility','3',null,gen_random_uuid());
          if (select count(*) from whatnext_private.investigation_cases where trigger_code='low_feasibility' and engine_version='test') <> 1
             or (select count(*) from whatnext_private.case_feedback_refs f join whatnext_private.investigation_cases c on c.id=f.case_id
                 where c.trigger_code='low_feasibility' and c.engine_version='test') <> 2
             or exists(select 1 from whatnext_private.investigation_cases where trigger_code='low_feasibility' and (hypothesis is not null or human_validated or review_status<>'open')) then
             raise exception 'feasibility signal or review boundary'; end if;
        end $$;
        """)

    def test_feedback_validation_and_denominator_deltas(self):
        self.sql("""
        do $$
        declare u uuid:=gen_random_uuid(); v uuid:=gen_random_uuid(); d uuid; d2 uuid; r uuid;
          k uuid:=gen_random_uuid(); e uuid; before_data jsonb; after_data jsonb; metric text;
        begin
          before_data:=whatnext_private.admin_overview()->'feedback';
          insert into auth.users(id) values(u),(v);
          insert into whatnext_private.beta_users(user_id,status) values(u,'admitted'),(v,'admitted');
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state)
            values(u,gen_random_uuid(),decode(repeat('ab',32),'hex'),current_date,date_trunc('month',current_date)::date,'feedback-matrix','en','completed') returning id into d;
          insert into whatnext_private.discoveries(user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state)
            values(v,gen_random_uuid(),decode(repeat('ab',32),'hex'),current_date,date_trunc('month',current_date)::date,'feedback-matrix','en','completed') returning id into d2;
          insert into whatnext_private.recommendation_refs(discovery_id) values(d) returning id into r;
          if whatnext_private.record_feedback(u,gen_random_uuid(),null,'usefulness','4',null,gen_random_uuid()) is not null
             or whatnext_private.record_feedback(v,d,null,'usefulness','4',null,gen_random_uuid()) is not null
             or whatnext_private.record_feedback(u,d2,r,'reason','valuable',null,gen_random_uuid()) is not null
             or whatnext_private.record_feedback(u,d,r,'reason','not_a_reason',null,gen_random_uuid()) is not null
             or whatnext_private.record_feedback(u,d,null,'reason','valuable',null,gen_random_uuid()) is not null
             or whatnext_private.record_feedback(u,d,null,'usefulness','6',null,gen_random_uuid()) is not null
             or whatnext_private.record_feedback(u,d,null,'usefulness','4',repeat('x',501),gen_random_uuid()) is not null then
            raise exception 'invalid feedback accepted';
          end if;
          e:=whatnext_private.record_feedback(u,d,null,'usefulness','4',repeat('x',500),k);
          if e is null or e<>whatnext_private.record_feedback(u,d,null,'usefulness','4',repeat('x',500),k)
             or whatnext_private.record_feedback(u,d,null,'usefulness','5',null,k) is not null then
            raise exception 'feedback idempotency or comment boundary';
          end if;
          if whatnext_private.record_feedback(u,d,null,'usefulness','5',null,gen_random_uuid()) is null then raise exception 'feedback update failed'; end if;
          if (select count(*) from whatnext_private.feedback_events where discovery_id=d)<>2
             or (select count(*) from whatnext_private.feedback_current where discovery_id=d and event_type='usefulness')<>1 then
            raise exception 'event history/current mismatch';
          end if;
          after_data:=whatnext_private.admin_overview()->'feedback';
          for metric in select unnest(array['usefulness','relevance','novelty','feasibility','actionability']) loop
            if (after_data->metric->>'eligible')::int-(before_data->metric->>'eligible')::int<>2
               or (after_data->metric->>'responses')::int-(before_data->metric->>'responses')::int<>(case when metric='usefulness' then 1 else 0 end)
               or (after_data->metric->>'missing')::int-(before_data->metric->>'missing')::int<>(case when metric='usefulness' then 1 else 2 end) then
              raise exception 'incorrect denominator for %',metric;
            end if;
          end loop;
        end $$;
        """)

    def test_vertical_flow_with_verified_auth_boundary_and_real_ledger(self):
        # This test-only adapter transports fixed, validated fixtures through
        # psql inside the isolated container; production uses the parameterized
        # psycopg adapter. No test authentication route is added to the app.
        test = self
        class TestLedger(beta_ledger.Ledger):
            def __init__(self): self.admission_legal_approved=True
            def _call(self, sql, args):
                def literal(value):
                    if value is None: return 'null'
                    if isinstance(value,bytes): return "decode('%s','hex')" % value.hex()
                    if isinstance(value,list):
                        cast='boolean[]' if value and all(isinstance(x,bool) for x in value) else 'text[]'
                        return 'array['+','.join(literal(x) for x in value)+']::'+cast
                    value=str(value)
                    if not re.fullmatch(r'[a-zA-Z0-9_-]+',value): raise AssertionError('unsafe fixture')
                    return "'%s'" % value
                for arg in args: sql=sql.replace('%s',literal(arg),1)
                output=test.sql(sql).stdout.strip()
                values=output.split('|')
                def convert(value):
                    if value=='': return None
                    if value=='t': return True
                    if value=='f': return False
                    if value.startswith('{') and value.endswith('}'): return value[1:-1].split(',') if value!='{}' else []
                    return value
                return tuple(convert(value) for value in values)
        user=str(uuid.uuid4()); key=str(uuid.uuid4())
        self.sql("insert into auth.users(id) values ('%s')" % user)
        self.sql('update whatnext_private.beta_settings set registration_enabled=true, discovery_enabled=true, financial_exposure_accepted=true, max_admitted=40, global_daily=40, user_daily=1, user_monthly=10')
        auth={'id':user,'email_confirmed_at':'2026-01-01T00:00:00Z',
              'identities':[{'provider':'google','identity_data':{'email_verified':True}}]}
        transport=httpx.MockTransport(lambda request:httpx.Response(200,json=auth))
        def verify(token): return beta_identity.verified_google_user('https://project.supabase.co','fixture-key',token,transport=transport)
        quote='The synthetic scheduling service supports appointment reminders for clinics.'
        calls=[]
        def model(prompt,schema,timeout):
            calls.append('model')
            if schema is online.PLAN: return {'understanding':'Synthetic project','clarifications':[],'queries':['recent synthetic scheduling research']}
            item={name:'Unknown' for name in online.ITEM['properties']}
            item.update(innovation='Synthetic service',project_area='Scheduling',classification='concrete_ai_development',
                        novelty_status='novelty_unverified',source_id='1',source_quote=quote)
            return {'recommendations':[item]}
        def search(query,timeout):
            calls.append('search'); return {'results':[{'url':'https://example.com/evidence','content':quote}]}
        ledger=TestLedger()
        args=dict(access_token='fixture',request={'processing_acknowledged':True,'project':'A synthetic clinic requires scheduling support.','idempotency_key':key},
                  identity=verify,ledger=ledger,model=model,search=search,digest_key=b'x'*32,engine_version='fixture')
        result=beta_workflow.execute(**args)
        discovery=result['discovery_id']; ref=result['recommendations'][0]['recommendation_id']
        self.assertEqual(calls,['model','search','model'])
        event=ledger.feedback(user,discovery,ref,'reason','valuable',None,str(uuid.uuid4()))
        self.assertTrue(event)
        self.assertIsNone(ledger.feedback(str(uuid.uuid4()),discovery,ref,'reason','valuable',None,str(uuid.uuid4())))
        self.assertIsNone(ledger.feedback(user,discovery,str(uuid.uuid4()),'reason','valuable',None,str(uuid.uuid4())))
        with self.assertRaises(beta_workflow.Rejected): beta_workflow.execute(**args)
        invalid_transport=httpx.MockTransport(lambda request:httpx.Response(401,json={}))
        invalid_args={**args,'identity':lambda token:beta_identity.verified_google_user('https://project.supabase.co','fixture-key',token,transport=invalid_transport)}
        with self.assertRaises(beta_workflow.Rejected): beta_workflow.execute(**invalid_args)
        exhausted_args={**args,'request':{**args['request'],'idempotency_key':str(uuid.uuid4())}}
        with self.assertRaisesRegex(beta_workflow.Rejected,'quota_exhausted'): beta_workflow.execute(**exhausted_args)
        self.assertEqual(calls,['model','search','model'])
        self.assertEqual(self.sql("select state||'|'||usage_status from whatnext_private.discoveries where id='%s'" % discovery).stdout.strip(),'completed|uncertain')
