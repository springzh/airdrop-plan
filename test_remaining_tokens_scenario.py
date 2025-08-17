#!/usr/bin/env python3
"""
Test case specifically designed to have remaining tokens > 2000.
"""

import sys
import logging
sys.path.append('.')
from airdrop_planner.allocation_engine import AllocationEngine

# Setup logging to see debug output
logging.basicConfig(level=logging.DEBUG, format='%(name)s - %(levelname)s - %(message)s')

def test_remaining_tokens_scenario():
    """Test scenario with remaining tokens > 2000."""
    engine = AllocationEngine()
    
    print("=== Test Case for Remaining Tokens > 2000 ===")
    
    # Use parameters that should result in under-allocation
    # Higher min allocation and fewer tiers should result in remaining tokens
    tiers = 4
    min_users = 30000
    max_users = 40000
    last_tier_allocation = 50.0  # Higher min allocation
    
    print(f"Testing with: {tiers} tiers, {min_users}-{max_users} users, {last_tier_allocation} min allocation")
    
    # Try different methods to find one that has remaining tokens
    methods = [
        ("calculate_optimized_allocation", lambda: engine.calculate_optimized_allocation(
            tiers, min_users, max_users, last_tier_allocation)),
        ("calculate_optimized_allocation_with_adjustments", lambda: engine.calculate_optimized_allocation_with_adjustments(
            tiers, min_users, max_users, last_tier_allocation)),
        ("calculate_allocation", lambda: engine.calculate_allocation(
            tiers, min_users, max_users, last_tier_allocation))
    ]
    
    for method_name, method_call in methods:
        print(f"\n--- Testing {method_name} ---")
        try:
            result = method_call()
            
            print(f"Valid: {result.is_valid}")
            print(f"Total users: {result.total_users:,}")
            print(f"Total tokens: {result.total_tokens:,.1f}")
            remaining = 5000000 - result.total_tokens
            print(f"Remaining tokens: {remaining:,.1f}")
            
            if remaining > 2000:
                print(f"✅ Found remaining tokens > 2000: {remaining:,.1f}")
                
                print("Tier breakdown:")
                for tier in result.tiers:
                    print(f"  Tier {tier.tier}: {tier.recipients:,} users, {tier.tokens_per_user} tokens/user, {tier.total_tokens:,.1f} total")
                
                # Calculate how many users should be added to lowest tier
                lowest_tier = result.tiers[-1]
                if lowest_tier.tokens_per_user > 0:
                    users_to_add = int(remaining // lowest_tier.tokens_per_user)
                    users_to_add_rounded = engine._round_users_to_1000_based(users_to_add)
                    print(f"Should add ~{users_to_add_rounded:,} users to lowest tier")
                    print(f"Lowest tier has {lowest_tier.tokens_per_user} tokens per user")
                break
            else:
                print(f"❌ No remaining tokens > 2000 (only {remaining:,.1f})")
                
        except Exception as e:
            print(f"❌ Error in {method_name}: {e}")

if __name__ == "__main__":
    test_remaining_tokens_scenario()