#!/usr/bin/env python3
"""
Test the specific case with 6,400 remaining tokens.
"""

import sys
import logging
sys.path.append('.')
from airdrop_planner.allocation_engine import AllocationEngine

# Setup logging to see debug output
logging.basicConfig(level=logging.INFO, format='%(name)s - %(levelname)s - %(message)s')

def test_specific_case():
    """Test the specific case that has 6,400 remaining tokens."""
    engine = AllocationEngine()
    
    print("=== Testing Specific Case: 4 tiers, 40K-60K users, 25 min allocation ===")
    
    # Test with the adjustments method
    result = engine.calculate_optimized_allocation_with_adjustments(
        tiers=4, 
        min_users=40000, 
        max_users=60000, 
        last_tier_allocation=25.0
    )
    
    print(f"Method: calculate_optimized_allocation_with_adjustments")
    print(f"Valid: {result.is_valid}")
    print(f"Total users: {result.total_users:,}")
    print(f"Total tokens: {result.total_tokens:,.1f}")
    remaining = 5000000 - result.total_tokens
    print(f"Remaining tokens: {remaining:,.1f}")
    
    if remaining > 2000:
        print(f"❌ Still has {remaining:,.1f} remaining tokens > 2000")
    else:
        print(f"✅ Remaining tokens {remaining:,.1f} are within threshold")
    
    print("\nTier breakdown:")
    for tier in result.tiers:
        print(f"  Tier {tier.tier}: {tier.recipients:,} users, {tier.tokens_per_user} tokens/user, {tier.total_tokens:,.1f} total")

if __name__ == "__main__":
    test_specific_case()