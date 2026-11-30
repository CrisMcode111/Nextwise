"""One-call OpenAI contract probe. Never run against a provider without authorization."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'deploy'/'vercel_demo'))
import online

PROMPT=('Synthetic test only: describe a small scheduling application in one sentence. '
        'Return no clarifications and one public research query. Use the requested schema.')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--execute-authorized',action='store_true',help='Execute exactly one billable OpenAI request')
    args=parser.parse_args()
    if not args.execute_authorized:
        print(json.dumps({'executed':False,'max_calls':1,'max_output_tokens':online.MAX_OUTPUT,
                          'request_cap_bytes':online.MAX_BODY,'timeout_seconds':online.OPENAI_TIMEOUT}))
        return 0
    key=os.environ.get('OPENAI_API_KEY','')
    if not key:
        print(json.dumps({'executed':False,'error':'missing_openai_key'}));return 2
    try:
        result=online.openai(PROMPT,online.PLAN,key,online.OPENAI_TIMEOUT)
        valid=(set(result)=={'understanding','clarifications','queries'} and isinstance(result['understanding'],str)
               and isinstance(result['clarifications'],list) and isinstance(result['queries'],list)
               and all(isinstance(x,str) for x in result['clarifications']+result['queries']))
        print(json.dumps({'executed':True,'result':'contract_ok' if valid else 'plan_validation_failure'}))
        return 0 if valid else 1
    except online.ProviderFailure as exc:
        print(json.dumps({'executed':True,'result':exc.kind,'http_status':exc.status,'details':exc.details}))
        return 1
    except Exception:
        print(json.dumps({'executed':True,'result':'internal_failure'}));return 1

if __name__=='__main__': sys.exit(main())
