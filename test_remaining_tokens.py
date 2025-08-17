#!/usr/bin/env python3
"""
Test script to verify the remaining token allocation logic.
"""

import sys
sys.path.append('.')
from airdrop_planner.allocation_engine import AllocationEngine

def test_remaining_token_allocation():
    """Test that remaining tokens >2000 are properly utilized."""
    engine = AllocationEngine()
    
    print("Testing Remaining Token Allocation Logic:")
    print("Scenario: 4,754,360 tokens allocated, target 5M, should add ~12K users to lowest tier")
    print()
    
    # Test with parameters that would result in ~4.75M allocation
    test_cases = [
        (4, 50000, 80000, 20.0, "Should utilize remaining ~240K tokens"),
        (6, 60000, 100000, 15.0, "Should utilize remaining tokens if >2000"),
        (4, 40000, 60000, 25.0, "Another test case for remaining tokens"),
    ]
    
    for tiers, min_users, max_users, min_allocation, description in test_cases:
        print(f"=== {description} ===")
        # Try different methods to find one that has remaining tokens
        result = engine.calculate_optimized_allocation_with_adjustments(tiers, min_users, max_users, min_allocation)
        if not result.is_valid or (5000000 - result.total_tokens) <= 2000:
            result = engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
        
        if not result.is_valid:
            print(f"❌ FAILED: {result.error_message}")
            continue
        
        print(f"Total users: {result.total_users:,}")
        print(f"Total tokens: {result.total_tokens:,.1f}")
        print(f"Target tokens: 5,000,000")
        print(f"Remaining tokens: {5000000 - result.total_tokens:,.1f}")
        
        # Check if remaining tokens are being utilized properly
        remaining_tokens = 5000000 - result.total_tokens
        if remaining_tokens > 2000:
            print(f"❌ ISSUE: {remaining_tokens:,.1f} remaining tokens > 2000 threshold")
            print(f"   Should add users to lowest tier to utilize these tokens")
        else:
            print(f"✅ GOOD: {remaining_tokens:,.1f} remaining tokens < 2000 threshold")
        
        # Show lowest tier details
        lowest_tier = result.tiers[-1]
        print(f"Lowest tier: {lowest_tier.recipients:,} users, {lowest_tier.tokens_per_user} tokens/user")
        
        print("Tier breakdown:")
        for tier in result.tiers:
            print(f"  Tier {tier.tier}: {tier.recipients:,} users, {tier.tokens_per_user} tokens/user, {tier.total_tokens:,.1f} total")
        
        print()

if __name__ == "__main__":
    test_remaining_token_allocation()