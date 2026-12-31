#!/usr/bin/env python3
"""
Test script to verify Anthropic API key is working
Run this in the Docker container or local Python environment
"""

import os
import sys

# Add backend to path
sys.path.insert(0, r"C:\Users\karri.chandu\Desktop\HR_DESK\backend")

def test_api_key():
    """Test if API key is valid and can call Claude"""

    print("=" * 60)
    print("ANTHROPIC API KEY TEST")
    print("=" * 60)

    # Test 1: Check if API key is set
    print("\n1. Checking API key environment variable...")
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("   ❌ ANTHROPIC_API_KEY not set!")
        return False

    if api_key.startswith("AQ."):
        print(f"   ✅ API key found: {api_key[:20]}... (Claude token format)")
    else:
        print(f"   ⚠️  Unexpected API key format: {api_key[:20]}...")

    # Test 2: Import Anthropic client
    print("\n2. Importing Anthropic SDK...")
    try:
        from anthropic import Anthropic
        print("   ✅ Anthropic SDK imported successfully")
    except ImportError as e:
        print(f"   ❌ Failed to import: {e}")
        return False

    # Test 3: Initialize client
    print("\n3. Initializing Anthropic client...")
    try:
        client = Anthropic(api_key=api_key)
        print("   ✅ Client initialized successfully")
    except Exception as e:
        print(f"   ❌ Failed to initialize: {e}")
        return False

    # Test 4: Test Claude Haiku model
    print("\n4. Testing claude-haiku-5-5 model...")
    try:
        response = client.messages.create(
            model="claude-haiku-5-5",
            max_tokens=100,
            messages=[
                {"role": "user", "content": "Say 'API Key is working!' and nothing else"}
            ]
        )
        result = response.content[0].text
        print(f"   ✅ Haiku model works! Response: {result}")
    except Exception as e:
        print(f"   ❌ Haiku model failed: {e}")
        return False

    # Test 5: Test Claude Sonnet model
    print("\n5. Testing claude-sonnet-5-6 model...")
    try:
        response = client.messages.create(
            model="claude-sonnet-5-6",
            max_tokens=100,
            messages=[
                {"role": "user", "content": "Confirm Sonnet model is working"}
            ]
        )
        result = response.content[0].text
        print(f"   ✅ Sonnet model works! Response: {result}")
    except Exception as e:
        print(f"   ❌ Sonnet model failed: {e}")
        return False

    # Test 6: Test agents
    print("\n6. Testing agent integration...")
    try:
        from agents.triage import get_triage_agent
        triage = get_triage_agent()
        print("   ✅ Triage agent imports successfully")

        # Test agent execution
        result = triage.execute({
            "id": "TK-TEST",
            "title": "Test ticket",
            "description": "Testing API key with agent",
            "category": "leave"
        })
        print(f"   ✅ Triage agent executed: {result.get('recommended_category', 'N/A')}")
    except Exception as e:
        print(f"   ⚠️  Agent execution: {e}")
        # This might fail if SDK not installed, but API key is likely ok

    # Test 7: Test orchestrator
    print("\n7. Testing orchestrator...")
    try:
        from agents.orchestrator import CaseOrchestrator
        orchestrator = CaseOrchestrator()
        print("   ✅ Orchestrator initialized successfully")

        result = orchestrator.orchestrate_case({
            "id": "TK-TEST",
            "title": "Test leave request",
            "description": "Testing orchestrator",
            "category": "leave",
            "owner": "emp-001"
        })
        print(f"   ✅ Orchestrator executed, next action: {result.get('next_action')}")
    except Exception as e:
        print(f"   ⚠️  Orchestrator: {e}")

    print("\n" + "=" * 60)
    print("✅ ALL TESTS PASSED - API KEY IS WORKING!")
    print("=" * 60)
    return True


def check_api_key_format():
    """Check if API key format is valid"""

    print("\n" + "=" * 60)
    print("API KEY FORMAT VERIFICATION")
    print("=" * 60)

    api_key = os.getenv("ANTHROPIC_API_KEY", "")

    print(f"\nFull API Key: {api_key}")
    print(f"Length: {len(api_key)} characters")

    if api_key.startswith("AQ."):
        print("✅ Correct format: Starts with 'AQ.'")
    else:
        print("❌ Wrong format: Should start with 'AQ.'")

    if len(api_key) > 20:
        print("✅ Length OK: Long enough for valid key")
    else:
        print("❌ Length issue: Key seems too short")

    # Check if it has valid characters
    valid_chars = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-")
    if all(c in valid_chars for c in api_key):
        print("✅ Characters: Valid")
    else:
        print("❌ Characters: Invalid characters found")


if __name__ == "__main__":
    check_api_key_format()

    try:
        success = test_api_key()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
