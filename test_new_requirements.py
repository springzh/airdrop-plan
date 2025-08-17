#!/usr/bin/env python3
"""
Test script to verify the updated allocation engine meets the new requirements.
"""

import sys
sys.path.append('.')
from airdrop_planner.allocation_engine import AllocationEngine

def test_new_requirements():
    """Test that the allocation engine meets the updated requirements."""
    engine = AllocationEngine()
    
    print("Testing New Requirements:")
    print("1. User accounts: Tier 1 < Tier 2 < Tier 3, etc. (fewer users in higher tiers)")
    print("2. User token amount: Tier 1 > Tier 2 > Tier 3 > Tier 4, etc. (more tokens per user in lower tiers)")
    print("3. Amount difference: Should be obvious, especially for first 3 tiers")
    print("4. User counts: Should be multiples of 1000")
    print()
    
    # Test different configurations
    test_cases = [
        (4, 50000, 100000, 10.0, "4 tiers"),
        (6, 80000, 120000, 5.0, "6 tiers"),
        (8, 100000, 150000, 3.0, "8 tiers"),
    ]
    
    for tiers, min_users, max_users, min_allocation, description in test_cases:
        print(f"=== Testing {description} ===")
        result = engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
        
        if not result.is_valid:
            print(f"❌ FAILED: {result.error_message}")
            continue
        
        print(f"✅ Valid allocation generated")
        print(f"Total users: {result.total_users}, Total tokens: {result.total_tokens}")
        
        # Check requirements
        all_good = True
        
        # Requirement 1: User counts increase with tier number
        for i in range(len(result.tiers) - 1):
            current = result.tiers[i]
            next_tier = result.tiers[i + 1]
            if current.recipients >= next_tier.recipients:
                print(f"❌ Requirement 1 FAILED: Tier {current.tier} ({current.recipients}) >= Tier {next_tier.tier} ({next_tier.recipients})")
                all_good = False
        
        # Requirement 2: Token amounts decrease with tier number
        for i in range(len(result.tiers) - 1):
            current = result.tiers[i]
            next_tier = result.tiers[i + 1]
            if current.tokens_per_user <= next_tier.tokens_per_user:
                print(f"❌ Requirement 2 FAILED: Tier {current.tier} ({current.tokens_per_user}) <= Tier {next_tier.tier} ({next_tier.tokens_per_user})")
                all_good = False
        
        # Requirement 3: Obvious differences (especially first 3 tiers)
        for i in range(min(3, len(result.tiers) - 1)):
            current = result.tiers[i]
            next_tier = result.tiers[i + 1]
            ratio = current.tokens_per_user / next_tier.tokens_per_user
            if ratio < 1.8:  # Should be obvious difference
                print(f"❌ Requirement 3 FAILED: Tier {current.tier} to {next_tier.tier} ratio {ratio:.2f}x is not obvious enough")
                all_good = False
        
        # Requirement 4: User counts are multiples of 1000
        for tier in result.tiers:
            if tier.recipients % 1000 != 0:
                print(f"❌ Requirement 4 FAILED: Tier {tier.tier} has {tier.recipients} users (not multiple of 1000)")
                all_good = False
        
        if all_good:
            print("✅ All requirements met!")
        
        # Show tier breakdown
        print("Tier breakdown:")
        for tier in result.tiers:
            print(f"  Tier {tier.tier}: {tier.recipients:,} users, {tier.tokens_per_user} tokens/user, {tier.total_tokens:,.1f} total")
        
        print()

if __name__ == "__main__":
    test_new_requirements()