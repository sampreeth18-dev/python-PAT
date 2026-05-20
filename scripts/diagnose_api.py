#!/usr/bin/env python3
"""Diagnose Opencode API structure"""
import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

base = os.getenv('OPENCODE_BASE_URL', 'https://api.opencode.ai').rstrip('/')
key = os.getenv('OPENCODE_API_KEY', '')
model = os.getenv('OPENCODE_MODEL', 'minimax-m2.5-free')

print(f"Base URL: {base}")
print(f"Model: {model}")
print(f"API Key: {'*' * 10}...{key[-10:] if key else 'MISSING'}\n")

headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {key}",
}

# Try to get root endpoint
print("=" * 60)
print("Testing root endpoint...")
print("=" * 60)
try:
    r = requests.get(f"{base}/", headers=headers, timeout=10)
    print(f"GET / -> {r.status_code}")
    print(f"Response: {r.text[:500]}\n")
except Exception as e:
    print(f"GET / -> ERROR: {e}\n")

# List of endpoints to try
endpoints_to_test = [
    # Chat/completion endpoints  
    "POST /chat/completions",
    "POST /v1/chat/completions",
    "POST /api/v1/chat/completions",
    
    # Generate endpoints
    "POST /generate",
    "POST /v1/generate",
    "POST /api/generate",
    
    # Completion endpoints
    "POST /completions",
    "POST /v1/completions",
    "POST /api/v1/completions",
    
    # Text generation
    "POST /text/generate",
    "POST /v1/text/generate",
]

# Simple test payload using messages format
simple_payload = {
    "model": model,
    "messages": [{"role": "user", "content": "test"}]
}

print("=" * 60)
print("Testing endpoints with messages format...")
print("=" * 60)

for endpoint_spec in endpoints_to_test:
    method, path = endpoint_spec.split(" ")
    
    if method != "POST":
        continue
    
    url = f"{base}{path}"
    print(f"\n{method} {url}")
    
    try:
        r = requests.post(url, json=simple_payload, headers=headers, timeout=10)
        print(f"  Status: {r.status_code}")
        
        # Show response snippet
        if r.text:
            try:
                data = r.json()
                print(f"  Response type: JSON")
                if isinstance(data, dict):
                    print(f"  Keys: {list(data.keys())[:10]}")
                print(f"  Body: {r.text[:200]}")
            except:
                print(f"  Body: {r.text[:200]}")
    except Exception as e:
        print(f"  ERROR: {str(e)[:100]}")

# Also try with prompt format
print("\n" + "=" * 60)
print("Testing endpoints with prompt format...")
print("=" * 60)

simple_payload_prompt = {
    "model": model,
    "prompt": "test"
}

for endpoint_spec in ["/v1/completions", "/api/v1/completion", "/completions"]:
    url = f"{base}{endpoint_spec}"
    print(f"\nPOST {url}")
    
    try:
        r = requests.post(url, json=simple_payload_prompt, headers=headers, timeout=10)
        print(f"  Status: {r.status_code}")
        if r.text:
            print(f"  Body: {r.text[:200]}")
    except Exception as e:
        print(f"  ERROR: {str(e)[:100]}")

print("\n" + "=" * 60)
print("Diagnostic complete")
