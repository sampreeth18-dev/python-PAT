import os, requests, json, traceback
from dotenv import load_dotenv

# Load environment variables from workspace .env
load_dotenv()

base = os.getenv('OPENCODE_BASE_URL', 'https://api.opencode.ai')
key = os.getenv('OPENCODE_API_KEY', '')
model = os.getenv('OPENCODE_MODEL', 'minimax-m2.5-free')

print('Opencode base:', base)
print('Opencode model:', model)
print('OPENCODE_API_KEY present:', bool(key))
if key:
    print('OPENCODE_API_KEY length:', len(key))

endpoints = [
    '/', '/v1/generate', '/api/generate', '/generate',
    '/v1/completions', '/v1/chat/completions', '/v1/models',
    '/v1/engines/{model}/completions'
]

# Try multiple payload shapes (common variants) to detect API expectations
payloads = [
    {'model': model, 'prompt': 'Test ping from diagnostics', 'max_tokens': 64},
    {'model': model, 'input': 'Test ping from diagnostics', 'max_tokens': 64},
    {'model': model, 'messages': [{'role': 'user', 'content': 'Test ping from diagnostics'}], 'max_tokens': 64},
    {'model': model, 'prompt': 'Test ping from diagnostics'},
]

header_variants = [
    ('Authorization', f'Bearer {key}'),
    ('Authorization', f'Token {key}'),
    ('Authorization', f'ApiKey {key}'),
    ('X-Api-Key', key),
    ('x-api-key', key),
    ('Authorization', f'Basic {key}'),
]

for ep in endpoints:
    for hdr_name, hdr_value in header_variants:
        headers = {'Content-Type': 'application/json'}
        if hdr_value:
            headers[hdr_name] = hdr_value
        url = base.rstrip('/') + ep.replace('{model}', model)
        for i, payload in enumerate(payloads, start=1):
            print('\n===== Trying endpoint:', url, 'payload variant', i, 'header', hdr_name, '=====')
            print('Request headers:')
            for k, v in headers.items():
                if k.lower() == 'authorization' or k.lower().endswith('api-key'):
                    print(f"{k}: <REDACTED> (len={len(key) if key else 0})")
                else:
                    print(f"{k}: {v}")
            print('Request payload (truncated):')
            try:
                print(json.dumps(payload)[:1000])
            except Exception:
                print(str(payload)[:1000])

            try:
                r = requests.post(url, json=payload, headers=headers, timeout=15)
            except Exception as e:
                print('Request failed with exception:')
                traceback.print_exc()
                continue

            print('HTTP', r.status_code)
            print('Response headers:')
            for k, v in r.headers.items():
                print(f"{k}: {v}")

            body = r.text or ''
            print('Response body (truncated 2000 chars):')
            print(body[:2000])

            # Try parse JSON and show keys
            try:
                j = r.json()
                if isinstance(j, dict):
                    print('JSON keys:', list(j.keys())[:50])
            except Exception:
                pass

print('\nEnhanced diagnostic finished')

print('\nDone')
