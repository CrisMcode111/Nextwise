# Controlled beta authentication acceptance

This evidence is local and uses synthetic users. The hosted Supabase project, Google OAuth configuration, hosted redirects, production role grants and network/TLS settings remain separately blocked on an authorized configured environment.

| Requirement | Local verification |
|---|---|
| Public presentation and synthetic demo | `test_beta_bootstrap.py` verifies an unauthenticated visitor can use the demo without loading another workspace or making a discovery call. |
| Invalid, forged and expired sessions | `run_supabase_auth_disposable.py` obtains a valid session from real local Supabase Auth and checks that altered-signature and expired signed tokens are rejected. `test_beta_http.py` verifies rejected sessions do not reach paid adapters. |
| Verified identity | `test_beta_identity.py` rejects missing confirmation, anonymous accounts, unverified Google identity and other identity providers. Its HTTP responses are simulated. |
| Callback and redirect safety | `test_beta_auth.py` verifies the PKCE challenge and callback allowlist. `test_beta_http.py` rejects altered callback parameters, multiple or missing codes and invalid verifier exchanges; success redirects only to `/`. Hosted Google callback behavior remains unverified. |
| Admission capacity and returning users | `test_beta_postgres.py` verifies concurrent capacity, returning admitted users and the legal-configuration admission gate against disposable PostgreSQL. |
| Waiting, suspended and revoked access | `test_beta_workflow.py` verifies each status is rejected before paid calls. Packaged integration verifies account state changes and revoked-user reservation rejection. |
| Owner isolation | Packaged HTTP/TLS integration checks that another authenticated user and untrusted origins cannot use owner administration; PostgreSQL tests deny direct authenticated execution of privileged functions. Owner identity comes from server configuration, not client input. |

The local real-Auth test exercises the Auth service independently of the application's HTTPS-only identity adapter and uses synthetic email identities; it does not establish a real Google OAuth flow. The packaged flow uses simulated Auth and providers with real disposable PostgreSQL over verified TLS. No external provider accounts or paid calls are used.
