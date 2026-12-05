"""Server-side discovery orchestration. Requires a verified session and ledger.

No credentials, project text, provider response or tokens are persisted here.
The caller supplies per-request identity and database adapters; there is no
shared in-process session or fallback when storage is unavailable.
"""
import hashlib
import hmac
import json
from uuid import UUID, uuid4

import online


class Rejected(Exception):
    pass


def _input(project, history, language):
    if not isinstance(project, str) or not 20 <= len(project.strip()) <= 12000:
        raise Rejected('invalid_input')
    if language not in ('en', 'fr') or not isinstance(history, list) or len(history) > 10:
        raise Rejected('invalid_input')
    for item in history:
        if (not isinstance(item, dict) or set(item) != {'innovation','source_url','decision'}
                or any(not isinstance(value, str) or len(value) > 300 for value in item.values())
                or item['decision'] not in ('remember','explore','dismiss','seen')):
            raise Rejected('invalid_input')


def execute(*, access_token, request, identity, ledger, model, search, digest_key, engine_version, model_usage=None):
    """Run one initial request or single clarification continuation.

    `identity` validates through the trusted Auth server. `ledger` methods must
    commit each operation before returning; provider adapters must not retry.
    """
    if not isinstance(request, dict) or set(request) - {'project','history','language','idempotency_key','discovery_id','clarification','processing_acknowledged'}:
        raise Rejected('invalid_input')
    if request.get('processing_acknowledged') is not True:
        raise Rejected('processing_acknowledgment_required')
    project = request.get('project'); history = request.get('history', []); language = request.get('language', 'en')
    _input(project, history, language)
    if not isinstance(digest_key, bytes) or len(digest_key) < 32:
        raise Rejected('unavailable')
    try:
        user = str(UUID(identity(access_token)))
        key = str(UUID(request['idempotency_key']))
    except (ValueError, KeyError, TypeError):
        raise Rejected('invalid_identity_or_request') from None
    canonical = json.dumps([project,history,language], ensure_ascii=False, separators=(',',':')).encode('utf-8')
    digest = hmac.new(digest_key, canonical, hashlib.sha256).digest()
    ledger.reconcile_expired()
    status = ledger.admit(user)
    if status != 'admitted':
        raise Rejected(status)
    clarification = request.get('clarification')
    if 'discovery_id' in request:
        try: discovery = str(UUID(request['discovery_id']))
        except (ValueError, TypeError): raise Rejected('invalid_input') from None
        if not isinstance(clarification, str) or not 1 <= len(clarification.strip()) <= 2000:
            raise Rejected('invalid_input')
        attempt = ledger.continue_discovery(user, discovery, digest)
        if not attempt: raise Rejected('continuation_unavailable')
    else:
        if clarification is not None: raise Rejected('invalid_input')
        result, discovery, attempt = ledger.reserve(user, key, digest, engine_version, language)
        if result != 'reserved': raise Rejected(result)
    lease = str(uuid4())
    if not ledger.claim(user, discovery, attempt, lease):
        raise Rejected('execution_unavailable')
    def checked_model(prompt, schema, timeout):
        stage = 'planning' if schema is online.PLAN else 'assessment'
        if not ledger.consume(user, discovery, attempt, lease, stage): raise Rejected('execution_unavailable')
        try:
            return model(prompt, schema, timeout)
        finally:
            if model_usage is not None:
                usage=model_usage()
                if usage is not None and not ledger.record_model_usage(user,discovery,attempt,lease,stage,usage):
                    raise Rejected('accounting_unavailable')
    def checked_search(query, timeout):
        if not ledger.consume(user, discovery, attempt, lease, 'search'): raise Rejected('execution_unavailable')
        return search(query, timeout)
    signals = {'quotation_validation_failure':0, 'inconsistent_source_metadata':0,
               'repeated_recommendation_reference':0}
    def observe_signal(kind):
        if kind in signals: signals[kind] += 1
    try:
        result = online.discover(project, model=checked_model, search=checked_search, history=history,
                                 language=language, clarification=clarification, signal=observe_signal)
        if result['clarifications']:
            if clarification is not None:
                ledger.finish(user, discovery, attempt, lease, 'failed')
                raise Rejected('additional_clarification_unavailable')
            if not ledger.finish(user, discovery, attempt, lease, 'clarification'): raise Rejected('execution_unavailable')
        else:
            refs = ledger.complete(user, discovery, attempt, lease, [r['novelty_status'] for r in result['recommendations']],
                                   [r['publication_date'] is not None for r in result['recommendations']],
                                   signals['quotation_validation_failure'], signals['inconsistent_source_metadata'],
                                   signals['repeated_recommendation_reference'])
            if refs is None or len(refs) != len(result['recommendations']): raise Rejected('execution_unavailable')
            for recommendation, ref in zip(result['recommendations'], refs): recommendation['recommendation_id'] = str(ref)
        result['discovery_id'] = str(discovery)
        return result
    except Exception:
        # A failed accounting write is deliberately not treated as a refund.
        try: ledger.finish(user, discovery, attempt, lease, 'failed')
        except Exception: pass
        raise
