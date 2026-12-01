"""Offline Supabase PKCE endpoint contract tests."""
import sys
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
from uuid import uuid4

import httpx
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deploy/vercel_demo'))
import beta_auth


def test_allowlisted_pkce_and_token_exchange():
    callback='https://beta.example/auth/callback'
    url,verifier=beta_auth.begin('https://project.supabase.co',callback,{callback})
    params=parse_qs(urlsplit(url).query)
    assert params['provider']==['google'] and params['code_challenge_method']==['s256']
    assert params['redirect_to']==[callback] and verifier not in url
    def handle(request):
        assert request.url.params['grant_type']=='pkce'
        assert verifier.encode() in request.content
        return httpx.Response(200,json={'access_token':'fixture-access','refresh_token':'fixture-refresh'})
    assert beta_auth.exchange('https://project.supabase.co','public',str(uuid4()),verifier,transport=httpx.MockTransport(handle))==('fixture-access','fixture-refresh')
    with pytest.raises(beta_auth.AuthError): beta_auth.begin('https://project.supabase.co','https://evil.example/callback',{callback})
    with pytest.raises(beta_auth.AuthError): beta_auth.exchange('https://project.supabase.co','public','invalid',verifier)


def test_refresh_rejects_bad_provider_response():
    transport=httpx.MockTransport(lambda request:httpx.Response(401,json={}))
    with pytest.raises(beta_auth.AuthError): beta_auth.refresh('https://project.supabase.co','public','fixture',transport=transport)
