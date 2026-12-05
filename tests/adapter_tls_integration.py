"""Run only against the dedicated disposable TLS PostgreSQL test container."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import unittest
import uuid

import psycopg
import httpx

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'deploy/vercel_demo'))
from beta_ledger import Ledger
import beta_workflow
import beta_identity
import online

DSN='host=beta-db dbname=postgres user=postgres sslrootcert=/cert/server.crt application_name=whatnext_adapter_test'


class ProductionAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with psycopg.connect(DSN,sslmode='verify-full',autocommit=True) as conn:
            conn.execute('create role anon; create role authenticated; create role service_role; create schema auth; create table auth.users(id uuid primary key)')
            for path in sorted((ROOT/'supabase/migrations').glob('*.sql')):
                conn.execute(path.read_text(encoding='utf-8'),prepare=False)
            conn.execute('update whatnext_private.beta_settings set registration_enabled=true, discovery_enabled=true, financial_exposure_accepted=true, max_admitted=8, global_daily=1')
            cls.users=[uuid.uuid4() for _ in range(4)]
            for user in cls.users: conn.execute('insert into auth.users(id) values(%s)',(user,))
        cls.ledger=Ledger(DSN)

    def test_actual_adapter_transactions_tls_concurrency_and_failure(self):
        for user in self.users: self.assertEqual(self.ledger.admit(user),'admitted')
        keys=[uuid.uuid4() for _ in self.users]
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(lambda pair:self.ledger.reserve(pair[0],pair[1],b'x'*32,'fixture','en'),zip(self.users,keys)))
        self.assertEqual([x[0] for x in results].count('reserved'),1)
        self.assertEqual([x[0] for x in results].count('quota_exhausted'),3)
        winner=next(i for i,row in enumerate(results) if row[0]=='reserved')
        self.assertEqual(self.ledger.reserve(self.users[winner],keys[winner],b'x'*32,'fixture','en')[0],'existing')
        with self.assertRaises(psycopg.Error): self.ledger.admit("not-a-uuid'); DROP SCHEMA auth CASCADE; --")
        with psycopg.connect(DSN,sslmode='verify-full') as conn:
            self.assertEqual(conn.execute('select count(*) from auth.users').fetchone()[0],4)
            try:
                with conn.transaction():
                    conn.execute('update whatnext_private.beta_settings set global_daily=19')
                    raise RuntimeError('force rollback')
            except RuntimeError: pass
            self.assertEqual(conn.execute('select global_daily from whatnext_private.beta_settings').fetchone()[0],1)
            count=conn.execute("select count(*) from pg_stat_activity where application_name='whatnext_adapter_test' and pid<>pg_backend_pid()").fetchone()[0]
            self.assertEqual(count,0)
        with self.assertRaises(psycopg.Error):
            Ledger(DSN.replace('/cert/server.crt','/dev/null')).admit(self.users[0])

    def test_vertical_flow_uses_actual_adapter(self):
        user=uuid.uuid4()
        with psycopg.connect(DSN,sslmode='verify-full') as conn:
            conn.execute('insert into auth.users(id) values(%s)',(user,))
            conn.execute('update whatnext_private.beta_settings set max_admitted=20,global_daily=20')
        auth={'id':str(user),'email_confirmed_at':'2026-01-01T00:00:00Z',
              'identities':[{'provider':'google','identity_data':{'email_verified':True}}]}
        transport=httpx.MockTransport(lambda request:httpx.Response(200,json=auth))
        verify=lambda token:beta_identity.verified_google_user('https://project.supabase.co','fixture-key',token,transport=transport)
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
        args=dict(access_token='fixture',request={'processing_acknowledged':True,'project':'A synthetic clinic requires scheduling support.','idempotency_key':str(uuid.uuid4())},
                  identity=verify,ledger=self.ledger,model=model,search=search,digest_key=b'x'*32,engine_version='fixture')
        result=beta_workflow.execute(**args)
        ref=result['recommendations'][0]['recommendation_id']; discovery=result['discovery_id']
        self.assertIsNotNone(self.ledger.feedback(user,discovery,ref,'reason','valuable',None,uuid.uuid4()))
        self.assertIsNone(self.ledger.feedback(uuid.uuid4(),discovery,ref,'reason','valuable',None,uuid.uuid4()))
        with self.assertRaises(beta_workflow.Rejected): beta_workflow.execute(**args)
        self.assertEqual(calls,['model','search','model'])


if __name__=='__main__': unittest.main(verbosity=2)
