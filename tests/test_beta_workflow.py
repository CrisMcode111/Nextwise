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
    def complete(self,user,discovery,attempt,lease,novelty,source_dates,quote_failures,metadata_conflicts,repeated_references):
        self.state='completed'; self.source_dates=source_dates; self.quote_failures=quote_failures
        self.metadata_conflicts=metadata_conflicts; self.repeated_references=repeated_references
        return [uuid4() for _ in novelty]
    def finish(self,user,discovery,attempt,lease,outcome): self.state=outcome; return True


@pytest.mark.parametrize('ack', [None, False, 'true', 1])
@pytest.mark.parametrize('continuation', [False, True])
def test_processing_acknowledgment_required_before_identity_or_provider(ack, continuation):
    calls=[]; ledger=Ledger()
    request={'project':'A synthetic clinic requires scheduling support.', 'idempotency_key':str(uuid4())}
    if ack is not None: request['processing_acknowledged']=ack
    if continuation: request.update(discovery_id=str(uuid4()),clarification='Synthetic answer')
    with pytest.raises(beta_workflow.Rejected, match='processing_acknowledgment_required'):
        beta_workflow.execute(access_token='fixture',request=request,identity=lambda _:calls.append('identity'),
            ledger=ledger,model=lambda *a:calls.append('model'),search=lambda *a:calls.append('search'),
            digest_key=b'x'*32,engine_version='fixture')
    assert calls==[] and ledger.state=='new' and ledger.stages==[]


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
    request={'processing_acknowledged':True,'project':'A synthetic clinic needs appointment scheduling support.','idempotency_key':str(uuid4())}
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


@pytest.mark.parametrize('count', [0, 1, 2])
def test_fewer_than_three_supported_recommendations_do_not_create_count_signal(count):
    ledger=Ledger()
    def model(prompt, schema, timeout):
        if schema is online.PLAN:
            assert 'Do not assume missing capabilities are gaps' in prompt
            return {'understanding':'Synthetic scheduling','clarifications':[],
                    'queries':['recent synthetic scheduling research']}
        item={key:'Unknown' for key in online.ITEM['properties']}
        item.update(innovation='Synthetic scheduling',project_area='Scheduling',
                    classification='concrete_ai_development',novelty_status='novelty_unverified',
                    source_quote=QUOTE)
        return {'recommendations':[{**item,'source_id':str(i+1)} for i in range(count)]}
    def search(query, timeout):
        return {'results':[{'url':f'https://example.com/evidence/{i}', 'content':QUOTE,
                            'published_date':'2025-01-01'} for i in range(2)]}
    result=beta_workflow.execute(access_token='fixture',
        request={'processing_acknowledged':True,'project':'A synthetic clinic needs appointment scheduling support.', 'idempotency_key':str(uuid4())},
        identity=lambda _:str(uuid4()),ledger=ledger,model=model,search=search,
        digest_key=b'x'*32,engine_version='fixture')
    assert len(result['recommendations'])==count
    assert ledger.state=='completed' and ledger.quote_failures==0
    assert ledger.source_dates==[True]*count
    assert 'missing' not in result.get('notice','').lower()


@pytest.mark.parametrize('conflicting,repeated', [(False,False),(True,False),(False,True),(True,True)])
def test_execution_signals_compare_only_observable_metadata_and_references(conflicting,repeated):
    ledger=Ledger(); search_count=0
    def model(prompt,schema,timeout):
        if schema is online.PLAN:
            return {'understanding':'Synthetic','clarifications':[],
                    'queries':['recent synthetic scheduling research','synthetic scheduling release research']}
        item={key:'Unknown' for key in online.ITEM['properties']}
        item.update(innovation='Synthetic scheduling',project_area='Scheduling',classification='concrete_ai_development',
                    novelty_status='novelty_unverified',source_id='1',source_quote=QUOTE)
        return {'recommendations':[item,item] if repeated else [item]}
    def search(query,timeout):
        nonlocal search_count
        search_count+=1
        return {'results':[{'url':'https://example.com/evidence','content':QUOTE,
                            'published_date':'2025-02-01' if conflicting and search_count==2 else '2025-01-01'}]}
    result=beta_workflow.execute(access_token='fixture',
        request={'processing_acknowledged':True,'project':'A synthetic clinic needs appointment scheduling support.','idempotency_key':str(uuid4())},
        identity=lambda _:str(uuid4()),ledger=ledger,model=model,search=search,
        digest_key=b'x'*32,engine_version='fixture')
    assert len(result['recommendations'])==1
    assert ledger.metadata_conflicts==int(conflicting)
    assert ledger.repeated_references==int(repeated)
    assert ledger.quote_failures==0


def test_unauthorized_or_storage_failure_has_no_provider_calls():
    calls=[]
    def provider(*args): calls.append(args); raise AssertionError('provider called')
    class Closed(Ledger):
        def reserve(self,*args): return ('quota_exhausted',None,None)
    request={'processing_acknowledged':True,'project':'A synthetic clinic needs appointment scheduling support.','idempotency_key':str(uuid4())}
    with pytest.raises(beta_workflow.Rejected, match='quota_exhausted'):
        beta_workflow.execute(access_token='fixture',request=request,identity=lambda _:str(uuid4()),ledger=Closed(),
                              model=provider,search=provider,digest_key=b'x'*32,engine_version='fixture')
    assert not calls


