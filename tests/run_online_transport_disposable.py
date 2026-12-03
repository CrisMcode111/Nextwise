"""Run packaged loopback TLS checks in a disposable, offline test container.

Network access is used only to install pinned test dependencies before the
container is disconnected from the bridge. No provider credentials are passed.
"""
from pathlib import Path
import subprocess
import uuid

ROOT=Path(__file__).resolve().parents[1]
client='whatnext-transport-'+uuid.uuid4().hex[:12]

try:
    subprocess.run(['docker','run','-d','--name',client,'-v',str(ROOT)+':/work:ro',
                    '-w','/work','python:3.12-slim','sleep','1200'],check=True,stdout=subprocess.DEVNULL)
    subprocess.run(['docker','exec',client,'python','-m','pip','install','pytest==9.0.3','httpx==0.28.1'],check=True)
    subprocess.run(['docker','network','disconnect','bridge',client],check=True)
    subprocess.run(['docker','exec',client,'python','-B','-m','pytest','-q','-p','no:cacheprovider','tests/test_online_transport.py'],check=True)
finally:
    subprocess.run(['docker','rm','-f',client],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
