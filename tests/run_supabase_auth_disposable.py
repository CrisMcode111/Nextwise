"""Exercise real Supabase Auth against disposable, network-isolated PostgreSQL.

This does not test hosted Supabase, Google OAuth, TLS or hosted role grants.
All identities, keys and data are synthetic; no ports are published.
"""
import base64
import hashlib
import hmac
import json
from pathlib import Path
import subprocess
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
tag = 'whatnext-auth-' + uuid.uuid4().hex[:12]
network, db, auth, client = (tag + suffix for suffix in ('-net', '-db', '-auth', '-client'))
secret = 'synthetic-only-local-jwt-secret-at-least-32-characters'


def docker(*args, **kwargs):
    return subprocess.run(['docker', *args], check=True, **kwargs)


def sql(statement):
    result = docker('exec', '-i', db, 'psql', '-X', '-qAt', '-v', 'ON_ERROR_STOP=1',
                    '-U', 'postgres', '-d', 'postgres', input=statement,
                    text=True, capture_output=True)
    return result.stdout.strip()


def signed_token(claims):
    def b64(data): return base64.urlsafe_b64encode(data).rstrip(b'=')
    head = b64(json.dumps({'alg': 'HS256', 'typ': 'JWT'}, separators=(',', ':')).encode())
    body = b64(json.dumps(claims, separators=(',', ':')).encode())
    content = head + b'.' + body
    return (content + b'.' + b64(hmac.new(secret.encode(), content, hashlib.sha256).digest())).decode()


def token():
    return signed_token({'role':'service_role','iss':'supabase','exp':int(time.time())+600})


HTTP = r'''
import json,sys,urllib.request,urllib.error
method,path,payload,bearer=sys.argv[1:]
headers={'Authorization':'Bearer '+bearer,'Content-Type':'application/json'}
request=urllib.request.Request('http://auth:9999'+path,method=method,headers=headers,
    data=None if payload=='-' else payload.encode())
try:
    with urllib.request.urlopen(request,timeout=5) as response:
        print(json.dumps({'status':response.status,'body':response.read().decode()}))
except urllib.error.HTTPError as error:
    print(json.dumps({'status':error.code,'body':error.read().decode()}))
'''


def request(method, path, body=None, bearer=None):
    result = docker('exec', client, 'python', '-c', HTTP, method, path,
                    '-' if body is None else json.dumps(body), token() if bearer is None else bearer,
                    text=True, capture_output=True)
    return json.loads(result.stdout)


