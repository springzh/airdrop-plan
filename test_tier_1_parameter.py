#!/usr/bin/env python3
"""
Test the new tier_1_users parameter functionality.
"""

import sys
import logging
sys.path.append('.')
from airdrop_planner.allocation_engine import AllocationEngine

# Setup logging to see debug output
logging.basicConfig(level=logging.INFO, format='%(name)s - %(levelname)s - %(message)s')

def test_tier_1_users_parameter():
    """Test the new tier_1_users parameter."""
    engine = AllocationEngine()
    
    print("=== Testing Tier 1 Users Parameter ===")
    
    # Test with default tier_1_users (2000)
    print("\n1. Testing with default tier_1_users (2000):")
    result1 = engine.calculate_optimized_allocation_with_adjustments(
        tiers=4,
        min_users=40000,
        max_users=60000,
        last_tier_allocation=25.0
    )
    
    print(f"Tier 1 users: {result1.tiers[0].recipients}")
    print(f"Total users: {result1.total_users:,}")
    print(f"Valid: {result1.is_valid}")
    
    # Test with custom tier_1_users (5000)
    print("\n2. Testing with custom tier_1_users (5000):")
    result2 = engine.calculate_optimized_allocation_with_adjustments(
        tiers=4,
        min_users=40000,
        max_users=60000,
        last_tier_allocation=25.0,
        tier_1_users=5000
    )
    
    print(f"Tier 1 users: {result2.tiers[0].recipients}")
    print(f"Total users: {result2.total_users:,}")
    print(f"Valid: {result2.is_valid}")
    
    # Test with small tier_1_users (1000)
    print("\n3. Testing with custom tier_1_users (1000):")
    result3 = engine.calculate_optimized_allocation_with_adjustments(
        tiers=4,
        min_users=40000,
        max_users=60000,
        last_tier_allocation=25.0,
        tier_1_users=1000
    )
    
    print(f"Tier 1 users: {result3.tiers[0].recipients}")
    print(f"Total users: {result3.total_users:,}")
    print(f"Valid: {result3.is_valid}")
    
    print("\n=== Tier Breakdown Comparison ===")
    
    print("\nDefault (2000 Tier 1 users):")
    for tier in result1.tiers:
        print(f"  Tier {tier.tier}: {tier.recipients:,} users, {tier.tokens_per_user} tokens/user")
    
    print("\nCustom (5000 Tier 1 users):")
    for tier in result2.tiers:
        print(f"  Tier {tier.tier}: {tier.recipients:,} users, {tier.tokens_per_user} tokens/user")
    
    print("\nCustom (1000 Tier 1 users):")
    for tier in result3.tiers:
        print(f"  Tier {tier.tier}: {tier.recipients:,} users, {tier.tokens_per_user} tokens/user")

if __name__ == "__main__":
    test_tier_1_users_parameter()