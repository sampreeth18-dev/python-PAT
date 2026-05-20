import os, requests, json
base = os.getenv('OPENCODE_BASE_URL','https://api.opencode.ai')
key = os.getenv('OPENCODE_API_KEY')
print('base=', base)
if not key:
    print('NO_KEY')
else:
    headers={'Authorization':f'Bearer {key}','Content-Type':'application/json'}
    payload={'model':'minimax-m2.5-free','prompt':'Test ping','max_tokens':10}
    try:
        r = requests.post(base.rstrip('/') + '/v1/generate', json=payload, headers=headers, timeout=10)
        print('status', r.status_code)
        txt = r.text or ''
        print('body-trunc:', txt[:1000])
    except Exception as e:
        print('error', e)
