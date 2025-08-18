#!/usr/bin/env python3
"""
Test script to verify the automatic adjustment logic for validation errors.
"""

import sys
import logging
sys.path.append('.')
from airdrop_planner.allocation_engine import AllocationEngine

# Setup logging to see debug output
logging.basicConfig(level=logging.INFO, format='%(name)s - %(levelname)s - %(message)s')

def test_automatic_adjustment():
    """Test automatic adjustment for validation errors."""
    engine = AllocationEngine()
    
    print("=== Testing Automatic Adjustment for Validation Errors ===")
    
    # Test case that should trigger Tier 2 ratio validation error
    test_cases = [
        {
            'name': 'Tier 2 ratio validation error',
            'tiers': 4,
            'min_users': 40000,
            'max_users': 60000,
            'last_tier_allocation': 25.0,
            'description': 'Should trigger Tier 2 ratio error and auto-adjust'
        },
        {
            'name': 'Another potential validation error case',
            'tiers': 6,
            'min_users': 60000,
            'max_users': 100000,
            'last_tier_allocation': 15.0,
            'description': 'Another case that might need adjustment'
        }
    ]
    
    for test_case in test_cases:
        print(f"\n--- {test_case['name']} ---")
        print(f"Description: {test_case['description']}")
        print(f"Parameters: {test_case['tiers']} tiers, {test_case['min_users']}-{test_case['max_users']} users, {test_case['last_tier_allocation']} min allocation")
        
        try:
            # Use the method that has double verification with adjustment
            result = engine.calculate_optimized_allocation_with_adjustments(
                test_case['tiers'], 
                test_case['min_users'], 
                test_case['max_users'], 
                test_case['last_tier_allocation']
            )
            
            print(f"\nResult:")
            print(f"Valid: {result.is_valid}")
            print(f"Total users: {result.total_users:,}")
            print(f"Total tokens: {result.total_tokens:,.1f}")
            
            if result.error_message:
                print(f"Error: {result.error_message}")
            
            if result.is_valid:
                print("✅ Allocation is valid after potential adjustments")
                
                # Check if adjustments were made
                if hasattr(result, 'efficiency_metrics') and result.efficiency_metrics:
                    adjustment_rounds = result.efficiency_metrics.get('adjustment_rounds', 0)
                    if adjustment_rounds > 0:
                        print(f"🔄 Adjustments made: {adjustment_rounds} rounds")
                    else:
                        print("✅ No adjustments needed")
                
                # Show tier breakdown
                print("\nTier breakdown:")
                for tier in result.tiers:
                    print(f"  Tier {tier.tier}: {tier.recipients:,} users, {tier.tokens_per_user} tokens/user, {tier.total_tokens:,.1f} total")
                
                # Verify Tier 2 ratio specifically
                if len(result.tiers) >= 2:
                    tier_1 = next((t for t in result.tiers if t.tier == 1), None)
                    tier_2 = next((t for t in result.tiers if t.tier == 2), None)
                    if tier_1 and tier_2:
                        required_ratio = 0.20
                        actual_ratio = tier_2.tokens_per_user / tier_1.tokens_per_user
                        print(f"\nTier 2 ratio check:")
                        print(f"  Required: {required_ratio*100:.0f}% of Tier 1")
                        print(f"  Actual: {actual_ratio*100:.1f}% of Tier 1")
                        if actual_ratio >= required_ratio:
                            print("  ✅ Tier 2 ratio requirement met")
                        else:
                            print("  ❌ Tier 2 ratio requirement not met")
            else:
                print("❌ Allocation failed even after adjustments")
                
        except Exception as e:
            print(f"❌ Exception occurred: {e}")
        
        print("\n" + "="*80)

if __name__ == "__main__":
    test_automatic_adjustment()