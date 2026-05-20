#!/usr/bin/env python3
"""Test the fixed Opencode LLM client"""
import sys
sys.path.insert(0, 'd:\\python project')

from dotenv import load_dotenv
load_dotenv()

from app.llm_client import LLMClient

print("Testing Opencode LLM client fix...")
print("=" * 60)

try:
    # Initialize LLM client with opencode provider
    llm_client = LLMClient(provider="opencode")
    print(f"✓ LLM Client initialized with provider: {llm_client.provider_name}")
    
    # Test issue description
    test_issue = """
    Bug: Division by Zero Error
    
    The application crashes when user provides zero as input.
    Stack trace shows error at line 42 in Calculator.py
    """
    
    print("\nTesting generate_fix_suggestion()...")
    print("-" * 60)
    fix_suggestion = llm_client.generate_fix_suggestion(
        test_issue,
        code_context="int result = 10 / user_input;"
    )
    
    if "error" in fix_suggestion.lower() or "failed" in fix_suggestion.lower():
        print("❌ FAILED:")
        print(fix_suggestion)
    else:
        print("✓ SUCCESS - Response received:")
        print(fix_suggestion[:500])
        if len(fix_suggestion) > 500:
            print(f"... (truncated, total length: {len(fix_suggestion)})")
    
    print("\n" + "=" * 60)
    print("Testing generate_analysis()...")
    print("-" * 60)
    analysis = llm_client.generate_analysis(test_issue)
    
    if "error" in str(analysis).lower() or not analysis.get("summary"):
        print("❌ FAILED:")
        print(analysis)
    else:
        print("✓ SUCCESS - Analysis received:")
        for key, value in analysis.items():
            if isinstance(value, str):
                print(f"  {key}: {value[:100]}")
            else:
                print(f"  {key}: {value}")
    
except Exception as e:
    import traceback
    print("❌ EXCEPTION:")
    traceback.print_exc()

print("\n" + "=" * 60)
print("Test completed")
