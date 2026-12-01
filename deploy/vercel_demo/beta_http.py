"""Auth route orchestration. The caller must not log request URLs or cookies."""
from urllib.parse import urlsplit

import beta_auth
import beta_cookies
import beta_identity


def handle(route, method, headers, query, config, ledger):
    """Return status, JSON body, response headers; never emit tokens in JSON."""
    clear=[('Set-Cookie',beta_cookies.clear(name)) for name in ('access','refresh','verifier')]
    try:
        if route not in ('auth_start','auth_callback','auth_refresh','auth_logout'):
            return 404,{'message':'Unknown action.'},[]
        if not ledger.http_allowance(route): return 429,{'message':'Please try again later.'},[]
        auth_url,key,callback,allowlist=(config[k] for k in ('auth_url','key','callback','allowlist'))
        if callback not in allowlist: raise ValueError('configuration')
        if route=='auth_callback':
            if method!='GET' or set(query)-{'route','code'} or len(query.get('code',[]))!=1:
                raise ValueError('invalid_callback')
            verifier=beta_cookies.read(headers.get('Cookie',''),'verifier')
            access,refresh=beta_auth.exchange(auth_url,key,query['code'][0],verifier)
            beta_identity.verified_google_user(auth_url,key,access)
            return 303,{},[('Location','/'),('Set-Cookie',beta_cookies.clear('verifier')),
                ('Set-Cookie',beta_cookies.header('access',access,3600)),
                ('Set-Cookie',beta_cookies.header('refresh',refresh,2592000))]
        if method!='POST' or not beta_cookies.check_origin(headers.get('Origin'),callback,headers.get('Sec-Fetch-Site')):
            return 403,{'message':'Request origin is not allowed.'},[]
        if headers.get('Content-Length','0') not in ('0',''):
            return 400,{'message':'Unexpected request body.'},[]
        if route=='auth_start':
            url,verifier=beta_auth.begin(auth_url,callback,allowlist)
            return 200,{'authorization_url':url},[('Set-Cookie',beta_cookies.header('verifier',verifier,300))]
        if route=='auth_refresh':
            token=beta_cookies.read(headers.get('Cookie',''),'refresh')
            access,refresh=beta_auth.refresh(auth_url,key,token)
            beta_identity.verified_google_user(auth_url,key,access)
            return 200,{'authenticated':True},[('Set-Cookie',beta_cookies.header('access',access,3600)),
                ('Set-Cookie',beta_cookies.header('refresh',refresh,2592000))]
        token=beta_cookies.read(headers.get('Cookie',''),'access')
        beta_auth.logout(auth_url,key,token)
        return 200,{'authenticated':False},clear
    except (ValueError,KeyError,TypeError):
        return 401,{'message':'Authentication could not be completed.'},clear if route in ('auth_callback','auth_refresh','auth_logout') else []
    except Exception:
        # Storage and provider failures are unavailable, never authorization.
        return 503,{'message':'Authentication is unavailable.'},clear if route in ('auth_callback','auth_logout') else []
