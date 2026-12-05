"""Protected online MVP handler. External providers are never called at import."""
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler
from pathlib import Path
import sys
import time
import uuid
import socket
from urllib.error import HTTPError, URLError
from datetime import date,timedelta
from urllib.parse import urlsplit,parse_qs

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lib'))
import online
import github_ingestion
import beta_http
import beta_ledger
import beta_cookies
import beta_identity
import beta_workflow


def approved_legal_content():
    """Publish only a complete owner-approved bilingual configuration."""
    if os.environ.get('NEXTWISE_BETA_LEGAL_APPROVED')!='1': return None
    raw=os.environ.get('NEXTWISE_BETA_LEGAL_CONTENT','')
    if not raw or len(raw)>100000: return None
    try: content=json.loads(raw)
    except (ValueError,TypeError): return None
    if not isinstance(content,dict) or set(content)!={'en','fr'}: return None
    for language in ('en','fr'):
        sections=content[language]
        if not isinstance(sections,dict) or set(sections)!={'privacy','terms','beta'}: return None
        if any(not isinstance(value,str) or not value.strip() or len(value)>16000 for value in sections.values()): return None
    return content


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def respond(self,status,value,extra_headers=()):
        raw=json.dumps(value,ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        for key,val in {'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store',
                        'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Content-Length':str(len(raw))}.items(): self.send_header(key,val)
        for key,val in extra_headers: self.send_header(key,val)
        self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        query=parse_qs(urlsplit(self.path).query)
        if query.get('route')==['legal']:
            content=approved_legal_content()
            self.respond(200,{'available':bool(content),'content':content}); return
        if query.get('route')==['auth_callback']:
            self.auth_route('auth_callback',query); return
        self.respond(200,{'mode':'online','configured':self.is_isolated_dev() and all(os.environ.get(k) for k in
            ('NEXTWISE_ACCESS_TOKEN','OPENAI_API_KEY','TAVILY_API_KEY'))})
    def auth_route(self,route,query):
        if os.environ.get('NEXTWISE_BETA_AUTH_ENABLED')!='1':
            self.respond(503,{'message':'Authentication is unavailable.'}); return
        try:
            config={'auth_url':os.environ['NEXTWISE_AUTH_URL'],'key':os.environ['NEXTWISE_AUTH_PUBLISHABLE_KEY'],
                    'callback':os.environ['NEXTWISE_AUTH_CALLBACK'],
                    'allowlist':set(os.environ['NEXTWISE_AUTH_CALLBACK_ALLOWLIST'].split(','))}
            ledger=beta_ledger.Ledger(os.environ['NEXTWISE_DATABASE_URL'])
            status,body,headers=beta_http.handle(route,self.command,self.headers,query,config,ledger)
            self.respond(status,body,headers)
        except Exception:
            self.respond(503,{'message':'Authentication is unavailable.'})
    def beta_discovery(self,route):
        if os.environ.get('NEXTWISE_BETA_DISCOVERY_ENABLED')!='1' or os.environ.get('NEXTWISE_BETA_AUTH_ENABLED')!='1':
            self.respond(503,{'message':'Controlled beta discovery is unavailable.'}); return
        try:
            callback=os.environ['NEXTWISE_AUTH_CALLBACK']
            if callback not in os.environ['NEXTWISE_AUTH_CALLBACK_ALLOWLIST'].split(',') or not beta_cookies.check_origin(
                    self.headers.get('Origin'),callback,self.headers.get('Sec-Fetch-Site')):
                self.respond(403,{'message':'Request origin is not allowed.'}); return
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=20000 or self.headers.get('Content-Type','').split(';')[0]!='application/json': raise ValueError()
            data=json.loads(self.rfile.read(length).decode('utf-8'))
            if not isinstance(data,dict): raise ValueError()
            ledger=beta_ledger.Ledger(os.environ['NEXTWISE_DATABASE_URL'])
            if not ledger.http_allowance(route):
                self.respond(429,{'message':'Please try again later.'}); return
            ledger.admission_legal_approved=approved_legal_content() is not None
            access=beta_cookies.read(self.headers.get('Cookie',''),'access')
            def identify(token):
                return beta_identity.verified_google_user(os.environ['NEXTWISE_AUTH_URL'],os.environ['NEXTWISE_AUTH_PUBLISHABLE_KEY'],token)
            if route=='feedback':
                if set(data)-{'discovery_id','recommendation_id','event_type','evaluation','comment','idempotency_key'}: raise ValueError()
                user=identify(access)
                event=ledger.feedback(user,data['discovery_id'],data.get('recommendation_id'),data['event_type'],
                                      data['evaluation'],data.get('comment'),data['idempotency_key'])
                if not event: self.respond(400,{'message':'Feedback could not be accepted.'}); return
                self.respond(200,{'event_id':str(event)}); return
            digest_key=os.environ['NEXTWISE_DIGEST_KEY'].encode('utf-8')
            openai_key=os.environ['OPENAI_API_KEY']; tavily_key=os.environ['TAVILY_API_KEY']
            if not openai_key or not tavily_key: raise ValueError()
            reported_usage=None
            def model(prompt,schema,timeout):
                nonlocal reported_usage
                reported_usage=None
                def transport(url,token,body,deadline):
                    nonlocal reported_usage
                    response=online.post_json(url,token,body,deadline)
                    usage=response.get('usage') if isinstance(response,dict) else None
                    usage=usage if isinstance(usage,dict) else {}
                    def count(value):
                        return value if type(value) is int and 0<=value<=2147483647 else None
                    input_tokens=count(usage.get('input_tokens'));output_tokens=count(usage.get('output_tokens'))
                    details=usage.get('input_tokens_details');details=details if isinstance(details,dict) else {}
                    cached=count(details.get('cached_tokens'))
                    if input_tokens is None or (cached is not None and cached>input_tokens): cached=None
                    reported_usage=(input_tokens,output_tokens,cached)
                    return response
                return online.openai(prompt,schema,openai_key,timeout,transport=transport)
            def take_model_usage():
                nonlocal reported_usage
                value=reported_usage;reported_usage=None;return value
            search_count=0
            def search(query,timeout):
                nonlocal search_count
                search_count+=1
                options={'query':query,'search_depth':'basic','max_results':5,'auto_parameters':False,
                         'include_answer':False,'include_raw_content':False,'include_published_date':True}
                if search_count<=2: options['start_date']=(date.today()-timedelta(days=90)).isoformat()
                return online.post_json('https://api.tavily.com/search',tavily_key,options,timeout)
            result=beta_workflow.execute(access_token=access,request=data,identity=identify,ledger=ledger,model=model,search=search,
                                         digest_key=digest_key,engine_version='e507f1d-beta-1',model_usage=take_model_usage)
            if not result['clarifications']:
                from datetime import datetime,timezone
                result['completed_at']=datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
            self.respond(200,result)
        except beta_workflow.Rejected as exc:
            reason=str(exc)
            status=400 if reason=='processing_acknowledgment_required' else 429 if reason=='quota_exhausted' else 403 if reason in ('waiting','suspended','revoked','not_admitted') else 409 if reason in ('active','existing','idempotency_conflict','continuation_unavailable') else 503
            self.respond(status,{'message':'Discovery is unavailable.','reason':reason})
        except online.ProviderFailure as exc:
            if exc.kind=='search_query_blocked':
                self.respond(422,{'message':'Discovery stopped before search. Review the project for sensitive information; the planning call may have used your allowance.','reason':'search_query_blocked'}); return
            self.respond(400,{'message':'The request could not be accepted.'})
        except (ValueError,TypeError,KeyError):
            self.respond(400,{'message':'The request could not be accepted.'})
        except Exception:
            self.respond(503,{'message':'Discovery is unavailable.'})
    def beta_admission(self):
        if os.environ.get('NEXTWISE_BETA_AUTH_ENABLED')!='1':
            self.respond(503,{'message':'Authentication is unavailable.'}); return
        try:
            callback=os.environ['NEXTWISE_AUTH_CALLBACK']
            if callback not in os.environ['NEXTWISE_AUTH_CALLBACK_ALLOWLIST'].split(',') or not beta_cookies.check_origin(
                    self.headers.get('Origin'),callback,self.headers.get('Sec-Fetch-Site')):
                self.respond(403,{'message':'Request origin is not allowed.'}); return
            if self.headers.get('Content-Length','0') not in ('0',''): raise ValueError()
            ledger=beta_ledger.Ledger(os.environ['NEXTWISE_DATABASE_URL'])
            if not ledger.http_allowance('admission'):
                self.respond(429,{'message':'Please try again later.'}); return
            ledger.admission_legal_approved=approved_legal_content() is not None
            access=beta_cookies.read(self.headers.get('Cookie',''),'access')
            user=beta_identity.verified_google_user(os.environ['NEXTWISE_AUTH_URL'],os.environ['NEXTWISE_AUTH_PUBLISHABLE_KEY'],access)
            admission=ledger.admit(user)
            self.respond(200,{'user_id':user,'status':admission})
        except (ValueError,TypeError,KeyError):
            self.respond(401,{'message':'Authentication is unavailable.'})
        except Exception:
            self.respond(503,{'message':'Admission is unavailable.'})
    def beta_admin(self,route):
        if os.environ.get('NEXTWISE_BETA_AUTH_ENABLED')!='1':
            self.respond(503,{'message':'Administration is unavailable.'}); return
        try:
            callback=os.environ['NEXTWISE_AUTH_CALLBACK']
            if callback not in os.environ['NEXTWISE_AUTH_CALLBACK_ALLOWLIST'].split(',') or not beta_cookies.check_origin(
                    self.headers.get('Origin'),callback,self.headers.get('Sec-Fetch-Site')):
                self.respond(403,{'message':'Request origin is not allowed.'}); return
            length=int(self.headers.get('Content-Length','0'))
            values=None
            if route in ('admin_export_dispose','admin_export_start','admin_export_review','admin_export_text','admin_export_decide','admin_limits','admin_user_state','admin_registration','admin_users_page','admin_case_review','admin_evolution_create','admin_evolution_decide','admin_evolution_edit','admin_evolution_related','admin_cases_page','admin_evolutions_page','admin_audit_page','admin_account_export','admin_erase_account','admin_prepare_auth_deletion','admin_billing_get','admin_billing_record','admin_case_observations','admin_privacy_review','admin_privacy_decide','admin_retention_hold','admin_retention_holds','admin_privacy_text','admin_privacy_apply_text'):
                if not 0<length<=(16384 if route=='admin_privacy_apply_text' else 8192 if route in ('admin_evolution_create','admin_evolution_edit','admin_privacy_decide','admin_export_decide') else 8192 if route=='admin_export_dispose' else 4096 if route in ('admin_case_review','admin_retention_hold') else 1024) or self.headers.get('Content-Type','').split(';')[0]!='application/json': raise ValueError()
                values=json.loads(self.rfile.read(length).decode('utf-8'))
                if route=='admin_export_dispose':
                    if not isinstance(values,dict) or set(values)!={'user_id','request_id','reason'} or not isinstance(values['reason'],str) or not values['reason'].strip() or len(values['reason'])>2000: raise ValueError()
                    for key in ('user_id','request_id'): values[key]=str(uuid.UUID(values[key]))
                elif route=='admin_export_start':
                    if not isinstance(values,dict) or set(values)!={'user_id'}: raise ValueError()
                    values['user_id']=str(uuid.UUID(values['user_id']))
                elif route in ('admin_export_text','admin_export_decide'):
                    keys={'user_id','request_id','kind','id'} | ({'rationale','review_date','fingerprint','excerpt'} if route=='admin_export_decide' else set())
                    if not isinstance(values,dict) or set(values)!=keys or values['kind'] not in ('case','evolution'): raise ValueError()
                    for key in ('user_id','request_id','id'): values[key]=str(uuid.UUID(values[key]))
                    if route=='admin_export_decide':
                        if not isinstance(values['rationale'],str) or not values['rationale'].strip() or len(values['rationale'])>2000: raise ValueError()
                        if not isinstance(values['fingerprint'],str) or len(values['fingerprint'])!=64 or any(c not in '0123456789abcdef' for c in values['fingerprint']): raise ValueError()
                        if values['excerpt'] is not None and (not isinstance(values['excerpt'],str) or not 1<=len(values['excerpt'])<=4000): raise ValueError()
                        if not isinstance(values['review_date'],str) or date.fromisoformat(values['review_date']).isoformat()!=values['review_date']: raise ValueError()
                elif route=='admin_export_review':
                    if not isinstance(values,dict) or set(values)!={'user_id','request_id','after_time','after_user','disclose'} or type(values['disclose']) is not bool: raise ValueError()
                    for key in ('user_id','request_id'): values[key]=str(uuid.UUID(values[key]))
                    if (values['after_time'] is None)!=(values['after_user'] is None): raise ValueError()
                    if values['after_time'] is not None:
                        from datetime import datetime
                        if not isinstance(values['after_time'],str) or len(values['after_time'])>40: raise ValueError()
                        stamp=datetime.fromisoformat(values['after_time'].replace('Z','+00:00'))
                        if stamp.tzinfo is None: raise ValueError()
                        values['after_time']=stamp.isoformat();values['after_user']=str(uuid.UUID(values['after_user']))
                elif route=='admin_limits':
                    limits={'version':9223372036854775807,'max_admitted':10000,'user_daily':10000,'user_monthly':10000,'global_daily':100000,'global_monthly':100000}
                    if not isinstance(values,dict) or set(values)!=set(limits) or any(type(values[k]) is not int or not 0<=values[k]<=v for k,v in limits.items()): raise ValueError()
                elif route in ('admin_evolution_create','admin_evolution_edit'):
                    limits={'record_type':100,'finding':1000,'component':200,'baseline':100,'candidate':100,'criteria':1000,'outcome':1000,'rollback':200}
                    if not isinstance(values,dict) or set(values)!=(set(limits)|{'case_id'}|({'id','version'} if route=='admin_evolution_edit' else set())) or any(not isinstance(values[k],str) or len(values[k])>limit for k,limit in limits.items()): raise ValueError()
                    if not values['record_type'].strip() or not values['finding'].strip(): raise ValueError()
                    values['case_id']=str(uuid.UUID(values['case_id']))
                    if route=='admin_evolution_edit':
                        if type(values['version']) is not int or not 1<=values['version']<=9223372036854775807: raise ValueError()
                        values['id']=str(uuid.UUID(values['id']))
                elif route=='admin_evolution_related':
                    if not isinstance(values,dict) or set(values)!={'id','version','case_ids'} or type(values['version']) is not int or not 1<=values['version']<=9223372036854775807 or not isinstance(values['case_ids'],list) or len(values['case_ids'])>20: raise ValueError()
                    values['id']=str(uuid.UUID(values['id']))
                    values['case_ids']=[str(uuid.UUID(case)) for case in values['case_ids']]
                    if len(set(values['case_ids']))!=len(values['case_ids']): raise ValueError()
                elif route=='admin_evolution_decide':
                    if not isinstance(values,dict) or set(values)!={'id','version','decision'} or type(values['version']) is not int or not 1<=values['version']<=9223372036854775807 or values['decision'] not in ('approved','rejected'): raise ValueError()
                    values['id']=str(uuid.UUID(values['id']))
                elif route=='admin_case_review':
                    if not isinstance(values,dict) or set(values)!={'id','version','status','hypothesis','resolution','validated'}: raise ValueError()
                    if type(values['version']) is not int or not 1<=values['version']<=9223372036854775807 or type(values['validated']) is not bool: raise ValueError()
                    if values['status'] not in ('open','under_review','confirmed','rejected','inconclusive','resolved'): raise ValueError()
                    if any(not isinstance(values[k],str) or len(values[k])>1000 for k in ('hypothesis','resolution')): raise ValueError()
                    values['id']=str(uuid.UUID(values['id']))
                elif route in ('admin_billing_get','admin_billing_record'):
                    keys={'provider','month'} | ({'expected','total_microusd','source'} if route=='admin_billing_record' else set())
                    if not isinstance(values,dict) or set(values)!=keys or values['provider'] not in ('openai','tavily'): raise ValueError()
                    month=values['month']
                    if not isinstance(month,str) or len(month)!=7 or month[4]!='-': raise ValueError()
                    parsed=date.fromisoformat(month+'-01')
                    if parsed.year<2000 or parsed.year>2100 or parsed.strftime('%Y-%m')!=month: raise ValueError()
                    values['month']=parsed.isoformat()
                    if route=='admin_billing_record' and (type(values['expected']) is not int or not 0<=values['expected']<=1000000000 or type(values['total_microusd']) is not int or not 0<=values['total_microusd']<=1000000000000 or values['source'] not in ('invoice','dashboard')): raise ValueError()
                elif route in ('admin_erase_account','admin_prepare_auth_deletion'):
                    if not isinstance(values,dict) or set(values)!={'user_id'}: raise ValueError()
                    values['user_id']=str(uuid.UUID(values['user_id']))
                elif route in ('admin_privacy_text','admin_privacy_apply_text'):
                    keys={'user_id','kind','id'} | ({'action','field','fragment','rationale','fingerprint'} if route=='admin_privacy_apply_text' else set())
                    if not isinstance(values,dict) or set(values)!=keys or values['kind'] not in ('case','evolution'): raise ValueError()
                    values['user_id']=str(uuid.UUID(values['user_id']));values['id']=str(uuid.UUID(values['id']))
                    if route=='admin_privacy_apply_text':
                        fields={'case':('observation','hypothesis','resolution'),'evolution':('generalized_finding','affected_component','baseline_version','candidate_version','evaluation_criteria','experiment_outcome','rollback_reference')}
                        if values['action'] not in ('redact','erase') or values['field'] not in fields[values['kind']]: raise ValueError()
                        if not isinstance(values['fragment'],str) or not 1<=len(values['fragment'])<=500: raise ValueError()
                        if not isinstance(values['rationale'],str) or not values['rationale'].strip() or len(values['rationale'])>2000: raise ValueError()
                        if not isinstance(values['fingerprint'],str) or len(values['fingerprint'])!=64 or any(c not in '0123456789abcdef' for c in values['fingerprint']): raise ValueError()
                elif route=='admin_retention_hold':
                    if not isinstance(values,dict) or set(values)!={'discovery_id','category','active','rationale','review_date'} or values['category'] not in ('accounting','security','legal') or type(values['active']) is not bool: raise ValueError()
                    values['discovery_id']=str(uuid.UUID(values['discovery_id']))
                    if values['active']:
                        if not isinstance(values['rationale'],str) or not values['rationale'].strip() or len(values['rationale'])>2000: raise ValueError()
                        if not isinstance(values['review_date'],str) or date.fromisoformat(values['review_date']).isoformat()!=values['review_date']: raise ValueError()
                    elif values['rationale'] is not None or values['review_date'] is not None: raise ValueError()
                elif route=='admin_privacy_decide':
                    if not isinstance(values,dict) or set(values)!={'user_id','kind','id','rationale','review_date','fingerprint','excerpt'} or values['kind'] not in ('case','evolution'): raise ValueError()
                    values['user_id']=str(uuid.UUID(values['user_id']));values['id']=str(uuid.UUID(values['id']))
                    if not isinstance(values['rationale'],str) or not values['rationale'].strip() or len(values['rationale'])>2000: raise ValueError()
                    if not isinstance(values['fingerprint'],str) or len(values['fingerprint'])!=64 or any(c not in '0123456789abcdef' for c in values['fingerprint']): raise ValueError()
                    if values['excerpt'] is not None and (not isinstance(values['excerpt'],str) or not 1<=len(values['excerpt'])<=4000): raise ValueError()
                    if not isinstance(values['review_date'],str) or date.fromisoformat(values['review_date']).isoformat()!=values['review_date']: raise ValueError()
                elif route in ('admin_account_export','admin_privacy_review','admin_retention_holds'):
                    keys={'user_id','after_time','after_user'} | ({'kind'} if route=='admin_account_export' else set())
                    if not isinstance(values,dict) or set(values)!=keys or (route=='admin_account_export' and values['kind'] not in ('account','discoveries','feedback','recommendations','attempts','signals','administration')): raise ValueError()
                    values['user_id']=str(uuid.UUID(values['user_id']))
                    if (values['after_time'] is None)!=(values['after_user'] is None) or (route=='admin_account_export' and values['kind']=='account' and values['after_time'] is not None): raise ValueError()
                    if values['after_time'] is not None:
                        from datetime import datetime
                        if not isinstance(values['after_time'],str) or len(values['after_time'])>40: raise ValueError()
                        stamp=datetime.fromisoformat(values['after_time'].replace('Z','+00:00'))
                        if stamp.tzinfo is None: raise ValueError()
                        values['after_time']=stamp.isoformat();values['after_user']=str(uuid.UUID(values['after_user']))
                elif route in ('admin_users_page','admin_cases_page','admin_evolutions_page','admin_audit_page','admin_case_observations'):
                    keys={'after_time','after_user'} | ({'case_id'} if route=='admin_case_observations' else set())
                    if not isinstance(values,dict) or set(values)!=keys: raise ValueError()
                    if route=='admin_case_observations': values['case_id']=str(uuid.UUID(values['case_id']))
                    if (values['after_time'] is None)!=(values['after_user'] is None): raise ValueError()
                    if values['after_time'] is not None:
                        from datetime import datetime
                        if not isinstance(values['after_time'],str) or len(values['after_time'])>40: raise ValueError()
                        stamp=datetime.fromisoformat(values['after_time'].replace('Z','+00:00'))
                        if stamp.tzinfo is None: raise ValueError()
                        values['after_time']=stamp.isoformat();values['after_user']=str(uuid.UUID(values['after_user']))
                elif route=='admin_registration':
                    if not isinstance(values,dict) or set(values)!={'version','enabled'} or type(values['version']) is not int or not 1<=values['version']<=9223372036854775807 or type(values['enabled']) is not bool: raise ValueError()
                else:
                    if not isinstance(values,dict) or set(values)!={'user_id','expected','state'} or values['expected'] not in ('waiting','admitted','suspended','revoked') or values['state'] not in ('waiting','suspended','revoked'): raise ValueError()
                    values['user_id']=str(uuid.UUID(values['user_id']))
            elif length!=0: raise ValueError()
            owner=uuid.UUID(os.environ['NEXTWISE_BETA_OWNER_USER_ID'])
            ledger=beta_ledger.Ledger(os.environ['NEXTWISE_DATABASE_URL'])
            if route!='admin_shutdown' and not ledger.http_allowance('admission'):
                self.respond(429,{'message':'Please try again later.'}); return
            token=beta_cookies.read(self.headers.get('Cookie',''),'access')
            user=uuid.UUID(beta_identity.verified_google_user(os.environ['NEXTWISE_AUTH_URL'],os.environ['NEXTWISE_AUTH_PUBLISHABLE_KEY'],token))
            if user!=owner:
                self.respond(403,{'message':'Administration is unavailable.'}); return
            if route=='admin_shutdown':
                self.respond(200,{'changed':ledger.admin_shutdown(str(user))}); return
            if route=='admin_expire_feedback':
                self.respond(200,{'removed':ledger.admin_expire_feedback(str(user))}); return
            if route=='admin_expire_usage':
                self.respond(200,{'removed':ledger.admin_expire_usage(str(user))}); return
            if route=='admin_erase_account':
                result=ledger.admin_erase_account_batch(str(user),values['user_id'])
                if result is None: self.respond(404,{'message':'Account not found.'}); return
                self.respond(200,result); return
            if route=='admin_export_start':
                request_id=ledger.admin_start_privacy_export(str(user),values['user_id'])
                if request_id is None: self.respond(409,{'message':'Export request cannot be started.'}); return
                self.respond(200,{'request_id':str(request_id)}); return
            if route=='admin_export_dispose':
                if not ledger.admin_dispose_privacy_export(str(user),values): self.respond(409,{'message':'Export request cannot be disposed.'}); return
                self.respond(200,{'disposed':True}); return
            if route=='admin_export_review':
                items=ledger.admin_privacy_export_page(values)
                if items is None: self.respond(404,{'message':'Export request is unavailable.'}); return
                more=len(items)>100;items=items[:100];last=items[-1] if more else None
                self.respond(200,{'items':items,'next':{'after_time':last['created_at'],'after_user':last['id']} if last else None}); return
            if route=='admin_export_text':
                result=ledger.admin_privacy_export_text(values)
                if result is None: self.respond(404,{'message':'Review item is unavailable.'}); return
                self.respond(200,result); return
            if route=='admin_export_decide':
                if not ledger.admin_privacy_export_decide(str(user),values): self.respond(409,{'message':'Review changed or could not be recorded.'}); return
                self.respond(200,{'recorded':True}); return
            if route=='admin_privacy_review':
                items=ledger.admin_privacy_review_page(values)
                more=len(items)>100;items=items[:100];last=items[-1] if more else None
                self.respond(200,{'items':items,'next':{'after_time':last['created_at'],'after_user':last['id']} if last else None}); return
            if route=='admin_privacy_text':
                result=ledger.admin_privacy_review_text(values)
                if result is None: self.respond(404,{'message':'Review item is unavailable.'}); return
                self.respond(200,result); return
            if route=='admin_privacy_apply_text':
                if not ledger.admin_privacy_apply_text(str(user),values):
                    self.respond(409,{'message':'Review changed or the fragment is not unique.'}); return
                self.respond(200,{'updated':True}); return
            if route=='admin_privacy_decide':
                if not ledger.admin_privacy_review_decide(str(user),values):
                    self.respond(409,{'message':'Review changed or could not be recorded.'}); return
                self.respond(200,{'recorded':True}); return
            if route=='admin_retention_hold':
                if not ledger.admin_set_retention_hold(str(user),values):
                    self.respond(409,{'message':'Retention hold could not be changed.'}); return
                self.respond(200,{'updated':True}); return
            if route=='admin_retention_holds':
                items=ledger.admin_retention_holds_page(values)
                more=len(items)>100;items=items[:100];last=items[-1] if more else None
                self.respond(200,{'items':items,'next':{'after_time':last['created_at'],'after_user':last['id']} if last else None}); return
            if route=='admin_prepare_auth_deletion':
                self.respond(200,{'status':ledger.admin_prepare_auth_deletion(str(user),values['user_id'])}); return
            if route=='admin_billing_get':
                self.respond(200,ledger.admin_billing_observation(values['provider'],values['month'])); return
            if route=='admin_billing_record':
                if not ledger.admin_record_billing_observation(str(user),values):
                    self.respond(409,{'message':'Billing record changed. Reload and retry.'}); return
                self.respond(200,{'recorded':True}); return
            if route=='admin_case_observations':
                items=ledger.admin_case_observations(values['case_id'],values['after_time'],values['after_user'])
                if items is None: self.respond(404,{'message':'Case not found.'}); return
                more=len(items)>100;items=items[:100];last=items[-1] if more else None
                self.respond(200,{'observations':items,'next':{'after_time':last['created_at'],'after_user':last['id']} if last else None}); return
            if route=='admin_limits':
                if not ledger.admin_update_limits(str(user),values):
                    self.respond(409,{'message':'Settings changed. Refresh and retry.'}); return
                self.respond(200,{'updated':True}); return
            if route=='admin_registration':
                legal_approved=approved_legal_content() is not None
                if values['enabled'] and not legal_approved:
                    self.respond(403,{'message':'Legal approval is required.'}); return
                if not ledger.admin_set_registration(str(user),values['version'],values['enabled'],legal_approved):
                    self.respond(409,{'message':'Settings changed. Refresh and retry.'}); return
                self.respond(200,{'updated':True}); return
            if route=='admin_account_export':
                items=ledger.admin_account_export(values)
                if items is None: raise ValueError()
                more=len(items)>100;items=items[:100];last=items[-1] if more else None
                self.respond(200,{'user_id':values['user_id'],'kind':values['kind'],'records':items,'next':{'after_time':last['created_at'],'after_user':last['id']} if last else None}); return
            if route in ('admin_cases_page','admin_evolutions_page','admin_audit_page'):
                kind={'admin_cases_page':'cases','admin_evolutions_page':'records','admin_audit_page':'audit'}[route]
                items=ledger.admin_review_page(kind,values['after_time'],values['after_user'])
                more=len(items)>100;items=items[:100];last=items[-1] if more else None
                self.respond(200,{kind:items,'next':{'after_time':last['created_at'],'after_user':last['id']} if last else None}); return
            if route=='admin_evolutions':
                self.respond(200,{'records':ledger.admin_evolutions(),'limit':100}); return
            if route=='admin_evolution_create':
                record=ledger.admin_create_evolution(str(user),values)
                if not record: self.respond(409,{'message':'Record could not be created.'}); return
                self.respond(200,{'id':str(record)}); return
            if route=='admin_evolution_edit':
                if not ledger.admin_edit_evolution(str(user),values):
                    self.respond(409,{'message':'Record could not be updated.'}); return
                self.respond(200,{'updated':True}); return
            if route=='admin_evolution_related':
                if not ledger.admin_set_evolution_related(str(user),values):
                    self.respond(409,{'message':'Related cases could not be updated.'}); return
                self.respond(200,{'updated':True}); return
            if route=='admin_evolution_decide':
                if not ledger.admin_decide_evolution(str(user),values):
                    self.respond(409,{'message':'Record could not be decided.'}); return
                self.respond(200,{'updated':True}); return
            if route=='admin_cases':
                self.respond(200,{'cases':ledger.admin_cases(),'limit':100}); return
            if route=='admin_case_review':
                if not ledger.admin_review_case(str(user),values):
                    self.respond(409,{'message':'Case could not be updated. Refresh and retry.'}); return
                self.respond(200,{'updated':True}); return
            if route=='admin_users_page':
                page=ledger.admin_users_page(values['after_time'],values['after_user'])
                users=page['users'];more=len(users)>100;users=users[:100]
                last=users[-1] if more else None
                self.respond(200,{'users':users,'next':{'after_time':last['queued_at'],'after_user':last['user_id']} if last else None}); return
            if route=='admin_users':
                self.respond(200,{'users':ledger.admin_users(),'limit':200}); return
            if route=='admin_user_state':
                if not ledger.admin_set_user_state(str(user),values['user_id'],values['expected'],values['state']):
                    self.respond(409,{'message':'User state changed. Refresh and retry.'}); return
                self.respond(200,{'updated':True}); return
            self.respond(200,ledger.admin_overview())
        except (ValueError,TypeError,KeyError):
            self.respond(401,{'message':'Administration is unavailable.'})
        except Exception:
            self.respond(503,{'message':'Administration is unavailable.'})
    def beta_github(self):
        if os.environ.get('NEXTWISE_BETA_AUTH_ENABLED')!='1':
            self.respond(503,{'message':'Repository reading is unavailable.'}); return
        try:
            callback=os.environ['NEXTWISE_AUTH_CALLBACK']
            if callback not in os.environ['NEXTWISE_AUTH_CALLBACK_ALLOWLIST'].split(',') or not beta_cookies.check_origin(
                    self.headers.get('Origin'),callback,self.headers.get('Sec-Fetch-Site')):
                self.respond(403,{'message':'Request origin is not allowed.'}); return
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=4096 or self.headers.get('Content-Type','').split(';')[0]!='application/json': raise ValueError()
            data=json.loads(self.rfile.read(length).decode('utf-8'))
            if not isinstance(data,dict) or set(data)!={'url'}: raise ValueError()
            ledger=beta_ledger.Ledger(os.environ['NEXTWISE_DATABASE_URL'])
            if not ledger.http_allowance('github'):
                self.respond(429,{'message':'Please try again later.'}); return
            ledger.admission_legal_approved=approved_legal_content() is not None
            token=beta_cookies.read(self.headers.get('Cookie',''),'access')
            user=beta_identity.verified_google_user(os.environ['NEXTWISE_AUTH_URL'],os.environ['NEXTWISE_AUTH_PUBLISHABLE_KEY'],token)
            if ledger.admit(user)!='admitted':
                self.respond(403,{'message':'Beta access is required.'}); return
            self.respond(200,github_ingestion.extract(data['url']))
        except (ValueError,TypeError,KeyError):
            self.respond(400,{'message':'The public repository could not be read.'})
        except Exception:
            self.respond(503,{'message':'Repository reading is unavailable.'})
    @staticmethod
    def is_isolated_dev():
        # The legacy shared code has no admission or quota ledger. It is never a
        # public-beta authorization mechanism and cannot run in Vercel deployments.
        return os.environ.get('NEXTWISE_ISOLATED_DEV_MODE')=='1' and not os.environ.get('VERCEL') and not os.environ.get('VERCEL_ENV')
    def do_POST(self):
        query=parse_qs(urlsplit(self.path).query)
        routes=query.get('route',[])
        if len(routes)==1 and routes[0] in ('auth_start','auth_refresh','auth_logout'):
            self.auth_route(routes[0],query); return
        if routes==['admission']:
            self.beta_admission(); return
        if len(routes)==1 and routes[0] in ('admin_export_dispose','admin_expire_usage','admin_export_start','admin_export_review','admin_export_text','admin_export_decide','admin_overview','admin_shutdown','admin_limits','admin_users','admin_user_state','admin_registration','admin_users_page','admin_cases','admin_case_review','admin_evolutions','admin_evolution_create','admin_evolution_decide','admin_evolution_edit','admin_evolution_related','admin_cases_page','admin_evolutions_page','admin_audit_page','admin_account_export','admin_expire_feedback','admin_erase_account','admin_prepare_auth_deletion','admin_billing_get','admin_billing_record','admin_case_observations','admin_privacy_review','admin_privacy_decide','admin_retention_hold','admin_retention_holds','admin_privacy_text','admin_privacy_apply_text'):
            self.beta_admin(routes[0]); return
        if routes==['github'] and not self.is_isolated_dev():
            self.beta_github(); return
        if len(routes)==1 and routes[0] in ('discover','feedback') and not self.is_isolated_dev():
            self.beta_discovery(routes[0]); return
        if not self.is_isolated_dev():
            self.respond(503,{'message':'Controlled beta discovery is not configured.'}); return
        expected=os.environ.get('NEXTWISE_ACCESS_TOKEN','')
        supplied=self.headers.get('X-Nextwise-Access','')
        if len(expected)<32 or not hmac.compare_digest(expected,supplied):
            self.respond(403,{'message':'Access is unavailable or the access code is invalid.'}); return
        if self.headers.get('Sec-Fetch-Site')=='cross-site':
            self.respond(403,{'message':'Open this application directly.'}); return
        parsed=urlsplit(self.path)
        route=parse_qs(parsed.query).get('route',['github' if parsed.path=='/api/github' else 'discover'])
        if route==['github']:
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=4096 or self.headers.get('Content-Type','').split(';')[0]!='application/json': raise ValueError()
                data=json.loads(self.rfile.read(length).decode('utf-8'))
                if not isinstance(data,dict) or set(data)!={'url'}: raise ValueError()
                self.respond(200,github_ingestion.extract(data['url']))
            except Exception:
                self.respond(400,{'message':'The public repository could not be read. Check its URL or paste a description.'})
            return
        if route!=['discover']:
            self.respond(404,{'message':'Unknown action.'}); return
        openai_key=os.environ.get('OPENAI_API_KEY',''); tavily_key=os.environ.get('TAVILY_API_KEY','')
        if not openai_key or not tavily_key:
            self.respond(503,{'message':'Online discovery has not been configured by the owner.'}); return
        request_id=uuid.uuid4().hex
        started=time.monotonic()
        stage='input_validation'
        def event(outcome, kind=None, status=None, duration=None, details=None):
            record={'event':'discovery','request_id':request_id,'stage':stage,'outcome':outcome,
                    'duration_ms':round((time.monotonic()-started if duration is None else duration)*1000)}
            if kind: record['kind']=kind
            if status is not None: record['http_status']=status
            if details: record['details']=details
            print(json.dumps(record),flush=True)
        def run_stage(name, fn):
            nonlocal stage
            stage=name
            begin=time.monotonic()
            try:
                result=fn()
            except Exception as exc:
                status=exc.status if isinstance(exc,online.ProviderFailure) else exc.code if isinstance(exc,HTTPError) and isinstance(exc.code,int) else None
                if status is not None: kind='provider_http_status'
                elif isinstance(exc,(TimeoutError,socket.timeout)) or (isinstance(exc,URLError) and isinstance(exc.reason,(TimeoutError,socket.timeout))): kind='timeout'
                elif isinstance(exc,online.ProviderFailure): kind=exc.kind
                else: kind='internal_failure'
                event('failure',kind,status,time.monotonic()-begin,exc.details if isinstance(exc,online.ProviderFailure) else None)
                raise
            event('success',duration=time.monotonic()-begin)
            return result
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=20000 or self.headers.get('Content-Type','').split(';')[0]!='application/json': raise ValueError()
            data=json.loads(self.rfile.read(length).decode('utf-8'))
            if not isinstance(data,dict) or not {'project'}<=set(data) or set(data)-{'project','history','language','idempotency_key','processing_acknowledged'} or data.get('processing_acknowledged') is not True: raise ValueError()
            language=data.get('language','en')
            if language not in ('en','fr'): raise ValueError()
            def model(prompt,schema,timeout):
                return run_stage('project_understanding' if schema is online.PLAN else 'recommendation_assessment',
                    lambda:online.openai(prompt,schema,openai_key,timeout))
            search_count=0
            def search(query,timeout):
                nonlocal search_count
                search_count+=1
                options={'query':query,'search_depth':'basic','max_results':5,'auto_parameters':False,
                         'include_answer':False,'include_raw_content':False,'include_published_date':True}
                # Reserve one query for established but material technologies.
                if search_count<=2: options['start_date']=(date.today()-timedelta(days=90)).isoformat()
                return run_stage('tavily_search_'+str(search_count),lambda:online.post_json('https://api.tavily.com/search',tavily_key,
                    options,timeout))
            result=online.discover(data['project'],history=data.get('history'),language=language,model=model,search=search)
            if not result['clarifications']:
                from datetime import datetime, timezone
                result['completed_at']=datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
            stage='workflow';event('success')
            self.respond(200,result)
        except Exception as exc:
            kind=exc.kind if isinstance(exc,online.ProviderFailure) else 'validation_failure' if isinstance(exc,(ValueError,TypeError,KeyError,AttributeError)) else 'provider_failure'
            event('failure',kind,details=exc.details if isinstance(exc,online.ProviderFailure) else None)
            too_large=isinstance(exc,online.ProviderFailure) and exc.kind=='request_too_large'
            self.respond(400 if stage=='input_validation' or too_large else 503,{'message':('The project and history exceed the provider request limit. Shorten the description and try again.' if too_large else 'Check the project description and browser history.' if stage=='input_validation' else 'Discovery could not complete. No recommendations were substituted.'),'request_id':request_id})
