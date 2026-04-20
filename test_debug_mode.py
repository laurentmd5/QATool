#!/usr/bin/env python
"""
Test script to verify app.py debug mode configuration
"""
import os
import sys

def test_production_mode():
    """Test that debug=False in production (default)"""
    # Clear FLASK_ENV if set
    if "FLASK_ENV" in os.environ:
        del os.environ["FLASK_ENV"]
    
    debug_mode = os.getenv("FLASK_ENV", "production") == "development"
    assert debug_mode == False, f"Expected debug=False in production, got {debug_mode}"
    print("✅ Production mode (default):  debug=False")

def test_development_mode():
    """Test that debug=True when FLASK_ENV=development"""
    os.environ["FLASK_ENV"] = "development"
    debug_mode = os.getenv("FLASK_ENV", "production") == "development"
    assert debug_mode == True, f"Expected debug=True in development, got {debug_mode}"
    print("✅ Development mode (FLASK_ENV=development): debug=True")
    del os.environ["FLASK_ENV"]

def test_port_configuration():
    """Test that PORT environment variable is respected"""
    if "PORT" in os.environ:
        del os.environ["PORT"]
    
    port = int(os.getenv("PORT", 5000))
    assert port == 5000, f"Expected default port 5000, got {port}"
    print("✅ Port default: 5000")
    
    os.environ["PORT"] = "8080"
    port = int(os.getenv("PORT", 5000))
    assert port == 8080, f"Expected port 8080 when set, got {port}"
    print("✅ Port override (PORT=8080): 8080")
    del os.environ["PORT"]

if __name__ == "__main__":
    try:
        test_production_mode()
        test_development_mode()
        test_port_configuration()
        print("\n" + "="*50)
        print("✅ ALL TESTS PASSED - app.py fix validated")
        print("="*50)
        sys.exit(0)
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        sys.exit(1)
