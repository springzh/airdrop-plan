#!/usr/bin/env python3
"""
Test specific validation error scenarios to verify automatic adjustment.
"""

import sys
import logging
sys.path.append('.')
from airdrop_planner.allocation_engine import AllocationEngine

# Setup logging to see debug output
logging.basicConfig(level=logging.INFO, format='%(name)s - %(levelname)s - %(message)s')

def test_validation_error_scenarios():
    """Test specific validation error scenarios."""
    engine = AllocationEngine()
    
    print("=== Testing Specific Validation Error Scenarios ===")
    
    # Create a test case that should specifically trigger Tier 2 ratio error
    # by manually creating an invalid allocation and testing the adjustment
    
    print("\n1. Testing Tier 2 ratio validation error handling...")
    
    # Use parameters that are more likely to cause Tier 2 ratio issues
    result = engine.calculate_optimized_allocation_with_adjustments(
        tiers=5,
        min_users=50000,
        max_users=80000,
        last_tier_allocation=20.0
    )
    
    print(f"Result:")
    print(f"Valid: {result.is_valid}")
    print(f"Total users: {result.total_users:,}")
    print(f"Total tokens: {result.total_tokens:,.1f}")
    
    if result.error_message:
        print(f"Error: {result.error_message}")
    
    if result.is_valid:
        print("✅ Allocation is valid")
        
        # Check if adjustments were made
        if hasattr(result, 'efficiency_metrics') and result.efficiency_metrics:
            adjustment_rounds = result.efficiency_metrics.get('adjustment_rounds', 0)
            if adjustment_rounds > 0:
                print(f"🔄 Adjustments made: {adjustment_rounds} rounds")
            else:
                print("✅ No adjustments needed")
        
        # Verify Tier 2 ratio specifically
        if len(result.tiers) >= 2:
            tier_1 = next((t for t in result.tiers if t.tier == 1), None)
            tier_2 = next((t for t in result.tiers if t.tier == 2), None)
            if tier_1 and tier_2:
                required_ratio = 0.20
                actual_ratio = tier_2.tokens_per_user / tier_1.tokens_per_user
                print(f"\nTier 2 ratio check:")
                print(f"  Tier 1: {tier_1.tokens_per_user} tokens/user")
                print(f"  Tier 2: {tier_2.tokens_per_user} tokens/user")
                print(f"  Required: {required_ratio*100:.0f}% of Tier 1 ({tier_1.tokens_per_user * required_ratio:.1f} tokens)")
                print(f"  Actual: {actual_ratio*100:.1f}% of Tier 1")
                if actual_ratio >= required_ratio:
                    print("  ✅ Tier 2 ratio requirement met")
                else:
                    print("  ❌ Tier 2 ratio requirement not met")
        
        # Show tier breakdown
        print("\nTier breakdown:")
        for tier in result.tiers:
            print(f"  Tier {tier.tier}: {tier.recipients:,} users, {tier.tokens_per_user} tokens/user, {tier.total_tokens:,.1f} total")
    else:
        print("❌ Allocation failed")
    
    print("\n" + "="*80)
    
    # Test another scenario
    print("\n2. Testing another scenario with different parameters...")
    
    result2 = engine.calculate_optimized_allocation_with_adjustments(
        tiers=4,
        min_users=30000,
        max_users=50000,
        last_tier_allocation=30.0
    )
    
    print(f"Result:")
    print(f"Valid: {result2.is_valid}")
    print(f"Total users: {result2.total_users:,}")
    print(f"Total tokens: {result2.total_tokens:,.1f}")
    
    if result2.error_message:
        print(f"Error: {result2.error_message}")
    
    if result2.is_valid:
        print("✅ Allocation is valid")
        
        # Check if adjustments were made
        if hasattr(result2, 'efficiency_metrics') and result2.efficiency_metrics:
            adjustment_rounds = result2.efficiency_metrics.get('adjustment_rounds', 0)
            if adjustment_rounds > 0:
                print(f"🔄 Adjustments made: {adjustment_rounds} rounds")
            else:
                print("✅ No adjustments needed")
        
        # Verify Tier 2 ratio specifically
        if len(result2.tiers) >= 2:
            tier_1 = next((t for t in result2.tiers if t.tier == 1), None)
            tier_2 = next((t for t in result2.tiers if t.tier == 2), None)
            if tier_1 and tier_2:
                required_ratio = 0.20
                actual_ratio = tier_2.tokens_per_user / tier_1.tokens_per_user
                print(f"\nTier 2 ratio check:")
                print(f"  Tier 1: {tier_1.tokens_per_user} tokens/user")
                print(f"  Tier 2: {tier_2.tokens_per_user} tokens/user")
                print(f"  Required: {required_ratio*100:.0f}% of Tier 1 ({tier_1.tokens_per_user * required_ratio:.1f} tokens)")
                print(f"  Actual: {actual_ratio*100:.1f}% of Tier 1")
                if actual_ratio >= required_ratio:
                    print("  ✅ Tier 2 ratio requirement met")
                else:
                    print("  ❌ Tier 2 ratio requirement not met")
        
        # Show tier breakdown
        print("\nTier breakdown:")
        for tier in result2.tiers:
            print(f"  Tier {tier.tier}: {tier.recipients:,} users, {tier.tokens_per_user} tokens/user, {tier.total_tokens:,.1f} total")
    else:
        print("❌ Allocation failed")

if __name__ == "__main__":
    test_validation_error_scenarios()