"""Run packaged HTTP integration against disposable TLS PostgreSQL.

Requires local Docker images postgres:16-alpine and python:3.12-slim, plus
network access only during installation of the pinned Python dependencies.
The provider test runs on an internal network with simulated Auth and AI.
"""
from pathlib import Path
import subprocess
import uuid

ROOT = Path(__file__).resolve().parents[1]
tag = 'whatnext-tls-' + uuid.uuid4().hex[:12]
network, volume, db, client = (tag + suffix for suffix in ('-net', '-cert', '-db', '-client'))


def docker(*args, **kwargs):
    return subprocess.run(['docker', *args], check=True, **kwargs)


try:
    docker('network', 'create', '--internal', network, stdout=subprocess.DEVNULL)
    docker('volume', 'create', volume, stdout=subprocess.DEVNULL)
    docker('run', '--rm', '-v', volume + ':/cert', 'python:3.12-slim',
           'openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
           '-keyout', '/cert/server.key', '-out', '/cert/server.crt', '-subj', '/CN=beta-db',
           '-addext', 'subjectAltName=DNS:beta-db', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    docker('run', '--rm', '-v', volume + ':/cert', 'python:3.12-slim', 'chown', '70:70', '/cert/server.key')
    docker('run', '--rm', '-v', volume + ':/cert', 'python:3.12-slim', 'chmod', '600', '/cert/server.key')
    docker('run', '-d', '--name', db, '--network', network, '--network-alias', 'beta-db',
           '-e', 'POSTGRES_HOST_AUTH_METHOD=trust', '-v', volume + ':/cert:ro',
           'postgres:16-alpine', 'postgres', '-c', 'ssl=on', '-c', 'ssl_cert_file=/cert/server.crt',
           '-c', 'ssl_key_file=/cert/server.key', stdout=subprocess.DEVNULL)
    docker('run', '-d', '--name', client, '-v', volume + ':/cert:ro', '-v', str(ROOT) + ':/work:ro',
           '-w', '/work', 'python:3.12-slim', 'sleep', '1200', stdout=subprocess.DEVNULL)
    docker('exec', client, 'python', '-m', 'pip', 'install', 'psycopg[binary]==3.3.9', 'httpx==0.28.1')
    docker('network', 'connect', network, client)
    docker('network', 'disconnect', 'bridge', client)
    docker('exec', client, 'python', '-B', 'tests/packaged_http_tls_integration.py')
finally:
    for args in (('rm', '-f', client, db), ('network', 'rm', network), ('volume', 'rm', volume)):
        subprocess.run(['docker', *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