@pytest.mark.parametrize('scenario', [
    'invalid_project','invalid_language','invalid_idempotency','invalid_identity','invalid_digest_key',
    'identity_outage','reconciliation_outage','admission_outage','waiting','suspended','revoked',
    'reservation_outage','disabled','shutdown','quota_exhausted','active','existing',
    'idempotency_conflict','claim_outage','claim_rejected','planning_outage','planning_rejected',
    'invalid_continuation','continuation_outage','continuation_rejected',
])
def test_pre_execution_rejections_make_no_paid_calls(scenario):
    calls=[];user=str(uuid4());discovery=str(uuid4())
    class Guarded(Ledger):
        def reconcile_expired(self):
            if scenario=='reconciliation_outage': raise ConnectionError('fixture')
        def admit(self,user):
            if scenario=='admission_outage': raise ConnectionError('fixture')
            return scenario if scenario in ('waiting','suspended','revoked') else 'admitted'
        def reserve(self,*args):
            if scenario=='reservation_outage': raise ConnectionError('fixture')
            if scenario in ('disabled','shutdown','quota_exhausted','active','existing','idempotency_conflict'):
                return (scenario,None,None)
            return super().reserve(*args)
        def continue_discovery(self,*args):
            if scenario=='continuation_outage': raise ConnectionError('fixture')
            return None
        def claim(self,*args):
            if scenario=='claim_outage': raise ConnectionError('fixture')
            return False if scenario=='claim_rejected' else super().claim(*args)
        def consume(self,*args):
            if scenario=='planning_outage': raise ConnectionError('fixture')
            return False if scenario=='planning_rejected' else super().consume(*args)
    def identity(_):
        if scenario=='identity_outage': raise ConnectionError('fixture')
        return 'not-a-uuid' if scenario=='invalid_identity' else user
    def provider(*args): calls.append(args); raise AssertionError('provider called')
    request={'processing_acknowledged':True,'project':'A synthetic clinic needs appointment scheduling support.','idempotency_key':str(uuid4())}
    if scenario=='invalid_project': request['project']='short'
    if scenario=='invalid_language': request['language']='other'
    if scenario=='invalid_idempotency': request['idempotency_key']='not-a-uuid'
    if scenario in ('invalid_continuation','continuation_outage','continuation_rejected'):
        request.update(discovery_id=discovery,clarification='' if scenario=='invalid_continuation' else 'Synthetic clarification')
    with pytest.raises((beta_workflow.Rejected,ConnectionError)):
        beta_workflow.execute(access_token='fixture',request=request,identity=identity,ledger=Guarded(),
            model=provider,search=provider,digest_key=b'x' if scenario=='invalid_digest_key' else b'x'*32,engine_version='fixture')
    assert calls==[]


@pytest.mark.parametrize('blocked_stage,expected_calls', [('search',['planning']),('assessment',['planning','search'])])
@pytest.mark.parametrize('outage',[False,True])
def test_later_stage_rejection_makes_no_further_paid_calls(blocked_stage,expected_calls,outage):
    calls=[]
    class StageGuard(Ledger):
        def consume(self,*args):
            if args[-1]==blocked_stage:
                if outage: raise ConnectionError('fixture')
                return False
            return super().consume(*args)
    def model(prompt,schema,timeout):
        calls.append('planning' if schema is online.PLAN else 'assessment')
        return {'understanding':'Synthetic','clarifications':[],'queries':['recent synthetic scheduling research']}
    def search(query,timeout):
        calls.append('search');return {'results':[{'url':'https://example.com/evidence','content':QUOTE}]}
    with pytest.raises((beta_workflow.Rejected,ConnectionError)):
        beta_workflow.execute(access_token='fixture',
            request={'processing_acknowledged':True,'project':'A synthetic clinic needs appointment scheduling support.','idempotency_key':str(uuid4())},
            identity=lambda _:str(uuid4()),ledger=StageGuard(),model=model,search=search,
            digest_key=b'x'*32,engine_version='fixture')
    assert calls==expected_calls


def test_provider_timeout_stops_later_calls_and_marks_failure():
    calls=[];ledger=Ledger()
    def model(*args): calls.append('planning');raise TimeoutError('synthetic timeout')
    def search(*args): calls.append('search');raise AssertionError('unexpected search')
    with pytest.raises(TimeoutError):
        beta_workflow.execute(access_token='fixture',
            request={'processing_acknowledged':True,'project':'A synthetic clinic needs appointment scheduling support.','idempotency_key':str(uuid4())},
            identity=lambda _:str(uuid4()),ledger=ledger,model=model,search=search,
            digest_key=b'x'*32,engine_version='fixture')
    assert calls==['planning'] and ledger.state=='failed'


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
    assert seen['params']==('test-input',False) and 'test-input' not in seen['sql']
    assert seen['options']['sslmode']=='verify-full' and seen['options']['prepare_threshold'] is None


def test_reported_usage_is_recorded_even_if_model_output_fails():
    class UsageLedger(Ledger):
        def __init__(self): super().__init__(); self.reports=[]
        def record_model_usage(self,*args): self.reports.append(args[-2:]); return True
    ledger=UsageLedger()
    def failed_model(*args): raise ValueError('invalid synthetic response')
    with pytest.raises(ValueError,match='invalid synthetic response'):
        beta_workflow.execute(access_token='fixture',request={'processing_acknowledged':True,'project':'A synthetic clinic needs appointment scheduling support.',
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
        beta_workflow.execute(access_token='fixture',request={'processing_acknowledged':True,'project':'A synthetic clinic needs appointment scheduling support.',
            'idempotency_key':str(uuid4())},identity=lambda _:str(uuid4()),ledger=ledger,model=model,search=search,
            digest_key=b'x'*32,engine_version='fixture',model_usage=lambda:(None,None,None))
    assert calls==['model'] and ledger.state=='failed'
