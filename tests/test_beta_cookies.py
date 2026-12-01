import sys
from pathlib import Path
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deploy/vercel_demo'))
import beta_cookies as cookies


def test_host_cookie_attributes_and_ambiguous_values():
    result=cookies.header('access','fixture.token',3600)
    for attribute in ('__Host-wn-access=fixture.token','Path=/','Secure','HttpOnly','SameSite=Lax'):
        assert attribute in result
    assert cookies.read('__Host-wn-access=fixture.token','access')=='fixture.token'
    with pytest.raises(cookies.CookieError): cookies.read('__Host-wn-access=a; __Host-wn-access=b','access')
    with pytest.raises(cookies.CookieError): cookies.header('access','token\r\nInjected: x',3600)
    assert 'Max-Age=0' in cookies.clear('access')


def test_origin_and_fetch_site_are_both_required():
    callback='https://beta.example/auth/callback'
    assert cookies.check_origin('https://beta.example',callback,'same-origin')
    assert not cookies.check_origin('https://evil.example',callback,'same-origin')
    assert not cookies.check_origin('https://beta.example',callback,'cross-site')
    assert not cookies.check_origin(None,callback,'same-origin')
