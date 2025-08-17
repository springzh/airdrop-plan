#!/usr/bin/env python3
"""
Installation verification script for Airdrop Allocation Planner.

This script tests all installation methods and verifies the functionality works correctly.
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(cmd, description):
    """Run a command and return success status."""
    print(f"\n{'='*60}")
    print(f"Testing: {description}")
    print(f"Command: {' '.join(cmd)}")
    print('='*60)
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ SUCCESS")
            if result.stdout:
                # Show first few lines of output
                lines = result.stdout.split('\n')[:10]
                print("Output preview:")
                for line in lines:
                    if line.strip():
                        print(f"  {line}")
                if len(result.stdout.split('\n')) > 10:
                    print("  ... (output truncated)")
            return True
        else:
            print("❌ FAILED")
            print(f"Exit code: {result.returncode}")
            if result.stderr:
                print("Error output:")
                print(result.stderr)
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ TIMEOUT - Command took too long")
        return False
    except Exception as e:
        print(f"❌ EXCEPTION - {str(e)}")
        return False

def check_file_exists(filepath, description):
    """Check if a file exists."""
    print(f"\nChecking: {description}")
    if Path(filepath).exists():
        print(f"✅ Found: {filepath}")
        return True
    else:
        print(f"❌ Missing: {filepath}")
        return False

def main():
    """Run all verification tests."""
    print("Airdrop Allocation Planner - Installation Verification")
    print("=" * 60)
    
    results = []
    
    # Test 1: Check required files exist
    print("\n" + "="*60)
    print("CHECKING REQUIRED FILES")
    print("="*60)
    
    required_files = [
        ("requirements.txt", "Dependencies file"),
        ("setup.py", "Package setup file"),
        ("README.md", "Documentation file"),
        ("EXAMPLES.md", "Examples documentation"),
        ("airdrop-planner.py", "Standalone script"),
        ("airdrop_planner/__init__.py", "Package init file"),
        ("airdrop_planner/__main__.py", "Module entry point"),
        ("airdrop_planner/cli.py", "CLI module"),
        ("airdrop_planner/allocation_engine.py", "Allocation engine"),
        ("airdrop_planner/excel_generator.py", "Excel generator"),
        ("airdrop_planner/validator.py", "Validator module"),
        ("airdrop_planner/models.py", "Data models"),
    ]
    
    files_ok = True
    for filepath, description in required_files:
        if not check_file_exists(filepath, description):
            files_ok = False
    
    results.append(("Required Files", files_ok))
    
    # Test 2: Help commands
    help_tests = [
        ([sys.executable, "-m", "airdrop_planner", "--help"], "Python module help"),
        ([sys.executable, "airdrop-planner.py", "--help"], "Standalone script help"),
    ]
    
    # Only test installed command if package is installed
    try:
        subprocess.run(["airdrop-planner", "--help"], capture_output=True, timeout=5)
        help_tests.append((["airdrop-planner", "--help"], "Installed package help"))
    except:
        print("\nNote: Package not installed, skipping installed command test")
    
    for cmd, description in help_tests:
        success = run_command(cmd, description)
        results.append((description, success))
    
    # Test 3: Actual functionality test
    test_cmd = [sys.executable, "-m", "airdrop_planner", 
                "--tiers", "4", "--min-users", "30000", "--max-users", "40000", "--min-allocation", "50"]
    success = run_command(test_cmd, "Functional test - Generate allocation plan")
    results.append(("Functional Test", success))
    
    # Test 4: Check output file was created
    output_dir = Path("output")
    if output_dir.exists():
        excel_files = list(output_dir.glob("airdrop_plan_*.xlsx"))
        if excel_files:
            print(f"\n✅ Found {len(excel_files)} Excel output files in output/ directory")
            results.append(("Excel Output", True))
        else:
            print(f"\n❌ No Excel files found in output/ directory")
            results.append(("Excel Output", False))
    else:
        print(f"\n❌ Output directory not found")
        results.append(("Excel Output", False))
    
    # Test 5: Error handling test
    error_cmd = [sys.executable, "-m", "airdrop_planner", 
                 "--tiers", "15", "--min-users", "30000", "--max-users", "40000", "--min-allocation", "50"]
    print(f"\n{'='*60}")
    print("Testing: Error handling - Invalid tier count")
    print(f"Command: {' '.join(error_cmd)}")
    print('='*60)
    
    try:
        result = subprocess.run(error_cmd, capture_output=True, text=True, timeout=10)
        if result.returncode != 0 and ("Tier count must be between 4 and 10" in result.stdout or "Tier count must be at most 10" in result.stdout):
            print("✅ Error handling works correctly")
            results.append(("Error Handling", True))
        else:
            print("❌ Error handling not working as expected")
            results.append(("Error Handling", False))
    except Exception as e:
        print(f"❌ Error testing failed: {str(e)}")
        results.append(("Error Handling", False))
    
    # Summary
    print(f"\n{'='*60}")
    print("VERIFICATION SUMMARY")
    print('='*60)
    
    passed = 0
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{test_name:<25} {status}")
        if success:
            passed += 1
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Installation is complete and working correctly.")
        print("\nYou can now use the airdrop planner with any of these methods:")
        print("1. airdrop-planner --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100")
        print("2. python -m airdrop_planner --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100")
        print("3. python airdrop-planner.py --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100")
        print("\nSee README.md and EXAMPLES.md for more usage examples.")
        return 0
    else:
        print(f"\n⚠️  {total - passed} tests failed. Please check the installation.")
        return 1

if __name__ == "__main__":
    sys.exit(main())