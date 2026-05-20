#!/usr/bin/env python3
"""Test available LLM providers"""
import sys
sys.path.insert(0, 'd:\\python project')

from dotenv import load_dotenv
import os

load_dotenv()

print("=" * 70)
print("LLM PROVIDER CONFIGURATION CHECK")
print("=" * 70)

providers = {
    "openai": {
        "key": os.getenv("OPENAI_API_KEY"),
        "status": "DISABLED" if not os.getenv("OPENAI_API_KEY") else "AVAILABLE",
        "setup": "Set OPENAI_API_KEY in .env and LLM_PROVIDER=openai"
    },
    "anthropic": {
        "key": os.getenv("ANTHROPIC_API_KEY"),
        "status": "DISABLED" if not os.getenv("ANTHROPIC_API_KEY") else "AVAILABLE",
        "setup": "Set ANTHROPIC_API_KEY in .env and LLM_PROVIDER=anthropic"
    },
    "ollama": {
        "url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        "model": os.getenv("OLLAMA_MODEL", "mistral"),
        "status": "LOCAL - Requires Ollama running",
        "setup": "Start Ollama service and set LLM_PROVIDER=ollama"
    },
    "opencode": {
        "url": os.getenv("OPENCODE_BASE_URL"),
        "key": os.getenv("OPENCODE_API_KEY"),
        "model": os.getenv("OPENCODE_MODEL"),
        "status": "BROKEN - Wrong API URL",
        "setup": "Fix OPENCODE_BASE_URL or use different provider"
    }
}

current_provider = os.getenv("LLM_PROVIDER", "openai")

print(f"\n✓ Current LLM Provider: {current_provider.upper()}")
print()

for name, info in providers.items():
    marker = "→" if name == current_provider else " "
    print(f"{marker} {name.upper()}:")
    print(f"    Status: {info['status']}")
    if 'key' in info and info['key']:
        key_masked = f"*{'*' * (len(info['key'])-10)}...{info['key'][-10:]}"
        print(f"    Key: {key_masked}")
    if 'url' in info:
        print(f"    URL: {info['url']}")
    if 'model' in info:
        print(f"    Model: {info['model']}")
    print(f"    Setup: {info['setup']}")
    print()

print("=" * 70)
print("RECOMMENDATION:")
print("=" * 70)

if os.getenv("OPENAI_API_KEY"):
    print("\n✓ OpenAI API key found - switch to it:")
    print("  1. Edit .env: LLM_PROVIDER=openai")
    print("  2. Run: python -m uvicorn app.main:app --reload")
elif os.getenv("ANTHROPIC_API_KEY"):
    print("\n✓ Anthropic API key found - switch to it:")
    print("  1. Edit .env: LLM_PROVIDER=anthropic")
    print("  2. Run: python -m uvicorn app.main:app --reload")
else:
    print("\n❌ No working LLM provider configured!")
    print("\nChoose one and add to .env:")
    print("  Option A: Get OpenAI key from https://openai.com/api/ ")
    print("  Option B: Get Anthropic key from https://console.anthropic.com/")
    print("  Option C: Run local Ollama from https://ollama.ai/")
    print("\nThen set LLM_PROVIDER and the corresponding key in .env")

print()
