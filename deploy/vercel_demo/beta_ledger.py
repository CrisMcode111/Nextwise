"""Narrow PostgreSQL adapter for server-only beta functions.

Connections are request-local, certificate-verified and compatible with the
Supabase transaction pooler. No arbitrary SQL is accepted from callers.
"""

class Ledger:
    def __init__(self, dsn, *, connect=None):
        if not isinstance(dsn, str) or not dsn:
            raise ValueError('Database configuration is missing')
        if connect is None:
            import psycopg
            connect = psycopg.connect
        self._dsn = dsn
        self._connect = connect

    def _call(self, sql, args):
        with self._connect(self._dsn, sslmode='verify-full', connect_timeout=5, prepare_threshold=None) as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, args)
                return cursor.fetchone()

    def admit(self, user):
        return self._call('select whatnext_private.admit(%s)', (user,))[0]

    def http_allowance(self, route):
        return self._call('select whatnext_private.take_http_allowance(%s)', (route,))[0]

    def admin_overview(self):
        value=self._call('select whatnext_private.admin_overview()', ())[0]
        value['model_usage']=self._call('select whatnext_private.admin_model_usage_overview()', ())[0]
        return value

    def admin_shutdown(self, actor):
        return self._call('select whatnext_private.admin_shutdown(%s)', (actor,))[0]

    def admin_update_limits(self, actor, values):
        return self._call('select whatnext_private.admin_update_limits(%s,%s,%s,%s,%s,%s,%s)',
                          (actor,values['version'],values['max_admitted'],values['user_daily'],values['user_monthly'],
                           values['global_daily'],values['global_monthly']))[0]

    def admin_users(self):
        return self._call('select whatnext_private.admin_users()', ())[0]

    def admin_set_user_state(self, actor, user, expected, state):
        return self._call('select whatnext_private.admin_set_user_state(%s,%s,%s,%s)', (actor,user,expected,state))[0]

    def reconcile_expired(self):
        return self._call('select whatnext_private.reconcile_expired()', ())[0]

    def reserve(self, user, key, digest, engine, language):
        return self._call('select result, discovery_id, attempt_id from whatnext_private.reserve(%s,%s,%s,%s,%s)',
                          (user,key,digest,engine,language))

    def continue_discovery(self, user, discovery, digest):
        return self._call('select whatnext_private.continue_discovery(%s,%s,%s)', (user,discovery,digest))[0]

    def claim(self, user, discovery, attempt, lease):
        return self._call('select whatnext_private.claim_attempt(%s,%s,%s,%s)', (user,discovery,attempt,lease))[0]

    def consume(self, user, discovery, attempt, lease, stage):
        return self._call('select whatnext_private.consume_stage(%s,%s,%s,%s,%s)', (user,discovery,attempt,lease,stage))[0]

    def record_model_usage(self, user, discovery, attempt, lease, stage, usage):
        return self._call('select whatnext_private.record_model_usage(%s,%s,%s,%s,%s,%s,%s,%s)',
                          (user,discovery,attempt,lease,stage,*usage))[0]

    def finish(self, user, discovery, attempt, lease, outcome):
        return self._call('select whatnext_private.finish_attempt(%s,%s,%s,%s,%s)', (user,discovery,attempt,lease,outcome))[0]

    def complete(self, user, discovery, attempt, lease, novelty):
        return self._call('select whatnext_private.complete_with_refs(%s,%s,%s,%s,%s)', (user,discovery,attempt,lease,novelty))[0]

    def feedback(self, user, discovery, recommendation, kind, value, comment, key):
        return self._call('select whatnext_private.record_feedback(%s,%s,%s,%s,%s,%s,%s)',
                          (user,discovery,recommendation,kind,value,comment,key))[0]
