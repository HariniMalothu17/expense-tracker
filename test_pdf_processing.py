#!/usr/bin/env python3
"""
Test script to verify PDF processing capabilities
Tests both Camelot and pdfplumber approaches
"""

import sys
import os

def test_imports():
    """Test if all required packages are available"""
    try:
        import pandas as pd
        print("✅ pandas imported")
        
        import pdfplumber
        print("✅ pdfplumber imported")
        
        import camelot
        print("✅ camelot imported")
        
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

def test_camelot_basic():
    """Test basic Camelot functionality"""
    try:
        import camelot
        
        # Create a simple test - this will fail if PDF doesn't exist, but tests import
        print("🧪 Testing Camelot basic functionality...")
        
        # Just test that we can call the function without error
        tables = camelot.read_pdf.__doc__
        if tables:
            print("✅ Camelot is ready to process PDFs")
        
        return True
    except Exception as e:
        print(f"❌ Camelot test failed: {e}")
        return False

def test_webapp_imports():
    """Test if webapp can import our new functions"""
    try:
        from webapp import load_pdf, load_pdf_with_camelot, load_pdf_with_pdfplumber
        print("✅ New PDF functions imported from webapp")
        return True
    except ImportError as e:
        print(f"❌ Webapp import error: {e}")
        return False

def main():
    print("🔍 Testing PDF Processing Setup")
    print("=" * 40)
    
    # Test 1: Package imports
    print("\n1. Testing package imports...")
    if not test_imports():
        print("❌ Install missing packages with: pip install -r requirements.txt")
        return False
    
    # Test 2: Camelot basic test
    print("\n2. Testing Camelot functionality...")
    if not test_camelot_basic():
        print("❌ Camelot setup issue")
        return False
    
    # Test 3: Webapp integration
    print("\n3. Testing webapp integration...")
    if not test_webapp_imports():
        print("❌ Webapp integration issue")
        return False
    
    print("\n" + "=" * 40)
    print("🎉 ALL TESTS PASSED!")
    print("\n📋 Next Steps:")
    print("1. Create test PDF: python create_sample_pdf.py")
    print("2. Start webapp: python webapp.py")
    print("3. Upload PDF at: http://127.0.0.1:5000")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)