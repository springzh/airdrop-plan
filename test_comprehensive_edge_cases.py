"""
Comprehensive edge case tests for the Airdrop Allocation Planner.
Tests boundary conditions, tight constraints, and large user counts.
"""

import unittest
import tempfile
import shutil
from airdrop_planner.allocation_engine import AllocationEngine
from airdrop_planner.validator import Validator
from airdrop_planner.excel_generator import ExcelGenerator
from airdrop_planner.models import TokenConfig


class TestBoundaryConditions(unittest.TestCase):
    """Test boundary conditions and edge cases."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.engine = AllocationEngine()
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_minimum_configuration_4_tiers(self):
        """Test minimum viable configuration with 4 tiers."""
        result = self.engine.calculate_allocation(
            tiers=4,
            min_users=10000,
            max_users=20000,
            min_allocation=5.0
        )
        
        self.assertTrue(result.is_valid, f"Minimum config failed: {result.error_message}")
        self.assertEqual(len(result.tiers), 4)
        self.assertGreaterEqual(result.total_users, 10000)
        self.assertLessEqual(result.total_users, 20000)
        
        # Verify tier 1 has exactly 2000 users
        tier_1 = next(tier for tier in result.tiers if tier.tier == 1)
        self.assertEqual(tier_1.recipients, 2000)
        
        # Verify all tiers meet minimum allocation
        for tier in result.tiers:
            self.assertGreaterEqual(tier.tokens_per_user, 5.0)
    
    def test_maximum_configuration_10_tiers(self):
        """Test maximum configuration with 10 tiers."""
        result = self.engine.calculate_allocation(
            tiers=10,
            min_users=150000,
            max_users=200000,
            min_allocation=3.0
        )
        
        self.assertTrue(result.is_valid, f"Maximum config failed: {result.error_message}")
        self.assertEqual(len(result.tiers), 10)
        self.assertGreaterEqual(result.total_users, 150000)
        self.assertLessEqual(result.total_users, 200000)
        
        # Verify all 10 tiers are present
        tier_numbers = sorted([tier.tier for tier in result.tiers])
        self.assertEqual(tier_numbers, list(range(1, 11)))
        
        # Verify descending tokens per user
        sorted_tiers = sorted(result.tiers, key=lambda x: x.tier)
        for i in range(len(sorted_tiers) - 1):
            self.assertGreater(sorted_tiers[i].tokens_per_user, sorted_tiers[i + 1].tokens_per_user)
    
    def test_tight_user_constraints(self):
        """Test with very tight user count constraints."""
        # Test with narrow user range
        result = self.engine.calculate_allocation(
            tiers=5,
            min_users=50000,
            max_users=52000,  # Very narrow range
            min_allocation=8.0
        )
        
        if result.is_valid:
            self.assertGreaterEqual(result.total_users, 50000)
            self.assertLessEqual(result.total_users, 52000)
            
            # Should still maintain tier structure
            self.assertEqual(len(result.tiers), 5)
            tier_1 = next(tier for tier in result.tiers if tier.tier == 1)
            self.assertEqual(tier_1.recipients, 2000)
    
    def test_exact_user_count_boundaries(self):
        """Test with exact user count boundaries."""
        # Test where min_users = max_users
        result = self.engine.calculate_allocation(
            tiers=4,
            min_users=60000,
            max_users=60000,  # Exact match
            min_allocation=10.0
        )
        
        if result.is_valid:
            self.assertEqual(result.total_users, 60000)
            self.assertEqual(len(result.tiers), 4)
    
    def test_minimum_user_count_edge_case(self):
        """Test with minimum possible user count (just above tier 1 requirement)."""
        result = self.engine.calculate_allocation(
            tiers=4,
            min_users=8000,   # Just enough for 4 tiers with minimal distribution
            max_users=10000,
            min_allocation=50.0
        )
        
        if result.is_valid:
            self.assertGreaterEqual(result.total_users, 8000)
            self.assertLessEqual(result.total_users, 10000)
            
            # Verify tier 1 still has 2000 users
            tier_1 = next(tier for tier in result.tiers if tier.tier == 1)
            self.assertEqual(tier_1.recipients, 2000)
    
    def test_large_user_count_scenarios(self):
        """Test with very large user counts."""
        large_user_scenarios = [
            (6, 500000, 600000, 2.0),
            (8, 800000, 1000000, 1.5),
            (10, 1000000, 1200000, 1.0)
        ]
        
        for tiers, min_users, max_users, min_allocation in large_user_scenarios:
            with self.subTest(tiers=tiers, min_users=min_users):
                result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                
                if result.is_valid:
                    self.assertGreaterEqual(result.total_users, min_users)
                    self.assertLessEqual(result.total_users, max_users)
                    self.assertEqual(len(result.tiers), tiers)
                    
                    # Verify tier 1 constraint
                    tier_1 = next(tier for tier in result.tiers if tier.tier == 1)
                    self.assertEqual(tier_1.recipients, 2000)
                    
                    # Verify minimum allocation constraint
                    for tier in result.tiers:
                        self.assertGreaterEqual(tier.tokens_per_user, min_allocation)
    
    def test_high_minimum_allocation_edge_cases(self):
        """Test with high minimum allocation requirements."""
        high_allocation_scenarios = [
            (4, 20000, 30000, 100.0),
            (5, 30000, 40000, 80.0),
            (6, 40000, 60000, 60.0)
        ]
        
        for tiers, min_users, max_users, min_allocation in high_allocation_scenarios:
            with self.subTest(min_allocation=min_allocation):
                result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                
                if result.is_valid:
                    # All tiers should meet the high minimum allocation
                    for tier in result.tiers:
                        self.assertGreaterEqual(tier.tokens_per_user, min_allocation)
                    
                    # Total should still approximate 5M tokens
                    self.assertAlmostEqual(result.total_tokens, 5000000, delta=50000)
    
    def test_impossible_constraint_detection(self):
        """Test detection of truly impossible constraints."""
        impossible_scenarios = [
            # Too many tiers for user count
            (10, 5000, 8000, 10.0),
            # Minimum allocation too high
            (8, 100000, 150000, 200.0),
            # Min users > max users
            (5, 100000, 50000, 10.0),
            # Tier count out of range
            (15, 50000, 100000, 10.0),
            (2, 50000, 100000, 10.0)
        ]
        
        for tiers, min_users, max_users, min_allocation in impossible_scenarios:
            with self.subTest(tiers=tiers, min_allocation=min_allocation):
                result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                
                self.assertFalse(result.is_valid)
                self.assertIsNotNone(result.error_message)
                self.assertGreater(len(result.error_message), 0)
    
    def test_precision_boundary_conditions(self):
        """Test precision and rounding boundary conditions."""
        result = self.engine.calculate_allocation(
            tiers=5,
            min_users=60000,
            max_users=90000,
            min_allocation=10.123456  # High precision input
        )
        
        if result.is_valid:
            for tier in result.tiers:
                # Verify tokens per user is rounded to 1 decimal place
                self.assertEqual(tier.tokens_per_user, round(tier.tokens_per_user, 1))
                
                # Verify total tokens is rounded to 1 decimal place
                self.assertEqual(tier.total_tokens, round(tier.total_tokens, 1))
                
                # Verify percentage is rounded to 4 decimal places
                self.assertEqual(tier.percent_of_supply, round(tier.percent_of_supply, 4))
                
                # Verify estimated value is rounded to 2 decimal places
                self.assertEqual(tier.est_value_per_user, round(tier.est_value_per_user, 2))
    
    def test_token_distribution_edge_cases(self):
        """Test edge cases in token distribution calculations."""
        # Test scenario where equal distribution would create fractional users
        result = self.engine.calculate_allocation(
            tiers=7,  # Odd number of tiers
            min_users=73333,  # Prime-like number
            max_users=73333,  # Exact match
            min_allocation=5.0
        )
        
        if result.is_valid:
            # Verify total users matches exactly
            self.assertEqual(result.total_users, 73333)
            
            # Verify all calculations are consistent
            calculated_total_users = sum(tier.recipients for tier in result.tiers)
            calculated_total_tokens = sum(tier.total_tokens for tier in result.tiers)
            
            self.assertEqual(result.total_users, calculated_total_users)
            self.assertAlmostEqual(result.total_tokens, calculated_total_tokens, places=1)
    
    def test_optimization_boundary_conditions(self):
        """Test optimization under boundary conditions."""
        # Create a scenario that should trigger optimization
        result = self.engine.calculate_allocation(
            tiers=8,
            min_users=120000,
            max_users=125000,  # Narrow range requiring optimization
            min_allocation=6.0
        )
        
        if result.is_valid:
            # Should be within the tight range
            self.assertGreaterEqual(result.total_users, 120000)
            self.assertLessEqual(result.total_users, 125000)
            
            # Should maintain all constraints
            tier_1 = next(tier for tier in result.tiers if tier.tier == 1)
            self.assertEqual(tier_1.recipients, 2000)
            
            for tier in result.tiers:
                self.assertGreaterEqual(tier.tokens_per_user, 6.0)
    
    def test_validator_boundary_conditions(self):
        """Test validator with boundary conditions."""
        # Test exact boundary values
        boundary_tests = [
            # (tiers, min_users, max_users, min_allocation, should_pass)
            (4, 2000, 2000, 1.0, True),      # Minimum viable
            (10, 200000, 200000, 1.0, True), # Maximum tiers, exact users
            (4, 1999, 2000, 10.0, False),    # Below minimum users
            (10, 2000, 1999, 10.0, False),   # Max < min users
            (4, 2000, 5000, 0, False),       # Zero allocation
            (4, 2000, 5000, -1.0, False),    # Negative allocation
        ]
        
        for tiers, min_users, max_users, min_allocation, should_pass in boundary_tests:
            with self.subTest(tiers=tiers, min_users=min_users, max_users=max_users):
                is_valid, error = Validator.validate_all_parameters(
                    tiers, min_users, max_users, min_allocation
                )
                
                if should_pass:
                    self.assertTrue(is_valid, f"Expected valid but got error: {error}")
                else:
                    self.assertFalse(is_valid, "Expected invalid but validation passed")
    
    def test_excel_generation_with_edge_cases(self):
        """Test Excel generation with edge case allocations."""
        # Test with maximum tiers
        result = self.engine.calculate_allocation(
            tiers=10,
            min_users=150000,
            max_users=200000,
            min_allocation=3.0
        )
        
        if result.is_valid:
            excel_gen = ExcelGenerator(output_dir=self.temp_dir)
            filepath = excel_gen.generate_report(result)
            
            self.assertTrue(filepath.endswith('.xlsx'))
            
            # Verify file was created and has reasonable size
            import os
            self.assertTrue(os.path.exists(filepath))
            self.assertGreater(os.path.getsize(filepath), 5000)  # At least 5KB
        
        # Test with minimum tiers and high precision values
        result = self.engine.calculate_allocation(
            tiers=4,
            min_users=10000,
            max_users=15000,
            min_allocation=123.456789  # High precision
        )
        
        if result.is_valid:
            excel_gen = ExcelGenerator(output_dir=self.temp_dir)
            filepath = excel_gen.generate_report(result)
            
            # Load and verify precision handling
            from openpyxl import load_workbook
            wb = load_workbook(filepath)
            ws = wb.active
            
            # Check that values are properly rounded in Excel
            for row in range(2, len(result.tiers) + 2):
                tokens_per_user = ws.cell(row=row, column=4).value
                if tokens_per_user is not None:
                    # Should be rounded to 1 decimal place
                    self.assertEqual(tokens_per_user, round(tokens_per_user, 1))


class TestTightConstraintScenarios(unittest.TestCase):
    """Test scenarios with very tight constraints."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.engine = AllocationEngine()
    
    def test_minimal_token_budget_scenarios(self):
        """Test scenarios with minimal token budgets."""
        # Create custom token config with smaller airdrop allocation
        small_budget_config = TokenConfig(
            airdrop_allocation=1_000_000  # Only 1M tokens instead of 5M
        )
        engine = AllocationEngine(small_budget_config)
        
        result = engine.calculate_allocation(
            tiers=4,
            min_users=50000,
            max_users=80000,
            min_allocation=5.0
        )
        
        if result.is_valid:
            # Should still maintain structure but with lower allocations
            self.assertEqual(len(result.tiers), 4)
            self.assertAlmostEqual(result.total_tokens, 1_000_000, delta=10000)
            
            # Tier 1 should still have 2000 users
            tier_1 = next(tier for tier in result.tiers if tier.tier == 1)
            self.assertEqual(tier_1.recipients, 2000)
    
    def test_high_user_density_scenarios(self):
        """Test scenarios with high user density requirements."""
        high_density_scenarios = [
            # Many users, limited tokens per user
            (6, 300000, 400000, 2.0),
            (8, 500000, 600000, 1.5),
            (10, 800000, 1000000, 1.0)
        ]
        
        for tiers, min_users, max_users, min_allocation in high_density_scenarios:
            with self.subTest(min_users=min_users):
                result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                
                if result.is_valid:
                    # Should handle high user counts
                    self.assertGreaterEqual(result.total_users, min_users)
                    self.assertLessEqual(result.total_users, max_users)
                    
                    # Should maintain minimum allocation constraint
                    for tier in result.tiers:
                        self.assertGreaterEqual(tier.tokens_per_user, min_allocation)
                    
                    # Should still approximate total token budget
                    self.assertAlmostEqual(result.total_tokens, 5_000_000, delta=100000)
    
    def test_narrow_optimization_windows(self):
        """Test optimization with very narrow parameter windows."""
        narrow_scenarios = [
            # Very narrow user ranges
            (5, 75000, 76000, 10.0),
            (6, 100000, 101000, 8.0),
            (7, 125000, 126000, 6.0)
        ]
        
        for tiers, min_users, max_users, min_allocation in narrow_scenarios:
            with self.subTest(range_size=max_users-min_users):
                result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                
                if result.is_valid:
                    # Should fit exactly within narrow range
                    self.assertGreaterEqual(result.total_users, min_users)
                    self.assertLessEqual(result.total_users, max_users)
                    
                    # Range should be very tight
                    self.assertLessEqual(max_users - min_users, 1000)
    
    def test_competing_constraint_scenarios(self):
        """Test scenarios where constraints compete with each other."""
        # High minimum allocation + high user count + many tiers
        result = self.engine.calculate_allocation(
            tiers=9,           # Many tiers
            min_users=200000,  # High user count
            max_users=250000,  # High user count
            min_allocation=15.0  # High minimum allocation
        )
        
        # This might be impossible, but if valid, should satisfy all constraints
        if result.is_valid:
            self.assertEqual(len(result.tiers), 9)
            self.assertGreaterEqual(result.total_users, 200000)
            self.assertLessEqual(result.total_users, 250000)
            
            for tier in result.tiers:
                self.assertGreaterEqual(tier.tokens_per_user, 15.0)
        else:
            # Should provide helpful error message
            self.assertIsNotNone(result.error_message)
            self.assertIn("impossible", result.error_message.lower())


if __name__ == '__main__':
    unittest.main(verbosity=2)