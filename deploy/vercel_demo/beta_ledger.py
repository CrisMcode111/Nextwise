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
        return self._call('select whatnext_private.admit_with_legal(%s,%s)',
                          (user,getattr(self,'admission_legal_approved',False)))[0]

    def http_allowance(self, route):
        return self._call('select whatnext_private.take_http_allowance(%s)', (route,))[0]

    def admin_overview(self):
        value=self._call('select whatnext_private.admin_overview()', ())[0]
        value['model_usage']=self._call('select whatnext_private.admin_model_usage_overview()', ())[0]
        return value

    def admin_shutdown(self, actor):
        return self._call('select whatnext_private.admin_shutdown(%s)', (actor,))[0]

    def admin_expire_feedback(self, actor):
        return self._call('select whatnext_private.admin_expire_feedback(%s)', (actor,))[0]

    def admin_expire_usage(self, actor):
        return self._call('select whatnext_private.admin_expire_usage(%s)', (actor,))[0]

    def admin_erase_account_batch(self, actor, user):
        return self._call('select whatnext_private.admin_erase_account_batch(%s,%s)', (actor,user))[0]

    def admin_start_privacy_export(self, actor, user):
        return self._call('select whatnext_private.admin_start_privacy_export(%s,%s)', (actor,user))[0]

    def admin_dispose_privacy_export(self, actor, values):
        return self._call('select whatnext_private.admin_dispose_privacy_export(%s,%s,%s,%s)',
                          (actor,values['user_id'],values['request_id'],values['reason']))[0]

    def admin_privacy_export_page(self, values):
        return self._call('select whatnext_private.admin_privacy_export_page(%s,%s,%s,%s,%s)',
                          (values['user_id'],values['request_id'],values['after_time'],values['after_user'],values['disclose']))[0]

    def admin_privacy_export_text(self, values):
        return self._call('select whatnext_private.admin_privacy_export_text(%s,%s,%s,%s)',
                          (values['user_id'],values['request_id'],values['kind'],values['id']))[0]

    def admin_privacy_export_decide(self, actor, values):
        return self._call('select whatnext_private.admin_privacy_export_decide(%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                          (actor,values['user_id'],values['request_id'],values['kind'],values['id'],values['rationale'],
                           values['review_date'],values['fingerprint'],values['excerpt']))[0]

    def admin_privacy_review_page(self, values):
        return self._call('select whatnext_private.admin_privacy_review_page(%s,%s,%s)',
                          (values['user_id'],values['after_time'],values['after_user']))[0]

    def admin_privacy_review_decide(self, actor, values):
        return self._call('select whatnext_private.admin_privacy_review_decide(%s,%s,%s,%s,%s,%s,%s,%s)',
                          (actor,values['user_id'],values['kind'],values['id'],values['rationale'],
                           values['review_date'],values['fingerprint'],values['excerpt']))[0]

    def admin_privacy_review_text(self, values):
        return self._call('select whatnext_private.admin_privacy_review_text(%s,%s,%s)',
                          (values['user_id'],values['kind'],values['id']))[0]

    def admin_privacy_apply_text(self, actor, values):
        return self._call('select whatnext_private.admin_privacy_apply_text(%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                          (actor,values['user_id'],values['kind'],values['id'],values['action'],values['field'],
                           values['fragment'],values['rationale'],values['fingerprint']))[0]

    def admin_set_retention_hold(self, actor, values):
        return self._call('select whatnext_private.admin_set_retention_hold(%s,%s,%s,%s,%s,%s)',
                          (actor,values['discovery_id'],values['category'],values['active'],values['rationale'],values['review_date']))[0]

    def admin_retention_holds_page(self, values):
        return self._call('select whatnext_private.admin_retention_holds_page(%s,%s,%s)',
                          (values['user_id'],values['after_time'],values['after_user']))[0]

    def admin_prepare_auth_deletion(self, actor, user):
        return self._call('select whatnext_private.admin_prepare_auth_deletion(%s,%s)', (actor,user))[0]

    def admin_billing_observation(self, provider, month):
        return self._call('select whatnext_private.admin_billing_observation(%s,%s)', (provider,month))[0]

    def admin_case_observations(self, case, after_time, after_id):
        return self._call('select whatnext_private.admin_case_observations(%s,%s,%s)', (case,after_time,after_id))[0]

    def admin_record_billing_observation(self, actor, values):
        return self._call('select whatnext_private.admin_record_billing_observation(%s,%s,%s,%s,%s,%s)',
                          (actor,values['provider'],values['month'],values['expected'],values['total_microusd'],values['source']))[0]

    def admin_update_limits(self, actor, values):
        return self._call('select whatnext_private.admin_update_limits(%s,%s,%s,%s,%s,%s,%s)',
                          (actor,values['version'],values['max_admitted'],values['user_daily'],values['user_monthly'],
                           values['global_daily'],values['global_monthly']))[0]

    def admin_set_registration(self, actor, version, enabled, legal_approved):
        return self._call('select whatnext_private.admin_set_registration(%s,%s,%s,%s)',
                          (actor,version,enabled,legal_approved))[0]

    def admin_evolutions(self):
        return self._call('select whatnext_private.admin_evolutions()', ())[0]

    def admin_create_evolution(self, actor, values):
        keys=('case_id','record_type','finding','component','baseline','candidate','criteria','outcome','rollback')
        return self._call('select whatnext_private.admin_create_evolution(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                          (actor,*(values[k] for k in keys)))[0]

    def admin_edit_evolution(self, actor, values):
        keys=('case_id','record_type','finding','component','baseline','candidate','criteria','outcome','rollback')
        return self._call('select whatnext_private.admin_edit_evolution(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                          (actor,values['id'],values['version'],*(values[k] for k in keys)))[0]

    def admin_decide_evolution(self, actor, values):
        return self._call('select whatnext_private.admin_decide_evolution(%s,%s,%s,%s)',
                          (actor,values['id'],values['version'],values['decision']))[0]

    def admin_set_evolution_related(self, actor, values):
        return self._call('select whatnext_private.admin_set_evolution_related(%s,%s,%s,%s::uuid[])',
                          (actor,values['id'],values['version'],values['case_ids']))[0]

    def admin_account_export(self, values):
        if values['kind']=='administration':
            return self._call('select whatnext_private.admin_account_audit_export(%s,%s,%s)',
                              (values['user_id'],values['after_time'],values['after_user']))[0]
        if values['kind']=='signals':
            return self._call('select whatnext_private.admin_account_signal_export(%s,%s,%s)',
                              (values['user_id'],values['after_time'],values['after_user']))[0]
        function='admin_account_metadata_export' if values['kind'] in ('recommendations','attempts') else 'admin_account_export'
        return self._call('select whatnext_private.'+function+'(%s,%s,%s,%s)',
                          (values['user_id'],values['kind'],values['after_time'],values['after_user']))[0]

    def admin_review_page(self, kind, after_time, after_id):
        function={'cases':'admin_cases_page','records':'admin_evolutions_page','audit':'admin_audit_page'}[kind]
        return self._call('select whatnext_private.'+function+'(%s,%s)', (after_time,after_id))[0]

    def admin_cases(self):
        return self._call('select whatnext_private.admin_cases()', ())[0]

    def admin_review_case(self, actor, values):
        return self._call('select whatnext_private.admin_review_case(%s,%s,%s,%s,%s,%s,%s)',
                          (actor,values['id'],values['version'],values['status'],values['hypothesis'],values['resolution'],values['validated']))[0]

    def admin_users_page(self, after_time, after_user):
        return self._call('select whatnext_private.admin_users_page(%s,%s)', (after_time,after_user))[0]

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

    def complete(self, user, discovery, attempt, lease, novelty, source_dates, quote_failures, metadata_conflicts, repeated_references):
        return self._call('select whatnext_private.complete_with_investigation_signals(%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                          (user,discovery,attempt,lease,novelty,source_dates,quote_failures,metadata_conflicts,repeated_references))[0]

    def feedback(self, user, discovery, recommendation, kind, value, comment, key):
        return self._call('select whatnext_private.record_feedback(%s,%s,%s,%s,%s,%s,%s)',
                          (user,discovery,recommendation,kind,value,comment,key))[0]
