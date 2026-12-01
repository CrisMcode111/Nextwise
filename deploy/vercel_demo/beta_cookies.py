"""Cookie and origin primitives for the server-mediated beta session.

These helpers are not a session route. Callers must verify the access token
with Supabase and enforce the required database admission on every request.
"""
import hmac
import re
from urllib.parse import urlsplit

_NAMES={'access':'__Host-wn-access','refresh':'__Host-wn-refresh','verifier':'__Host-wn-pkce'}
_TOKEN=re.compile(r'^[A-Za-z0-9._~\-]{1,8192}$')


class CookieError(ValueError):
    pass


def header(kind,value,max_age):
    if kind not in _NAMES or not isinstance(value,str) or not _TOKEN.fullmatch(value): raise CookieError('invalid_cookie')
    if not isinstance(max_age,int) or not 0<=max_age<=2592000: raise CookieError('invalid_cookie')
    return f'{_NAMES[kind]}={value}; Path=/; Max-Age={max_age}; Secure; HttpOnly; SameSite=Lax'


def clear(kind):
    if kind not in _NAMES: raise CookieError('invalid_cookie')
    return f'{_NAMES[kind]}=; Path=/; Max-Age=0; Secure; HttpOnly; SameSite=Lax'


def read(raw,kind):
    if kind not in _NAMES or not isinstance(raw,str) or len(raw)>25000: raise CookieError('invalid_cookie')
    matches=[]
    for pair in raw.split(';'):
        key,sep,value=pair.strip().partition('=')
        if sep and key==_NAMES[kind]: matches.append(value)
    if len(matches)!=1 or not _TOKEN.fullmatch(matches[0]): raise CookieError('invalid_cookie')
    return matches[0]


def check_origin(origin,callback,fetch_site):
    try:
        parsed=urlsplit(callback)
        if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None,443): return False
        expected='https://'+parsed.netloc
        return isinstance(origin,str) and hmac.compare_digest(origin,expected) and fetch_site in ('same-origin','none')
    except (ValueError,TypeError): return False
