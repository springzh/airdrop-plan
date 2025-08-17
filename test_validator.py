"""
Unit tests for the Validator class.
Tests all validation scenarios including edge cases.
"""

import unittest
from airdrop_planner.validator import Validator


class TestValidator(unittest.TestCase):
    """Test cases for the Validator class."""
    
    def test_validate_tier_count_valid_cases(self):
        """Test valid tier count scenarios."""
        # Test minimum valid tier count
        is_valid, error = Validator.validate_tier_count(4)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
        
        # Test maximum valid tier count
        is_valid, error = Validator.validate_tier_count(10)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
        
        # Test middle range
        is_valid, error = Validator.validate_tier_count(7)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
    
    def test_validate_tier_count_invalid_cases(self):
        """Test invalid tier count scenarios."""
        # Test below minimum
        is_valid, error = Validator.validate_tier_count(3)
        self.assertFalse(is_valid)
        self.assertIn("must be at least 4", error)
        
        # Test above maximum
        is_valid, error = Validator.validate_tier_count(11)
        self.assertFalse(is_valid)
        self.assertIn("must be at most 10", error)
        
        # Test zero
        is_valid, error = Validator.validate_tier_count(0)
        self.assertFalse(is_valid)
        self.assertIn("must be at least 4", error)
        
        # Test negative
        is_valid, error = Validator.validate_tier_count(-1)
        self.assertFalse(is_valid)
        self.assertIn("must be at least 4", error)
        
        # Test non-integer types
        is_valid, error = Validator.validate_tier_count(5.5)
        self.assertFalse(is_valid)
        self.assertIn("must be an integer", error)
        
        is_valid, error = Validator.validate_tier_count("5")
        self.assertFalse(is_valid)
        self.assertIn("must be an integer", error)
    
    def test_validate_user_range_valid_cases(self):
        """Test valid user range scenarios."""
        # Test minimum valid range
        is_valid, error = Validator.validate_user_range(2000, 2000)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
        
        # Test typical range
        is_valid, error = Validator.validate_user_range(50000, 100000)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
        
        # Test large range
        is_valid, error = Validator.validate_user_range(10000, 500000)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
    
    def test_validate_user_range_invalid_cases(self):
        """Test invalid user range scenarios."""
        # Test min > max
        is_valid, error = Validator.validate_user_range(100000, 50000)
        self.assertFalse(is_valid)
        self.assertIn("cannot be greater than maximum", error)
        
        # Test negative values
        is_valid, error = Validator.validate_user_range(-1000, 50000)
        self.assertFalse(is_valid)
        self.assertIn("must be positive", error)
        
        is_valid, error = Validator.validate_user_range(50000, -1000)
        self.assertFalse(is_valid)
        self.assertIn("must be positive", error)
        
        # Test zero values
        is_valid, error = Validator.validate_user_range(0, 50000)
        self.assertFalse(is_valid)
        self.assertIn("must be positive", error)
        
        is_valid, error = Validator.validate_user_range(50000, 0)
        self.assertFalse(is_valid)
        self.assertIn("must be positive", error)
        
        # Test max_users less than Tier 1 requirement
        is_valid, error = Validator.validate_user_range(1000, 1500)
        self.assertFalse(is_valid)
        self.assertIn("must be at least 2000 to accommodate Tier 1", error)
        
        # Test min_users less than Tier 1 requirement
        is_valid, error = Validator.validate_user_range(1000, 50000)
        self.assertFalse(is_valid)
        self.assertIn("must be at least 2000 for meaningful tier distribution", error)
        
        # Test non-integer types
        is_valid, error = Validator.validate_user_range(50000.5, 100000)
        self.assertFalse(is_valid)
        self.assertIn("must be an integer", error)
        
        is_valid, error = Validator.validate_user_range(50000, "100000")
        self.assertFalse(is_valid)
        self.assertIn("must be an integer", error)
    
    def test_validate_minimum_allocation_valid_cases(self):
        """Test valid minimum allocation scenarios."""
        # Test reasonable allocation
        is_valid, error = Validator.validate_minimum_allocation(10.0)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
        
        # Test with specific parameters
        is_valid, error = Validator.validate_minimum_allocation(5.0, 5000000, 100000)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
        
        # Test integer allocation
        is_valid, error = Validator.validate_minimum_allocation(25)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
    
    def test_validate_minimum_allocation_invalid_cases(self):
        """Test invalid minimum allocation scenarios."""
        # Test negative allocation
        is_valid, error = Validator.validate_minimum_allocation(-5.0)
        self.assertFalse(is_valid)
        self.assertIn("must be positive", error)
        
        # Test zero allocation
        is_valid, error = Validator.validate_minimum_allocation(0)
        self.assertFalse(is_valid)
        self.assertIn("must be positive", error)
        
        # Test allocation too high for user count
        is_valid, error = Validator.validate_minimum_allocation(100.0, 5000000, 100000)
        self.assertFalse(is_valid)
        self.assertIn("cannot be satisfied", error)
        self.assertIn("Would need at least", error)
        
        # Test unreasonably high allocation
        is_valid, error = Validator.validate_minimum_allocation(5000.0)
        self.assertFalse(is_valid)
        self.assertIn("unreasonably high", error)
        
        # Test non-numeric types
        is_valid, error = Validator.validate_minimum_allocation("10.0")
        self.assertFalse(is_valid)
        self.assertIn("must be a number", error)
        
        is_valid, error = Validator.validate_minimum_allocation(None)
        self.assertFalse(is_valid)
        self.assertIn("must be a number", error)
    
    def test_validate_all_parameters_valid_cases(self):
        """Test valid complete parameter sets."""
        # Test typical configuration
        is_valid, error = Validator.validate_all_parameters(6, 50000, 100000, 10.0)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
        
        # Test minimum configuration
        is_valid, error = Validator.validate_all_parameters(4, 10000, 20000, 5.0)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
        
        # Test maximum configuration
        is_valid, error = Validator.validate_all_parameters(10, 100000, 200000, 15.0)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
    
    def test_validate_all_parameters_invalid_cases(self):
        """Test invalid complete parameter sets."""
        # Test invalid tier count
        is_valid, error = Validator.validate_all_parameters(3, 50000, 100000, 10.0)
        self.assertFalse(is_valid)
        self.assertIn("Tier validation failed", error)
        
        # Test invalid user range
        is_valid, error = Validator.validate_all_parameters(6, 100000, 50000, 10.0)
        self.assertFalse(is_valid)
        self.assertIn("User range validation failed", error)
        
        # Test invalid minimum allocation
        is_valid, error = Validator.validate_all_parameters(6, 50000, 100000, -10.0)
        self.assertFalse(is_valid)
        self.assertIn("Minimum allocation validation failed", error)
        
        # Test too many tiers for user count (cross-parameter validation)
        is_valid, error = Validator.validate_all_parameters(10, 2000, 2500, 10.0)
        self.assertFalse(is_valid)
        self.assertIn("would average only", error)
        self.assertIn("users each", error)
    
    def test_validate_allocation_result_valid_cases(self):
        """Test valid allocation result scenarios."""
        # Create mock tier allocation objects
        class MockTierAllocation:
            def __init__(self, tier, recipients, tokens_per_user, total_tokens):
                self.tier = tier
                self.recipients = recipients
                self.tokens_per_user = tokens_per_user
                self.total_tokens = total_tokens
        
        # Test valid 4-tier allocation
        allocations = [
            MockTierAllocation(1, 2000, 1000.0, 2000000),
            MockTierAllocation(2, 5000, 600.0, 3000000),
            MockTierAllocation(3, 8000, 125.0, 1000000),
            MockTierAllocation(4, 10000, 100.0, 1000000)
        ]
        
        # Note: Total is 7M, but we'll use a custom expected total for this test
        is_valid, error = Validator.validate_allocation_result(allocations, 7000000)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
    
    def test_validate_allocation_result_invalid_cases(self):
        """Test invalid allocation result scenarios."""
        class MockTierAllocation:
            def __init__(self, tier, recipients, tokens_per_user, total_tokens):
                self.tier = tier
                self.recipients = recipients
                self.tokens_per_user = tokens_per_user
                self.total_tokens = total_tokens
        
        # Test empty allocations
        is_valid, error = Validator.validate_allocation_result([])
        self.assertFalse(is_valid)
        self.assertIn("No tier allocations provided", error)
        
        # Test missing Tier 1
        allocations = [
            MockTierAllocation(2, 5000, 600.0, 3000000),
            MockTierAllocation(3, 8000, 125.0, 1000000)
        ]
        is_valid, error = Validator.validate_allocation_result(allocations)
        self.assertFalse(is_valid)
        self.assertIn("Tier 1 allocation missing", error)
        
        # Test Tier 1 with wrong user count
        allocations = [
            MockTierAllocation(1, 1500, 1000.0, 1500000),  # Wrong user count
            MockTierAllocation(2, 5000, 600.0, 3000000)
        ]
        is_valid, error = Validator.validate_allocation_result(allocations)
        self.assertFalse(is_valid)
        self.assertIn("must have exactly 2000 users", error)
        
        # Test total allocation deviation
        allocations = [
            MockTierAllocation(1, 2000, 1000.0, 2000000),
            MockTierAllocation(2, 5000, 600.0, 1000000)  # Total only 3M, far from 5M
        ]
        is_valid, error = Validator.validate_allocation_result(allocations)
        self.assertFalse(is_valid)
        self.assertIn("deviates too much", error)
        
        # Test incorrect tier ordering (higher tier has more tokens per user)
        allocations = [
            MockTierAllocation(1, 2000, 500.0, 1000000),   # Lower than tier 2
            MockTierAllocation(2, 5000, 600.0, 3000000),   # Higher than tier 1
            MockTierAllocation(3, 8000, 125.0, 1000000)
        ]
        is_valid, error = Validator.validate_allocation_result(allocations, 5000000)
        self.assertFalse(is_valid)
        self.assertIn("should have more tokens per user than", error)
    
    def test_edge_cases(self):
        """Test edge cases and boundary conditions."""
        # Test exact boundary values
        is_valid, error = Validator.validate_tier_count(4)  # Minimum
        self.assertTrue(is_valid)
        
        is_valid, error = Validator.validate_tier_count(10)  # Maximum
        self.assertTrue(is_valid)
        
        # Test user range at exact Tier 1 requirement
        is_valid, error = Validator.validate_user_range(2000, 2000)
        self.assertTrue(is_valid)
        
        # Test minimum allocation that exactly uses all tokens
        is_valid, error = Validator.validate_minimum_allocation(50.0, 5000000, 100000)
        self.assertTrue(is_valid)
        
        # Test allocation that would exactly exceed total
        is_valid, error = Validator.validate_minimum_allocation(50.1, 5000000, 100000)
        self.assertFalse(is_valid)


if __name__ == '__main__':
    # Run the tests
    unittest.main(verbosity=2)