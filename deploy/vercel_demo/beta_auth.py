"""Supabase Auth PKCE endpoint client; HTTP cookie policy is handled by caller.

No session state is shared between requests. The caller must protect the PKCE
verifier and session tokens in Secure, HttpOnly cookies and enforce CSRF checks.
"""
import base64
import hashlib
import secrets
from urllib.parse import urlencode, urlsplit
from uuid import UUID

import httpx


class AuthError(ValueError):
    pass


def _origin(value):
    try:
        parts=urlsplit(value)
        if (parts.scheme!='https' or not parts.hostname or parts.username or parts.password
                or parts.port not in (None,443) or parts.query or parts.fragment): raise AuthError('invalid_url')
        return parts
    except ValueError:
        raise AuthError('invalid_url') from None


def begin(auth_url, callback, allowed_callbacks):
    auth=_origin(auth_url); dest=_origin(callback)
    if auth.path not in ('','/') or not dest.path.startswith('/') or callback not in allowed_callbacks:
        raise AuthError('invalid_redirect')
    verifier=secrets.token_urlsafe(64)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode('ascii')).digest()).rstrip(b'=').decode('ascii')
    query=urlencode({'provider':'google','redirect_to':callback,'code_challenge':challenge,'code_challenge_method':'s256'})
    return auth_url.rstrip('/')+'/auth/v1/authorize?'+query,verifier


def _token(auth_url, public_key, grant, body, transport):
    parsed=_origin(auth_url)
    if parsed.path not in ('','/') or not isinstance(public_key,str) or not public_key:
        raise AuthError('invalid_configuration')
    try:
        with httpx.Client(timeout=5,trust_env=False,follow_redirects=False,transport=transport) as client:
            response=client.post(auth_url.rstrip('/')+'/auth/v1/token',params={'grant_type':grant},
                                 headers={'apikey':public_key},json=body)
        if response.status_code!=200 or len(response.content)>65536: raise AuthError('invalid_session')
        result=response.json()
        if not isinstance(result,dict) or not all(isinstance(result.get(k),str) and 1<=len(result[k])<=8192 for k in ('access_token','refresh_token')):
            raise AuthError('invalid_session')
        return result['access_token'],result['refresh_token']
    except AuthError: raise
    except (ValueError,TypeError,httpx.HTTPError): raise AuthError('invalid_session') from None


def exchange(auth_url,public_key,code,verifier,*,transport=None):
    try: code=str(UUID(code))
    except (ValueError,TypeError,AttributeError): raise AuthError('invalid_callback') from None
    if not isinstance(verifier,str) or not 43<=len(verifier)<=128: raise AuthError('invalid_callback')
    return _token(auth_url,public_key,'pkce',{'auth_code':code,'code_verifier':verifier},transport)


def refresh(auth_url,public_key,refresh_token,*,transport=None):
    if not isinstance(refresh_token,str) or not 1<=len(refresh_token)<=8192: raise AuthError('invalid_session')
    return _token(auth_url,public_key,'refresh_token',{'refresh_token':refresh_token},transport)


def logout(auth_url,public_key,access_token,*,transport=None):
    parsed=_origin(auth_url)
    if parsed.path not in ('','/') or not isinstance(public_key,str) or not public_key:
        raise AuthError('invalid_configuration')
    if not isinstance(access_token,str) or not 1<=len(access_token)<=8192:
        raise AuthError('invalid_session')
    try:
        with httpx.Client(timeout=5,trust_env=False,follow_redirects=False,transport=transport) as client:
            response=client.post(auth_url.rstrip('/')+'/auth/v1/logout',params={'scope':'local'},
                                 headers={'apikey':public_key,'Authorization':'Bearer '+access_token})
        if response.status_code!=204: raise AuthError('logout_failed')
    except AuthError: raise
    except httpx.HTTPError: raise AuthError('logout_failed') from None
