"""Integration checks against a disposable PostgreSQL container, never production.

Run with NEXTWISE_BETA_TEST_CONTAINER naming a disposable container. The test
creates and destroys a dedicated database inside that container.
"""
import concurrent.futures
import os
from pathlib import Path
import subprocess
import unittest
import uuid

CONTAINER = os.environ.get('NEXTWISE_BETA_TEST_CONTAINER')
MIGRATIONS = sorted((Path(__file__).resolve().parents[1] / 'supabase/migrations').glob('*.sql'))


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
        allowed = self.sql("set role service_role; select whatnext_private.admit('%s')" % users[0])
        self.assertEqual(allowed.stdout.strip(), 'admitted')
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
        self.assertEqual(self.sql("select whatnext_private.finish_attempt('%s','%s','%s','%s','clarification')" % (user,discovery,attempt,lease)).stdout.strip(), 't')
        self.assertEqual(self.sql("select coalesce(whatnext_private.continue_discovery('%s','%s',%s)::text,'rejected')" % (other,discovery,digest)).stdout.strip(), 'rejected')
        self.assertEqual(self.sql("select coalesce(whatnext_private.continue_discovery('%s','%s',decode(repeat('aa',32),'hex'))::text,'rejected')" % (user,discovery)).stdout.strip(), 'rejected')
        attempt2 = self.sql("select whatnext_private.continue_discovery('%s','%s',%s)" % (user,discovery,digest)).stdout.strip()
        self.assertEqual(self.sql("select coalesce(whatnext_private.continue_discovery('%s','%s',%s)::text,'rejected')" % (user,discovery,digest)).stdout.strip(), 'rejected')
        self.assertEqual(self.sql("select whatnext_private.claim_attempt('%s','%s','%s','%s')" % (user,discovery,attempt2,lease)).stdout.strip(), 't')
        attempt = attempt2
        self.assertEqual(stage('planning'), 't')
        self.assertEqual([stage('search') for _ in range(4)], ['t','t','t','f'])
        self.assertEqual(stage('assessment'), 't')
        self.assertEqual(stage('assessment'), 'f')
        self.assertEqual(self.sql("select whatnext_private.finish_attempt('%s','%s','%s','%s','clarification')" % (user,discovery,attempt,lease)).stdout.strip(), 'f')
        self.assertEqual(self.sql("select cardinality(whatnext_private.complete_with_refs('%s','%s','%s','%s',array['novelty_unverified']))" % (user,discovery,attempt,lease)).stdout.strip(), '1')
        self.assertEqual(self.sql("select count(*) from whatnext_private.recommendation_refs where discovery_id='%s'" % discovery).stdout.strip(), '1')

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
        end $$;
        """)
