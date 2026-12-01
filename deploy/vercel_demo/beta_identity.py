"""Server-side Supabase identity verification; no token or user data is logged.

This module does not implement an OAuth callback or session management. It is not
an authorization gate until those components and the database adapter are wired.
"""
from urllib.parse import urlsplit
from uuid import UUID

import httpx


class IdentityError(ValueError):
    pass


def verified_google_user(auth_url, publishable_key, access_token, *, transport=None):
    """Fetch an up-to-date user from the configured Supabase Auth service.

    The URL is trusted server configuration, never supplied by a browser. The
    caller owns cookie handling and must not cache the returned identity.
    """
    try:
        parsed = urlsplit(auth_url)
        if (parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password
                or parsed.port not in (None, 443) or parsed.path not in ('', '/')
                or parsed.query or parsed.fragment):
            raise IdentityError('invalid_auth_configuration')
        if not isinstance(publishable_key, str) or not 1 <= len(publishable_key) <= 4096:
            raise IdentityError('invalid_auth_configuration')
        if not isinstance(access_token, str) or not 1 <= len(access_token) <= 8192:
            raise IdentityError('invalid_session')
        with httpx.Client(timeout=5.0, trust_env=False, follow_redirects=False, transport=transport) as client:
            response = client.get(auth_url.rstrip('/') + '/auth/v1/user',
                                  headers={'apikey': publishable_key, 'Authorization': 'Bearer ' + access_token})
        if response.status_code != 200 or len(response.content) > 65536:
            raise IdentityError('invalid_session')
        user = response.json()
        if not isinstance(user, dict) or not user.get('email_confirmed_at') or user.get('is_anonymous'):
            raise IdentityError('unverified_identity')
        identities = user.get('identities')
        if not isinstance(identities, list) or not any(
            isinstance(identity, dict) and identity.get('provider') == 'google'
            and isinstance(identity.get('identity_data'), dict)
            and identity['identity_data'].get('email_verified') is True
            for identity in identities
        ):
            raise IdentityError('unverified_identity')
        return str(UUID(user['id']))
    except IdentityError:
        raise
    except (ValueError, KeyError, TypeError, httpx.HTTPError):
        raise IdentityError('invalid_session') from None
