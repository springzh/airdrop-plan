"""
Unit tests for the AllocationEngine class.
"""

import unittest
from airdrop_planner.allocation_engine import AllocationEngine
from airdrop_planner.models import TokenConfig, TierAllocation


class TestAllocationEngine(unittest.TestCase):
    """Test cases for the AllocationEngine class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.engine = AllocationEngine()
        self.token_config = TokenConfig()
    
    def test_calculate_allocation_minimum_tiers(self):
        """Test allocation calculation with minimum tier count (4 tiers)."""
        result = self.engine.calculate_allocation(
            tiers=4,
            min_users=50000,
            max_users=100000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        self.assertEqual(len(result.tiers), 4)
        self.assertEqual(result.tiers[0].tier, 1)
        self.assertEqual(result.tiers[0].recipients, 2000)  # Tier 1 fixed at 2000 users
        self.assertGreaterEqual(result.total_users, 50000)
        self.assertLessEqual(result.total_users, 100000)
        
        # Check that tokens per user decreases with tier number
        for i in range(len(result.tiers) - 1):
            self.assertGreater(result.tiers[i].tokens_per_user, result.tiers[i + 1].tokens_per_user)
    
    def test_calculate_allocation_maximum_tiers(self):
        """Test allocation calculation with maximum tier count (10 tiers)."""
        result = self.engine.calculate_allocation(
            tiers=10,
            min_users=80000,
            max_users=120000,
            min_allocation=5.0
        )
        
        self.assertTrue(result.is_valid)
        self.assertEqual(len(result.tiers), 10)
        self.assertEqual(result.tiers[0].tier, 1)
        self.assertEqual(result.tiers[0].recipients, 2000)
        self.assertGreaterEqual(result.total_users, 80000)
        self.assertLessEqual(result.total_users, 120000)
        
        # Verify all tiers are present
        tier_numbers = [tier.tier for tier in result.tiers]
        self.assertEqual(tier_numbers, list(range(1, 11)))
    
    def test_calculate_allocation_tier_1_fixed_users(self):
        """Test that Tier 1 always has exactly 2000 users regardless of configuration."""
        configurations = [
            (4, 50000, 80000, 10.0),
            (6, 60000, 90000, 8.0),
            (10, 100000, 150000, 5.0)
        ]
        
        for tiers, min_users, max_users, min_allocation in configurations:
            with self.subTest(tiers=tiers):
                result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                self.assertTrue(result.is_valid)
                tier_1 = next(tier for tier in result.tiers if tier.tier == 1)
                self.assertEqual(tier_1.recipients, 2000)
    
    def test_calculate_allocation_total_tokens_approximation(self):
        """Test that total allocated tokens approximates 5,000,000."""
        result = self.engine.calculate_allocation(
            tiers=6,
            min_users=70000,
            max_users=100000,
            min_allocation=8.0
        )
        
        self.assertTrue(result.is_valid)
        # Allow for some rounding differences but should be close to 5M
        self.assertAlmostEqual(result.total_tokens, 5000000, delta=10000)
    
    def test_calculate_allocation_minimum_constraint_violation(self):
        """Test that allocation fails when minimum allocation constraint cannot be satisfied."""
        result = self.engine.calculate_allocation(
            tiers=10,
            min_users=200000,
            max_users=250000,
            min_allocation=50.0  # Very high minimum allocation
        )
        
        self.assertFalse(result.is_valid)
        self.assertIsNotNone(result.error_message)
        self.assertIn("impossible", result.error_message.lower())
    
    def test_calculate_allocation_user_range_violation(self):
        """Test that allocation fails when user count cannot fit within specified range."""
        result = self.engine.calculate_allocation(
            tiers=10,
            min_users=1000,  # Very low minimum that conflicts with tier requirements
            max_users=5000,   # Very low maximum
            min_allocation=100.0  # High minimum allocation
        )
        
        self.assertFalse(result.is_valid)
        self.assertIsNotNone(result.error_message)
        self.assertIn("too low", result.error_message)
    
    def test_calculate_allocation_equal_tier_distribution(self):
        """Test that tiers 2-N receive approximately equal total token allocations."""
        result = self.engine.calculate_allocation(
            tiers=6,
            min_users=80000,
            max_users=120000,
            min_allocation=5.0
        )
        
        self.assertTrue(result.is_valid)
        
        # Get tiers 2-6 total tokens
        remaining_tiers = [tier for tier in result.tiers if tier.tier > 1]
        tier_totals = [tier.total_tokens for tier in remaining_tiers]
        
        # Check that the total tokens for remaining tiers are reasonably equal
        # Allow for some variation due to user distribution rounding
        avg_total = sum(tier_totals) / len(tier_totals)
        for total in tier_totals:
            self.assertAlmostEqual(total, avg_total, delta=avg_total * 0.2)  # 20% tolerance
    
    def test_calculate_allocation_percentage_calculations(self):
        """Test that percentage of supply calculations are correct."""
        result = self.engine.calculate_allocation(
            tiers=5,
            min_users=60000,
            max_users=90000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        
        for tier in result.tiers:
            expected_percent = (tier.total_tokens / self.token_config.total_supply) * 100
            self.assertAlmostEqual(tier.percent_of_supply, expected_percent, places=4)
    
    def test_calculate_allocation_value_calculations(self):
        """Test that estimated value per user calculations are correct."""
        result = self.engine.calculate_allocation(
            tiers=5,
            min_users=60000,
            max_users=90000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        
        for tier in result.tiers:
            expected_value = tier.tokens_per_user * self.token_config.token_price
            self.assertAlmostEqual(tier.est_value_per_user, expected_value, places=2)
    
    def test_validate_constraints_valid_allocation(self):
        """Test constraint validation with a valid allocation."""
        result = self.engine.calculate_allocation(
            tiers=5,
            min_users=60000,
            max_users=90000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        is_valid, error_msg = self.engine.validate_constraints(
            result.tiers, 60000, 90000, 10.0
        )
        self.assertTrue(is_valid)
        self.assertEqual(error_msg, "All constraints satisfied")
    
    def test_validate_constraints_empty_allocation(self):
        """Test constraint validation with empty allocation."""
        is_valid, error_msg = self.engine.validate_constraints([])
        self.assertFalse(is_valid)
        self.assertEqual(error_msg, "Empty allocation provided")
    
    def test_validate_constraints_wrong_tier_1_users(self):
        """Test constraint validation fails when Tier 1 doesn't have 2000 users."""
        # Create a mock allocation with wrong Tier 1 user count
        mock_allocation = [
            TierAllocation(
                tier=1,
                user_category="Tier 1",
                recipients=1500,  # Wrong count
                tokens_per_user=1000.0,
                total_tokens=1500000.0,
                percent_of_supply=0.15,
                est_value_per_user=1000.0,
                selection_criteria="Top users"
            )
        ]
        
        is_valid, error_msg = self.engine.validate_constraints(mock_allocation)
        self.assertFalse(is_valid)
        self.assertIn("Tier 1 must have exactly 2000 users", error_msg)
    
    def test_optimize_distribution_maintains_structure(self):
        """Test that optimize_distribution maintains the allocation structure."""
        result = self.engine.calculate_allocation(
            tiers=5,
            min_users=60000,
            max_users=90000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        
        optimized = self.engine.optimize_distribution(
            result.tiers, 60000, 90000, 10.0
        )
        
        self.assertEqual(len(optimized), len(result.tiers))
        for i, tier in enumerate(optimized):
            self.assertEqual(tier.tier, result.tiers[i].tier)
            # Recipients might change during optimization
            self.assertGreater(tier.recipients, 0)
            self.assertGreater(tier.tokens_per_user, 0)
    
    def test_optimize_distribution_empty_allocation(self):
        """Test optimize_distribution with empty allocation."""
        result = self.engine.optimize_distribution([], 50000, 100000, 10.0)
        self.assertEqual(result, [])
    
    def test_allocation_precision_rounding(self):
        """Test that token amounts are properly rounded to 1 decimal place."""
        result = self.engine.calculate_allocation(
            tiers=4,
            min_users=50000,
            max_users=80000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        
        for tier in result.tiers:
            # Check that tokens_per_user has at most 1 decimal place
            self.assertEqual(tier.tokens_per_user, round(tier.tokens_per_user, 1))
            # Check that total_tokens has at most 1 decimal place
            self.assertEqual(tier.total_tokens, round(tier.total_tokens, 1))


    def test_validate_constraints_user_range_violations(self):
        """Test constraint validation with user range violations."""
        result = self.engine.calculate_allocation(
            tiers=5,
            min_users=60000,
            max_users=90000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        
        # Test minimum user violation
        is_valid, error_msg = self.engine.validate_constraints(
            result.tiers, 100000, 120000, 10.0  # min_users too high
        )
        self.assertFalse(is_valid)
        self.assertIn("below minimum", error_msg)
        
        # Test maximum user violation
        is_valid, error_msg = self.engine.validate_constraints(
            result.tiers, 10000, 50000, 10.0  # max_users too low
        )
        self.assertFalse(is_valid)
        self.assertIn("exceeds maximum", error_msg)
    
    def test_validate_constraints_minimum_allocation_violation(self):
        """Test constraint validation with minimum allocation violations."""
        result = self.engine.calculate_allocation(
            tiers=5,
            min_users=60000,
            max_users=90000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        
        # Test minimum allocation violation
        is_valid, error_msg = self.engine.validate_constraints(
            result.tiers, 60000, 90000, 1000.0  # min_allocation too high
        )
        self.assertFalse(is_valid)
        self.assertIn("below minimum", error_msg)
    
    def test_validate_constraints_calculation_consistency(self):
        """Test that constraint validation catches calculation inconsistencies."""
        # Create a mock allocation with inconsistent calculations
        mock_allocation = [
            TierAllocation(
                tier=1,
                user_category="Tier 1",
                recipients=2000,
                tokens_per_user=1000.0,
                total_tokens=1500000.0,  # Inconsistent: should be 2,000,000
                percent_of_supply=0.15,
                est_value_per_user=1000.0,
                selection_criteria="Top users"
            )
        ]
        
        is_valid, error_msg = self.engine.validate_constraints(mock_allocation)
        self.assertFalse(is_valid)
        self.assertIn("deviates too much from target", error_msg)
    
    def test_validate_constraints_negative_values(self):
        """Test constraint validation with negative or zero values."""
        mock_allocation = [
            TierAllocation(
                tier=1,
                user_category="Tier 1",
                recipients=0,  # Invalid
                tokens_per_user=1000.0,
                total_tokens=0,
                percent_of_supply=0.0,
                est_value_per_user=1000.0,
                selection_criteria="Top users"
            )
        ]
        
        is_valid, error_msg = self.engine.validate_constraints(mock_allocation)
        self.assertFalse(is_valid)
        self.assertIn("must have exactly 2000 users", error_msg)
    
    def test_optimize_distribution_user_range_adjustment(self):
        """Test that optimize_distribution adjusts user counts to fit within range."""
        # Create an initial allocation
        result = self.engine.calculate_allocation(
            tiers=4,
            min_users=50000,
            max_users=80000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        
        # Optimize for a different user range
        optimized = self.engine.optimize_distribution(
            result.tiers, 90000, 120000, 10.0  # Higher user range
        )
        
        total_optimized_users = sum(tier.recipients for tier in optimized)
        self.assertGreaterEqual(total_optimized_users, 90000)
        self.assertLessEqual(total_optimized_users, 120000)
        
        # Tier 1 should still have 2000 users
        tier_1 = next(tier for tier in optimized if tier.tier == 1)
        self.assertEqual(tier_1.recipients, 2000)
    
    def test_optimize_distribution_minimum_allocation_constraint(self):
        """Test that optimize_distribution respects minimum allocation constraints."""
        result = self.engine.calculate_allocation(
            tiers=4,
            min_users=50000,
            max_users=80000,
            min_allocation=5.0
        )
        
        self.assertTrue(result.is_valid)
        
        # Optimize with higher minimum allocation
        optimized = self.engine.optimize_distribution(
            result.tiers, 50000, 80000, 20.0  # Higher minimum
        )
        
        # All tiers should meet the minimum allocation
        for tier in optimized:
            self.assertGreaterEqual(tier.tokens_per_user, 20.0)
    
    def test_impossible_constraints_detection(self):
        """Test detection of impossible constraint scenarios."""
        # Test with impossible minimum allocation
        result = self.engine.calculate_allocation(
            tiers=10,
            min_users=200000,
            max_users=250000,
            min_allocation=100.0  # Impossible with these parameters
        )
        
        self.assertFalse(result.is_valid)
        self.assertIn("impossible", result.error_message.lower())
    
    def test_impossible_constraints_tier_count(self):
        """Test detection of invalid tier counts."""
        # Test with invalid tier count
        result = self.engine.calculate_allocation(
            tiers=15,  # Too high
            min_users=50000,
            max_users=100000,
            min_allocation=10.0
        )
        
        self.assertFalse(result.is_valid)
        self.assertIn("outside valid range", result.error_message)
    
    def test_impossible_constraints_user_range(self):
        """Test detection of impossible user ranges."""
        # Test with min > max users
        result = self.engine.calculate_allocation(
            tiers=5,
            min_users=100000,
            max_users=50000,  # Invalid: max < min
            min_allocation=10.0
        )
        
        self.assertFalse(result.is_valid)
        self.assertIn("cannot be greater than maximum", result.error_message)
    
    def test_impossible_constraints_insufficient_max_users(self):
        """Test detection of insufficient maximum users for tier requirements."""
        # Test with max users too low for tier requirements
        result = self.engine.calculate_allocation(
            tiers=10,
            min_users=5000,
            max_users=8000,  # Too low for 10 tiers
            min_allocation=10.0
        )
        
        self.assertFalse(result.is_valid)
        self.assertIn("too low", result.error_message)
    
    def test_constraint_optimization_integration(self):
        """Test integration of constraint validation and optimization."""
        # Create a scenario that requires optimization
        result = self.engine.calculate_allocation(
            tiers=6,
            min_users=70000,
            max_users=100000,
            min_allocation=8.0
        )
        
        # Should succeed (possibly after optimization)
        self.assertTrue(result.is_valid)
        
        # Validate the final result meets all constraints
        is_valid, error_msg = self.engine.validate_constraints(
            result.tiers, 70000, 100000, 8.0
        )
        self.assertTrue(is_valid, f"Final allocation failed validation: {error_msg}")
        
        # Check that total users is within range
        self.assertGreaterEqual(result.total_users, 70000)
        self.assertLessEqual(result.total_users, 100000)
        
        # Check that all tiers meet minimum allocation
        for tier in result.tiers:
            self.assertGreaterEqual(tier.tokens_per_user, 8.0)
    
    def test_token_amount_precision_rounding(self):
        """Test that all token amounts are rounded to exactly 1 decimal place."""
        result = self.engine.calculate_allocation(
            tiers=5,
            min_users=60000,
            max_users=90000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        
        for tier in result.tiers:
            # Check tokens_per_user has exactly 1 decimal place
            self.assertEqual(tier.tokens_per_user, round(tier.tokens_per_user, 1))
            # Verify no more than 1 decimal place by checking string representation
            tokens_str = f"{tier.tokens_per_user:.10f}".rstrip('0').rstrip('.')
            decimal_places = len(tokens_str.split('.')[-1]) if '.' in tokens_str else 0
            self.assertLessEqual(decimal_places, 1, f"tokens_per_user {tier.tokens_per_user} has more than 1 decimal place")
            
            # Check total_tokens has exactly 1 decimal place
            self.assertEqual(tier.total_tokens, round(tier.total_tokens, 1))
            total_str = f"{tier.total_tokens:.10f}".rstrip('0').rstrip('.')
            decimal_places = len(total_str.split('.')[-1]) if '.' in total_str else 0
            self.assertLessEqual(decimal_places, 1, f"total_tokens {tier.total_tokens} has more than 1 decimal place")
    
    def test_percentage_of_supply_calculation_accuracy(self):
        """Test that percentage of supply calculations use 1B total supply and are accurate."""
        result = self.engine.calculate_allocation(
            tiers=4,
            min_users=50000,
            max_users=80000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        
        total_supply = 1_000_000_000  # 1 billion tokens
        
        for tier in result.tiers:
            # Calculate expected percentage
            expected_percent = round((tier.total_tokens / total_supply) * 100, 4)
            self.assertEqual(tier.percent_of_supply, expected_percent)
            
            # Verify percentage is rounded to exactly 4 decimal places
            percent_str = f"{tier.percent_of_supply:.10f}".rstrip('0').rstrip('.')
            decimal_places = len(percent_str.split('.')[-1]) if '.' in percent_str else 0
            self.assertLessEqual(decimal_places, 4, f"percent_of_supply {tier.percent_of_supply} has more than 4 decimal places")
        
        # Verify total percentage is reasonable (should be around 0.5% for 5M out of 1B)
        total_percentage = sum(tier.percent_of_supply for tier in result.tiers)
        expected_total_percentage = round((result.total_tokens / total_supply) * 100, 4)
        self.assertAlmostEqual(total_percentage, expected_total_percentage, places=4)
    
    def test_estimated_value_calculation_accuracy(self):
        """Test that estimated value per user calculations use $1.00 token price and are accurate."""
        result = self.engine.calculate_allocation(
            tiers=4,
            min_users=50000,
            max_users=80000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        
        token_price = 1.00  # $1.00 per token
        
        for tier in result.tiers:
            # Calculate expected value
            expected_value = round(tier.tokens_per_user * token_price, 2)
            self.assertEqual(tier.est_value_per_user, expected_value)
            
            # Verify value is rounded to exactly 2 decimal places
            value_str = f"{tier.est_value_per_user:.10f}".rstrip('0').rstrip('.')
            decimal_places = len(value_str.split('.')[-1]) if '.' in value_str else 0
            self.assertLessEqual(decimal_places, 2, f"est_value_per_user {tier.est_value_per_user} has more than 2 decimal places")
            
            # Verify the calculation is consistent
            self.assertAlmostEqual(tier.est_value_per_user, tier.tokens_per_user * token_price, places=2)
    
    def test_monetary_calculations_with_token_config(self):
        """Test that monetary calculations respect the TokenConfig settings."""
        # Create custom token config
        custom_config = TokenConfig(
            name="Test Token",
            ticker="TEST",
            total_supply=2_000_000_000,  # 2B tokens
            airdrop_allocation=10_000_000,  # 10M tokens
            token_price=2.50  # $2.50 per token
        )
        
        engine = AllocationEngine(token_config=custom_config)
        
        result = engine.calculate_allocation(
            tiers=4,
            min_users=50000,
            max_users=80000,
            min_allocation=10.0
        )
        
        self.assertTrue(result.is_valid)
        
        for tier in result.tiers:
            # Check percentage calculation uses custom total supply
            expected_percent = round((tier.total_tokens / custom_config.total_supply) * 100, 4)
            self.assertEqual(tier.percent_of_supply, expected_percent)
            
            # Check value calculation uses custom token price
            expected_value = round(tier.tokens_per_user * custom_config.token_price, 2)
            self.assertEqual(tier.est_value_per_user, expected_value)
        
        # Check total allocation approximates custom airdrop allocation
        self.assertAlmostEqual(result.total_tokens, custom_config.airdrop_allocation, delta=50000)
    
    def test_calculation_consistency_after_optimization(self):
        """Test that all calculations remain consistent after optimization."""
        result = self.engine.calculate_allocation(
            tiers=6,
            min_users=70000,
            max_users=100000,
            min_allocation=8.0
        )
        
        self.assertTrue(result.is_valid)
        
        # Test optimization
        optimized = self.engine.optimize_distribution(
            result.tiers, 80000, 120000, 10.0
        )
        
        for tier in optimized:
            # Verify all calculations are consistent after optimization
            expected_total = round(tier.tokens_per_user * tier.recipients, 1)
            self.assertEqual(tier.total_tokens, expected_total)
            
            expected_percent = round((tier.total_tokens / self.token_config.total_supply) * 100, 4)
            self.assertEqual(tier.percent_of_supply, expected_percent)
            
            expected_value = round(tier.tokens_per_user * self.token_config.token_price, 2)
            self.assertEqual(tier.est_value_per_user, expected_value)
            
            # Verify precision requirements
            self.assertEqual(tier.tokens_per_user, round(tier.tokens_per_user, 1))
            self.assertEqual(tier.total_tokens, round(tier.total_tokens, 1))
    
    def test_error_handling_optimization_failure(self):
        """Test error handling when optimization fails to satisfy constraints."""
        # Create a scenario with truly impossible constraints
        result = self.engine.calculate_allocation(
            tiers=10,
            min_users=500000,  # Very high
            max_users=600000,  # Very high
            min_allocation=50.0  # High minimum with high user count
        )
        
        self.assertFalse(result.is_valid)
        self.assertIsNotNone(result.error_message)
        # Should mention optimization attempt
        self.assertTrue(
            "optimization" in result.error_message.lower() or 
            "impossible" in result.error_message.lower()
        )


if __name__ == '__main__':
    unittest.main()