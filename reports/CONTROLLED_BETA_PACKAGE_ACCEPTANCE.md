# Controlled beta package acceptance

These checks use fresh local build artifacts and synthetic credentials. They do not verify a hosted deployment, production certificate, Supabase pooler or provider configuration.

| Requirement | Local evidence |
|---|---|
| Public-file allowlist and exclusions | `test_packaged_release_contract.py` builds a fresh bundle, compares every file against the explicit allowlist, checks for environment-secret canaries in public assets, and excludes migrations, reports, documentation, tests and environment files. |
| CSP and routing | The same test verifies the configured CSP, frame and MIME protections, rejects `unsafe-inline` and `unsafe-eval`, and checks that rewrite destinations are local. `test_beta_http.py` verifies OAuth callbacks do not redirect to an injected destination. |
| Fail-closed production behavior | The same package test exercises production and preview environment markers with absent, disabled and enabled-but-incomplete beta configuration. Protected routes do not call the database or paid providers, and legacy isolated-development credentials cannot enable the production route. |
| Provider TLS and redirect handling | `run_online_transport_disposable.py` installs pinned test dependencies, disconnects its disposable container from the network and runs `test_online_transport.py`. The suite verifies the test CA, rejects an untrusted certificate and redirects, and exercises synthetic discovery, response limits and timeouts. |
| PostgreSQL TLS and protected packaged flow | `run_packaged_tls_disposable.py` builds the current package and runs the HTTP flow against disposable PostgreSQL with `verify-full` and a test CA. The tests use simulated Auth and providers. |

On the Windows host, the loopback transport test received a certificate whose fingerprint did not match the test server's generated certificate, both inside and outside the command sandbox. The cause was not established. Verification was not relaxed; the same checks passed inside the network-disconnected container. This observation does not establish anything about production TLS.
