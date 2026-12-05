"""Run the database integration suite in an isolated disposable container."""
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

name = 'whatnext-db-suite-' + uuid.uuid4().hex[:12]
root = Path(__file__).resolve().parents[1]
try:
    subprocess.run(['docker', 'run', '-d', '--name', name, '--network', 'none',
                    '-e', 'POSTGRES_HOST_AUTH_METHOD=trust', 'postgres:16-alpine'],
                   check=True, stdout=subprocess.DEVNULL)
    for _ in range(60):
        ready = subprocess.run(['docker', 'exec', name, 'pg_isready', '-U', 'postgres'],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if ready.returncode == 0:
            break
        time.sleep(1)
    else:
        raise RuntimeError('Disposable PostgreSQL did not become ready')
    env = os.environ.copy()
    env['NEXTWISE_BETA_TEST_CONTAINER'] = name
    if sys.argv[1:]:
        env['PYTHONPATH'] = str(root / 'tests') + os.pathsep + env.get('PYTHONPATH', '')
    test_args = ['-v', *sys.argv[1:]] if sys.argv[1:] else ['discover', '-s', 'tests', '-p', 'test_beta_postgres.py', '-v']
    result = subprocess.run([sys.executable, '-B', '-m', 'unittest', *test_args],
                            cwd=root, env=env)
    if result.returncode:
        raise SystemExit(result.returncode)
finally:
    subprocess.run(['docker', 'rm', '-f', name], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, check=False)
