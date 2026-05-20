#!/usr/bin/env python3
"""Diagnose Minimax API with correct endpoint"""
import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

base = os.getenv('OPENCODE_BASE_URL', 'https://opencode.ai/zen/v1').rstrip('/')
key = os.getenv('OPENCODE_API_KEY', '')
default_model = os.getenv('OPENCODE_MODEL', 'minimax-2.5-free')

print(f"Base URL: {base}")
print(f"Model: {default_model}")
print(f"API Key: {'*' * 10}...{key[-10:] if key else 'MISSING'}\n")

headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {key}",
}

# Try to get available models
print("=" * 60)
print("Testing /models endpoint...")
print("=" * 60)
try:
    r = requests.get(f"{base}/models", headers=headers, timeout=10)
    print(f"GET {base}/models -> {r.status_code}")
    if r.text:
        try:
            data = r.json()
            print(json.dumps(data, indent=2)[:1000])
        except:
            print(r.text[:500])
except Exception as e:
    print(f"ERROR: {e}\n")

# Try text generation with different model names
print("\n" + "=" * 60)
print("Testing /text/generation endpoint with model variations...")
print("=" * 60)

model_variations = [
    default_model,  # minimax-2.5-free
    "minimax-2.5",
    "minimax",
    "minimax-pro",
    "minimax-text",
    "text-generation",
]

simple_payload = {
    "messages": [
        {
            "role": "system",
            "content": "You are helpful."
        },
        {
            "role": "user", 
            "content": "Say 'hello' in one word"
        }
    ],
    "max_tokens": 100,
    "temperature": 0.7,
}

for model in model_variations:
    payload = {**simple_payload, "model": model}
    
    print(f"\nTesting model: {model}")
    print("-" * 40)
    
    try:
        r = requests.post(f"{base}/text/generation", json=payload, headers=headers, timeout=10)
        print(f"Status: {r.status_code}")
        
        if r.text:
            try:
                data = r.json()
                print(f"Response type: JSON")
                if isinstance(data, dict):
                    keys = list(data.keys())
                    print(f"Keys: {keys}")
                    
                    # Show first error or success
                    if "error" in data:
                        print(f"Error: {data['error']}")
                    elif "reply" in data:
                        print(f"Reply (first 200 chars): {str(data['reply'])[:200]}")
                    else:
                        print(f"Body: {r.text[:300]}")
            except:
                print(f"Body: {r.text[:300]}")
    except Exception as e:
        print(f"ERROR: {str(e)[:100]}")

print("\n" + "=" * 60)
print("Testing /chat/completions endpoint...")
print("=" * 60)

for model in model_variations[:3]:  # Just test top 3
    payload = {**simple_payload, "model": model}
    
    print(f"\nModel: {model}")
    try:
        r = requests.post(f"{base}/chat/completions", json=payload, headers=headers, timeout=10)
        print(f"Status: {r.status_code}")
        print(f"Body: {r.text[:200]}")
    except Exception as e:
        print(f"ERROR: {str(e)[:100]}")

print("\n" + "=" * 60)
print("Diagnostic complete")
