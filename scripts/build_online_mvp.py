"""Build the isolated online MVP bundle from the existing public demo assets."""
import json
from pathlib import Path
import tempfile
import build_vercel_demo as base

ROOT=Path(__file__).resolve().parents[1]
EXPECTED=base.EXPECTED | {'lib/online.py','lib/github_ingestion.py','lib/beta_auth.py','lib/beta_identity.py',
                          'lib/beta_ledger.py','lib/beta_workflow.py','lib/beta_cookies.py','lib/beta_http.py',
                          'public/bootstrap.js','public/translations.js','public/admin.html','public/admin.js','public/privacy_review.js',
                          'public/legal.html','public/legal.js','requirements.txt'}


def build(output=ROOT/'.nextwise-online-mvp'):
    output=Path(output).resolve()
    if output==ROOT or ROOT.is_relative_to(output): raise ValueError('Use a separate output folder.')
    if output.exists():
        existing={str(p.relative_to(output)).replace('\\','/') for p in output.rglob('*')
                  if p.is_file() and '.vercel' not in p.relative_to(output).parts}
        if existing-EXPECTED: raise ValueError('Output contains unexpected files; nothing was removed.')
    with tempfile.TemporaryDirectory(prefix='nextwise-public-build-') as temp:
        staging=Path(temp)/'bundle'; base.build(staging)
        files={str(p.relative_to(staging)).replace('\\','/'):p.read_bytes()
               for p in staging.rglob('*') if p.is_file()}
    config=json.loads(files['vercel.json'])
    config['functions']['api/index.py']['maxDuration']=150
    config['rewrites']=[{'source':'/','destination':'/index.html'},
                        {'source':'/legal','destination':'/legal.html'},
                        {'source':'/api/legal','destination':'/api/index?route=legal'},
                        {'source':'/api/discover','destination':'/api/index?route=discover'},
                        {'source':'/api/feedback','destination':'/api/index?route=feedback'},
                        {'source':'/api/admission','destination':'/api/index?route=admission'},
                        {'source':'/api/admin/overview','destination':'/api/index?route=admin_overview'},
                        {'source':'/api/admin/shutdown','destination':'/api/index?route=admin_shutdown'},
                        {'source':'/api/admin/limits','destination':'/api/index?route=admin_limits'},
                        {'source':'/api/admin/registration','destination':'/api/index?route=admin_registration'},
                        {'source':'/api/admin/users','destination':'/api/index?route=admin_users'},
                        {'source':'/api/admin/users-page','destination':'/api/index?route=admin_users_page'},
                        {'source':'/api/admin/cases','destination':'/api/index?route=admin_cases'},
                        {'source':'/api/admin/cases-page','destination':'/api/index?route=admin_cases_page'},
                        {'source':'/api/admin/audit-page','destination':'/api/index?route=admin_audit_page'},
                        {'source':'/api/admin/account-export','destination':'/api/index?route=admin_account_export'},
                        {'source':'/api/admin/expire-feedback','destination':'/api/index?route=admin_expire_feedback'},
                        {'source':'/api/admin/expire-usage','destination':'/api/index?route=admin_expire_usage'},
                        {'source':'/api/admin/erase-account','destination':'/api/index?route=admin_erase_account'},
                        {'source':'/api/admin/privacy-review','destination':'/api/index?route=admin_privacy_review'},
                        {'source':'/api/admin/export-start','destination':'/api/index?route=admin_export_start'},
                        {'source':'/api/admin/export-dispose','destination':'/api/index?route=admin_export_dispose'},
                        {'source':'/api/admin/export-review','destination':'/api/index?route=admin_export_review'},
                        {'source':'/api/admin/export-text','destination':'/api/index?route=admin_export_text'},
                        {'source':'/api/admin/export-decide','destination':'/api/index?route=admin_export_decide'},
                        {'source':'/api/admin/privacy-decide','destination':'/api/index?route=admin_privacy_decide'},
                        {'source':'/api/admin/privacy-text','destination':'/api/index?route=admin_privacy_text'},
                        {'source':'/api/admin/privacy-apply-text','destination':'/api/index?route=admin_privacy_apply_text'},
                        {'source':'/api/admin/retention-hold','destination':'/api/index?route=admin_retention_hold'},
                        {'source':'/api/admin/retention-holds','destination':'/api/index?route=admin_retention_holds'},
                        {'source':'/api/admin/prepare-auth-deletion','destination':'/api/index?route=admin_prepare_auth_deletion'},
                        {'source':'/api/admin/billing-get','destination':'/api/index?route=admin_billing_get'},
                        {'source':'/api/admin/billing-record','destination':'/api/index?route=admin_billing_record'},
                        {'source':'/api/admin/case-observations','destination':'/api/index?route=admin_case_observations'},
                        {'source':'/api/admin/evolutions-page','destination':'/api/index?route=admin_evolutions_page'},
                        {'source':'/api/admin/case-review','destination':'/api/index?route=admin_case_review'},
                        {'source':'/api/admin/evolutions','destination':'/api/index?route=admin_evolutions'},
                        {'source':'/api/admin/evolution-create','destination':'/api/index?route=admin_evolution_create'},
                        {'source':'/api/admin/evolution-edit','destination':'/api/index?route=admin_evolution_edit'},
                        {'source':'/api/admin/evolution-related','destination':'/api/index?route=admin_evolution_related'},
                        {'source':'/api/admin/evolution-decide','destination':'/api/index?route=admin_evolution_decide'},
                        {'source':'/api/admin/user-state','destination':'/api/index?route=admin_user_state'},
                        {'source':'/api/github','destination':'/api/index?route=github'},
                        {'source':'/api/auth/start','destination':'/api/index?route=auth_start'},
                        {'source':'/api/auth/callback','destination':'/api/index?route=auth_callback'},
                        {'source':'/api/auth/refresh','destination':'/api/index?route=auth_refresh'},
                        {'source':'/api/auth/logout','destination':'/api/index?route=auth_logout'}]
    files.update({'vercel.json':(json.dumps(config,indent=2)+'\n').encode(),
        'requirements.txt':b'httpx==0.28.1\npsycopg[binary]==3.3.9\n',
        'api/index.py':(ROOT/'deploy/vercel_demo/online_api.py').read_bytes(),
        'lib/online.py':(ROOT/'deploy/vercel_demo/online.py').read_bytes(),
        'lib/github_ingestion.py':(ROOT/'deploy/vercel_demo/github_ingestion.py').read_bytes(),
        'lib/beta_auth.py':(ROOT/'deploy/vercel_demo/beta_auth.py').read_bytes(),
        'lib/beta_identity.py':(ROOT/'deploy/vercel_demo/beta_identity.py').read_bytes(),
        'lib/beta_ledger.py':(ROOT/'deploy/vercel_demo/beta_ledger.py').read_bytes(),
        'lib/beta_workflow.py':(ROOT/'deploy/vercel_demo/beta_workflow.py').read_bytes(),
        'lib/beta_cookies.py':(ROOT/'deploy/vercel_demo/beta_cookies.py').read_bytes(),
        'lib/beta_http.py':(ROOT/'deploy/vercel_demo/beta_http.py').read_bytes(),
        'public/bootstrap.js':(ROOT/'deploy/vercel_demo/bootstrap.js').read_bytes(),
        'public/translations.js':(ROOT/'deploy/vercel_demo/translations.js').read_bytes(),
        'public/admin.html':(ROOT/'deploy/vercel_demo/admin.html').read_bytes(),
        'public/admin.js':(ROOT/'deploy/vercel_demo/admin.js').read_bytes(),
        'public/privacy_review.js':(ROOT/'deploy/vercel_demo/privacy_review.js').read_bytes(),
        'public/legal.html':(ROOT/'deploy/vercel_demo/legal.html').read_bytes(),
        'public/legal.js':(ROOT/'deploy/vercel_demo/legal.js').read_bytes(),
        'public/index.html':(ROOT/'deploy/vercel_demo/online.html').read_bytes(),
        'public/demo.js':(ROOT/'deploy/vercel_demo/online.js').read_bytes()})
    assert set(files)==EXPECTED
    for name,content in files.items():
        target=output/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
    return {'output':str(output),'files':sorted(files)}


if __name__=='__main__':
    print(json.dumps(build(),indent=2))
