"""Offline orchestration tests; no external provider or production session."""
import sys
from pathlib import Path
from uuid import uuid4

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'deploy/vercel_demo'))
import beta_workflow
import beta_ledger
import online

QUOTE = 'The synthetic scheduling service supports appointment reminders for clinics.'


class Ledger:
    def __init__(self):
        self.user=None; self.state='new'; self.id=str(uuid4()); self.attempt=str(uuid4()); self.stages=[]; self.key=None
    def reconcile_expired(self): return 0
    def admit(self, user): self.user=user; return 'admitted'
    def reserve(self,user,key,digest,engine,language):
        if self.key: return ('existing',self.id,None)
        self.key=key; self.state='reserved'; return ('reserved',self.id,self.attempt)
    def claim(self,*args): self.state='running'; return True
    def consume(self,*args): self.stages.append(args[-1]); return True
    def complete(self,user,discovery,attempt,lease,novelty,source_dates,quote_failures): self.state='completed'; self.source_dates=source_dates; self.quote_failures=quote_failures; return [uuid4() for _ in novelty]
    def finish(self,user,discovery,attempt,lease,outcome): self.state=outcome; return True


def test_offline_verified_identity_to_authorized_provider_stages_and_duplicate():
    user=str(uuid4()); ledger=Ledger(); calls=[]
    def identity(token):
        assert token=='session-fixture'
        return user
    def model(prompt,schema,timeout):
        calls.append('model')
        if schema is online.PLAN:
            return {'understanding':'Synthetic scheduling','clarifications':[],'queries':['recent synthetic scheduling research']}
        item={key:'Unknown' for key in online.ITEM['properties']}
        item.update(innovation='Synthetic scheduling',project_area='Scheduling',classification='concrete_ai_development',
                    novelty_status='novelty_unverified',source_id='1',source_quote=QUOTE)
        return {'recommendations':[{**item,'source_quote':'An invented quotation not present in the supplied excerpt.'},item]}
    def search(query,timeout):
        calls.append('search')
        return {'results':[{'url':'https://example.com/evidence','content':QUOTE}]}
    request={'project':'A synthetic clinic needs appointment scheduling support.','idempotency_key':str(uuid4())}
    args=dict(access_token='session-fixture',request=request,identity=identity,ledger=ledger,model=model,search=search,
              digest_key=b'x'*32,engine_version='fixture')
    result=beta_workflow.execute(**args)
    assert ledger.user==user and ledger.state=='completed'
    assert ledger.source_dates==[False]
    assert ledger.quote_failures==1
    assert ledger.stages==['planning','search','assessment'] and calls==['model','search','model']
    assert result['recommendations'][0]['source_quote']==QUOTE and result['recommendations'][0]['recommendation_id']
    with pytest.raises(beta_workflow.Rejected, match='existing'): beta_workflow.execute(**args)
    assert calls==['model','search','model']


def test_unauthorized_or_storage_failure_has_no_provider_calls():
    calls=[]
    def provider(*args): calls.append(args); raise AssertionError('provider called')
    class Closed(Ledger):
        def reserve(self,*args): return ('quota_exhausted',None,None)
    request={'project':'A synthetic clinic needs appointment scheduling support.','idempotency_key':str(uuid4())}
    with pytest.raises(beta_workflow.Rejected, match='quota_exhausted'):
        beta_workflow.execute(access_token='fixture',request=request,identity=lambda _:str(uuid4()),ledger=Closed(),
                              model=provider,search=provider,digest_key=b'x'*32,engine_version='fixture')
    assert not calls


def test_ledger_parameterizes_calls_and_requires_verified_tls():
    seen={}
    class Cursor:
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def execute(self,sql,params): seen['sql']=sql; seen['params']=params
        def fetchone(self): return ('admitted',)
    class Connection:
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def cursor(self): return Cursor()
    def connect(dsn,**kwargs): seen['options']=kwargs; return Connection()
    ledger=beta_ledger.Ledger('fixture',connect=connect)
    assert ledger.admit('test-input')=='admitted'
    assert seen['params']==('test-input',) and 'test-input' not in seen['sql']
    assert seen['options']['sslmode']=='verify-full' and seen['options']['prepare_threshold'] is None


def test_reported_usage_is_recorded_even_if_model_output_fails():
    class UsageLedger(Ledger):
        def __init__(self): super().__init__(); self.reports=[]
        def record_model_usage(self,*args): self.reports.append(args[-2:]); return True
    ledger=UsageLedger()
    def failed_model(*args): raise ValueError('invalid synthetic response')
    with pytest.raises(ValueError,match='invalid synthetic response'):
        beta_workflow.execute(access_token='fixture',request={'project':'A synthetic clinic needs appointment scheduling support.',
            'idempotency_key':str(uuid4())},identity=lambda _:str(uuid4()),ledger=ledger,model=failed_model,
            search=lambda *args:None,digest_key=b'x'*32,engine_version='fixture',model_usage=lambda:(120,40,None))
    assert ledger.reports==[('planning',(120,40,None))]
    assert ledger.state=='failed'


def test_usage_write_rejection_stops_subsequent_provider_calls():
    class ClosedLedger(Ledger):
        def record_model_usage(self,*args): return False
    ledger=ClosedLedger();calls=[]
    def model(*args): calls.append('model'); return {'understanding':'Synthetic','clarifications':[],'queries':['synthetic research']}
    def search(*args): calls.append('search'); raise AssertionError('search must not run')
    with pytest.raises(beta_workflow.Rejected,match='accounting_unavailable'):
        beta_workflow.execute(access_token='fixture',request={'project':'A synthetic clinic needs appointment scheduling support.',
            'idempotency_key':str(uuid4())},identity=lambda _:str(uuid4()),ledger=ledger,model=model,search=search,
            digest_key=b'x'*32,engine_version='fixture',model_usage=lambda:(None,None,None))
    assert calls==['model'] and ledger.state=='failed'
