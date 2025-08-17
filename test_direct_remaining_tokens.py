#!/usr/bin/env python3
"""
Direct test of the remaining tokens logic by calling the engine methods directly.
"""

import sys
import logging
sys.path.append('.')
from airdrop_planner.allocation_engine import AllocationEngine

# Setup logging to see debug output
logging.basicConfig(level=logging.DEBUG, format='%(name)s - %(levelname)s - %(message)s')

def test_direct_remaining_tokens():
    """Test remaining tokens logic directly."""
    engine = AllocationEngine()
    
    print("=== Direct Test of Remaining Tokens Logic ===")
    
    # Test parameters that should result in remaining tokens
    tiers = 4
    min_users = 40000
    max_users = 60000
    last_tier_allocation = 25.0
    
    print(f"Testing with: {tiers} tiers, {min_users}-{max_users} users, {last_tier_allocation} min allocation")
    
    # Call the method that should have remaining tokens logic
    result = engine.calculate_optimized_allocation_with_adjustments(
        tiers, min_users, max_users, last_tier_allocation
    )
    
    print(f"\nResult:")
    print(f"Valid: {result.is_valid}")
    print(f"Total users: {result.total_users:,}")
    print(f"Total tokens: {result.total_tokens:,.1f}")
    print(f"Remaining tokens: {5000000 - result.total_tokens:,.1f}")
    
    if result.error_message:
        print(f"Error: {result.error_message}")
    
    print("\nTier breakdown:")
    for tier in result.tiers:
        print(f"  Tier {tier.tier}: {tier.recipients:,} users, {tier.tokens_per_user} tokens/user, {tier.total_tokens:,.1f} total")

if __name__ == "__main__":
    test_direct_remaining_tokens()