try:
    docker('network', 'create', '--internal', network, stdout=subprocess.DEVNULL)
    docker('run', '-d', '--name', db, '--network', network, '--network-alias', 'db',
           '-e', 'POSTGRES_HOST_AUTH_METHOD=trust', 'postgres:16-alpine', stdout=subprocess.DEVNULL)
    for _ in range(60):
        if subprocess.run(['docker', 'exec', db, 'pg_isready', '-U', 'postgres'],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0: break
        time.sleep(1)
    else: raise RuntimeError('Disposable database unavailable')
    # Bootstrap Auth's own migrations, then remove superuser before exercising
    # the application integration. This is still not hosted role parity.
    sql('create role fixture_auth login superuser; create schema auth authorization fixture_auth;')
    docker('run', '-d', '--name', auth, '--network', network, '--network-alias', 'auth',
           '-e', 'GOTRUE_JWT_SECRET='+secret, '-e', 'GOTRUE_JWT_EXP=3600',
           '-e', 'GOTRUE_JWT_ADMIN_ROLES=service_role', '-e', 'GOTRUE_DB_DRIVER=postgres',
           '-e', 'DB_NAMESPACE=auth', '-e', 'GOTRUE_API_HOST=0.0.0.0', '-e', 'PORT=9999',
           '-e', 'API_EXTERNAL_URL=http://auth:9999', '-e', 'GOTRUE_SITE_URL=http://auth:9999',
           '-e', 'GOTRUE_MAILER_AUTOCONFIRM=true',
           '-e', 'DATABASE_URL=postgres://fixture_auth@db:5432/postgres?sslmode=disable&options=-csearch_path%3Dauth%2Cpublic',
           'supabase/auth:v2.176.0', stdout=subprocess.DEVNULL)
    docker('run', '-d', '--name', client, '--network', network, 'python:3.12-slim',
           'sleep', '1200', stdout=subprocess.DEVNULL)
    ready = False
    for _ in range(60):
        try:
            if request('GET', '/health')['status'] == 200:
                ready = True
                break
        except (subprocess.CalledProcessError, ValueError): pass
        state = subprocess.run(['docker', 'inspect', '-f', '{{.State.Running}}', auth],
                               text=True, capture_output=True)
        if state.stdout.strip() != 'true': break
        time.sleep(1)
    if not ready:
        subprocess.run(['docker', 'logs', '--tail', '20', auth], check=False)
        raise RuntimeError('Disposable Supabase Auth unavailable')
    sql('alter role fixture_auth nosuperuser;')
    sql('create role anon; create role authenticated; create role service_role;')
    for migration in sorted((ROOT/'supabase/migrations').glob('*.sql')):
        sql(migration.read_text(encoding='utf-8'))
    users = []
    for index in range(2):
        response = request('POST', '/admin/users', {'email':f'fixture{index}@example.test',
                           'password':'Synthetic-test-password-2026!', 'email_confirm':True})
        if response['status'] != 200: raise RuntimeError('Synthetic user creation failed: '+str(response['status']))
        users.append(str(uuid.UUID(json.loads(response['body'])['id'])))
    owner, target = users
    login=request('POST','/token?grant_type=password',{'email':'fixture0@example.test','password':'Synthetic-test-password-2026!'})
    if login['status'] != 200: raise AssertionError('Synthetic login failed')
    access=json.loads(login['body'])['access_token']
    assert request('GET','/user',bearer=access)['status']==200
    head,body,signature=access.split('.')
    forged=head+'.'+body+'.'+('A' if signature[0]!='A' else 'B')+signature[1:]
    expired=signed_token({'sub':owner,'role':'authenticated','aud':'authenticated','iss':'supabase','exp':int(time.time())-120})
    assert request('GET','/user',bearer=forged)['status'] in (401,403)
    assert request('GET','/user',bearer=expired)['status'] in (401,403)
    sql(f"select whatnext_private.admit('{owner}'); select whatnext_private.admit('{target}');")
    discovery = str(uuid.uuid4())
    sql(f"insert into whatnext_private.discoveries(id,user_id,idempotency_key,request_digest,quota_day,quota_month,engine_version,language,state) values('{discovery}','{target}',gen_random_uuid(),decode(repeat('ab',32),'hex'),current_date,date_trunc('month',current_date)::date,'fixture','en','completed');")
    sql(f"select whatnext_private.admin_erase_account_batch('{owner}','{target}');")
    if request('DELETE', '/admin/users/'+target, {'should_soft_delete':False})['status'] == 200:
        raise AssertionError('Unprepared Auth deletion succeeded')
    assert sql(f"select whatnext_private.admin_prepare_auth_deletion('{owner}','{target}');") == 'quota_period_active'
    sql(f"update whatnext_private.discoveries set quota_day=current_date-interval '60 days',quota_month=date_trunc('month',current_date-interval '60 days')::date where id='{discovery}';")
    assert sql(f"select whatnext_private.admin_prepare_auth_deletion('{owner}','{target}');") == 'ready'
    if request('DELETE', '/admin/users/'+target, {'should_soft_delete':False})['status'] != 200:
        raise AssertionError('Prepared Auth deletion failed')
    assert sql(f"select status,auth_user_id is null from whatnext_private.beta_users where user_id='{target}';") == 'revoked|t'
    assert sql(f"select count(*) from whatnext_private.discoveries where id='{discovery}';") == '1'
    assert request('GET', '/admin/users/'+target)['status'] == 404
    print('PASS: real local Supabase Auth validates a session, rejects forged/expired tokens and deletes only a prepared synthetic identity; tombstone retained')
finally:
    subprocess.run(['docker', 'rm', '-f', client, auth, db], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, check=False)
    subprocess.run(['docker', 'network', 'rm', network], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, check=False)
