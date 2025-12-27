#!/usr/bin/env python3
"""
Diagnostic script to check the app setup
"""

import os
import sys
from dotenv import load_dotenv

print("\n" + "="*60)
print("AI TRIP POSTING - DIAGNOSTIC CHECK")
print("="*60)

# Check .env loading
load_dotenv()

print("\n1. Environment Variables:")
api_key = os.getenv("OPENAI_API_KEY")
print(f"   ✓ OPENAI_API_KEY: {api_key[:15] if api_key else 'NOT SET'}...")
print(f"   ✓ LLM_MODEL: {os.getenv('LLM_MODEL', 'gpt-4o-mini')}")
print(f"   ✓ BACKEND_URL: {os.getenv('BACKEND_URL', 'http://localhost:5000')}")

# Check dependencies
print("\n2. Python Dependencies:")
try:
    import fastapi
    print("   ✓ fastapi")
except ImportError:
    print("   ✗ fastapi - NOT INSTALLED")

try:
    from openai import OpenAI
    print("   ✓ openai (v1.0+)")
except ImportError:
    print("   ✗ openai - NOT INSTALLED")

try:
    import pydantic
    print("   ✓ pydantic")
except ImportError:
    print("   ✗ pydantic - NOT INSTALLED")

try:
    import httpx
    print("   ✓ httpx")
except ImportError:
    print("   ✗ httpx - NOT INSTALLED")

# Test OpenAI connection
print("\n3. OpenAI Connection Test:")
try:
    from openai import OpenAI
    client = OpenAI(api_key=api_key)
    
    # Make a simple test call
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say 'Hello' in one word."}
        ],
        max_tokens=10,
        temperature=0.5
    )
    print("   ✓ OpenAI API Connection: SUCCESS")
    print(f"   ✓ Response: {response.choices[0].message.content}")
except Exception as e:
    print(f"   ✗ OpenAI API Connection: FAILED")
    print(f"   Error: {str(e)}")

print("\n" + "="*60)
print("Diagnostic Complete")
print("="*60 + "\n")
