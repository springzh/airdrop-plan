#!/usr/bin/env python3
"""
Standalone entry point script for the Airdrop Allocation Planner.

This script can be used to run the airdrop planner directly without installing
the package. It imports and runs the main CLI function.

Usage:
    python airdrop-planner.py --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100
"""

import sys
import os

# Add the current directory to Python path to allow imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from airdrop_planner.cli import main
except ImportError as e:
    print(f"Error importing airdrop_planner module: {e}")
    print("Please ensure you're running this script from the project root directory.")
    print("You may also need to install dependencies: pip install -r requirements.txt")
    sys.exit(1)

if __name__ == "__main__":
    main()