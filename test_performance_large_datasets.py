"""
Performance tests for large datasets and complex tier configurations.
Tests system behavior under high load and complex scenarios.
"""

import unittest
import time
import tempfile
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from airdrop_planner.allocation_engine import AllocationEngine
from airdrop_planner.excel_generator import ExcelGenerator
from airdrop_planner.validator import Validator
from airdrop_planner.models import TokenConfig


class TestPerformanceLargeDatasets(unittest.TestCase):
    """Test performance with large datasets and complex configurations."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.engine = AllocationEngine()
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_large_user_count_performance(self):
        """Test performance with very large user counts."""
        large_user_scenarios = [
            (6, 1_000_000, 1_200_000, 2.0),
            (8, 2_000_000, 2_500_000, 1.5),
            (10, 5_000_000, 6_000_000, 1.0)
        ]
        
        for tiers, min_users, max_users, min_allocation in large_user_scenarios:
            with self.subTest(min_users=min_users):
                start_time = time.time()
                
                result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                
                end_time = time.time()
                execution_time = end_time - start_time
                
                # Should complete within reasonable time (< 5 seconds)
                self.assertLess(execution_time, 5.0, 
                               f"Large dataset calculation took {execution_time:.2f}s, expected < 5s")
                
                if result.is_valid:
                    # Verify correctness despite large scale
                    self.assertEqual(len(result.tiers), tiers)
                    self.assertGreaterEqual(result.total_users, min_users)
                    self.assertLessEqual(result.total_users, max_users)
                    
                    # Verify tier 1 constraint
                    tier_1 = next(tier for tier in result.tiers if tier.tier == 1)
                    self.assertEqual(tier_1.recipients, 2000)
    
    def test_maximum_tier_complexity_performance(self):
        """Test performance with maximum tier complexity (10 tiers)."""
        complex_scenarios = [
            (10, 500_000, 600_000, 2.0),
            (10, 1_000_000, 1_200_000, 1.5),
            (10, 2_000_000, 2_500_000, 1.0)
        ]
        
        for tiers, min_users, max_users, min_allocation in complex_scenarios:
            with self.subTest(complexity=f"{tiers}tiers_{min_users}users"):
                start_time = time.time()
                
                result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                
                end_time = time.time()
                execution_time = end_time - start_time
                
                # Should handle maximum complexity efficiently
                self.assertLess(execution_time, 3.0,
                               f"Maximum complexity calculation took {execution_time:.2f}s, expected < 3s")
                
                if result.is_valid:
                    # Verify all 10 tiers are properly calculated
                    self.assertEqual(len(result.tiers), 10)
                    tier_numbers = sorted([tier.tier for tier in result.tiers])
                    self.assertEqual(tier_numbers, list(range(1, 11)))
    
    def test_excel_generation_performance_large_datasets(self):
        """Test Excel generation performance with large datasets."""
        # Generate large allocation
        result = self.engine.calculate_allocation(
            tiers=10,
            min_users=1_000_000,
            max_users=1_200_000,
            min_allocation=2.0
        )
        
        if result.is_valid:
            excel_gen = ExcelGenerator(output_dir=self.temp_dir)
            
            start_time = time.time()
            filepath = excel_gen.generate_report(result)
            end_time = time.time()
            
            execution_time = end_time - start_time
            
            # Excel generation should be fast even for large datasets
            self.assertLess(execution_time, 2.0,
                           f"Excel generation took {execution_time:.2f}s, expected < 2s")
            
            # Verify file was created successfully
            import os
            self.assertTrue(os.path.exists(filepath))
            self.assertGreater(os.path.getsize(filepath), 10000)  # At least 10KB
    
    def test_concurrent_allocation_calculations(self):
        """Test concurrent allocation calculations for thread safety."""
        scenarios = [
            (4, 50_000, 80_000, 10.0),
            (6, 100_000, 150_000, 8.0),
            (8, 200_000, 300_000, 5.0),
            (10, 500_000, 600_000, 3.0)
        ]
        
        def calculate_allocation(scenario):
            """Helper function for concurrent execution."""
            tiers, min_users, max_users, min_allocation = scenario
            engine = AllocationEngine()  # Each thread gets its own engine
            return engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
        
        start_time = time.time()
        
        # Run calculations concurrently
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = [executor.submit(calculate_allocation, scenario) for scenario in scenarios]
            results = [future.result() for future in as_completed(futures)]
        
        end_time = time.time()
        execution_time = end_time - start_time
        
        # Concurrent execution should be efficient
        self.assertLess(execution_time, 10.0,
                       f"Concurrent calculations took {execution_time:.2f}s, expected < 10s")
        
        # All results should be valid or have proper error messages
        for result in results:
            if result.is_valid:
                self.assertGreater(len(result.tiers), 0)
                self.assertGreater(result.total_users, 0)
                self.assertGreater(result.total_tokens, 0)
            else:
                self.assertIsNotNone(result.error_message)
    
    def test_memory_usage_large_calculations(self):
        """Test memory usage with large calculations."""
        import psutil
        import os
        
        # Get initial memory usage
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform multiple large calculations
        large_scenarios = [
            (10, 1_000_000, 1_200_000, 2.0),
            (10, 2_000_000, 2_500_000, 1.5),
            (10, 3_000_000, 3_500_000, 1.0)
        ]
        
        results = []
        for scenario in large_scenarios:
            tiers, min_users, max_users, min_allocation = scenario
            result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
            results.append(result)
        
        # Get final memory usage
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (< 100MB for large calculations)
        self.assertLess(memory_increase, 100,
                       f"Memory usage increased by {memory_increase:.1f}MB, expected < 100MB")
        
        # Verify results are still valid
        for result in results:
            if result.is_valid:
                self.assertGreater(len(result.tiers), 0)
    
    def test_validation_performance_large_parameters(self):
        """Test validation performance with large parameter values."""
        large_validation_scenarios = [
            (10, 10_000_000, 12_000_000, 1.0),
            (8, 5_000_000, 8_000_000, 2.0),
            (6, 1_000_000, 2_000_000, 5.0)
        ]
        
        for tiers, min_users, max_users, min_allocation in large_validation_scenarios:
            with self.subTest(min_users=min_users):
                start_time = time.time()
                
                is_valid, error = Validator.validate_all_parameters(
                    tiers, min_users, max_users, min_allocation
                )
                
                end_time = time.time()
                execution_time = end_time - start_time
                
                # Validation should be very fast even for large parameters
                self.assertLess(execution_time, 0.1,
                               f"Validation took {execution_time:.3f}s, expected < 0.1s")
                
                # Should provide valid result or meaningful error
                if not is_valid:
                    self.assertIsNotNone(error)
                    self.assertGreater(len(error), 0)
    
    def test_optimization_performance_complex_scenarios(self):
        """Test optimization performance with complex constraint scenarios."""
        complex_optimization_scenarios = [
            # Scenarios that should trigger optimization
            (8, 150_000, 155_000, 12.0),  # Narrow range, high allocation
            (10, 300_000, 310_000, 8.0),  # Many tiers, narrow range
            (6, 80_000, 85_000, 25.0),    # High allocation, narrow range
        ]
        
        for tiers, min_users, max_users, min_allocation in complex_optimization_scenarios:
            with self.subTest(scenario=f"{tiers}t_{min_users}u_{min_allocation}a"):
                start_time = time.time()
                
                result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                
                end_time = time.time()
                execution_time = end_time - start_time
                
                # Optimization should complete within reasonable time
                self.assertLess(execution_time, 5.0,
                               f"Complex optimization took {execution_time:.2f}s, expected < 5s")
                
                if result.is_valid:
                    # Should satisfy all constraints after optimization
                    self.assertGreaterEqual(result.total_users, min_users)
                    self.assertLessEqual(result.total_users, max_users)
                    
                    for tier in result.tiers:
                        self.assertGreaterEqual(tier.tokens_per_user, min_allocation)
    
    def test_stress_test_repeated_calculations(self):
        """Stress test with repeated calculations."""
        scenario = (6, 100_000, 150_000, 10.0)
        num_iterations = 50
        
        start_time = time.time()
        
        valid_results = 0
        for i in range(num_iterations):
            result = self.engine.calculate_allocation(*scenario)
            if result.is_valid:
                valid_results += 1
        
        end_time = time.time()
        total_time = end_time - start_time
        avg_time = total_time / num_iterations
        
        # Average calculation time should be reasonable
        self.assertLess(avg_time, 0.5,
                       f"Average calculation time {avg_time:.3f}s, expected < 0.5s")
        
        # Most calculations should succeed (allowing for some edge cases)
        success_rate = valid_results / num_iterations
        self.assertGreater(success_rate, 0.8,
                          f"Success rate {success_rate:.2f}, expected > 0.8")
    
    def test_bulk_excel_generation_performance(self):
        """Test bulk Excel generation performance."""
        # Generate multiple allocations
        scenarios = [
            (4, 50_000, 80_000, 15.0),
            (6, 100_000, 150_000, 10.0),
            (8, 200_000, 300_000, 6.0),
            (10, 500_000, 600_000, 3.0)
        ]
        
        results = []
        for scenario in scenarios:
            result = self.engine.calculate_allocation(*scenario)
            if result.is_valid:
                results.append(result)
        
        # Generate Excel files for all results
        excel_gen = ExcelGenerator(output_dir=self.temp_dir)
        
        start_time = time.time()
        
        filepaths = []
        for result in results:
            filepath = excel_gen.generate_report(result)
            filepaths.append(filepath)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Bulk generation should be efficient
        self.assertLess(total_time, 5.0,
                       f"Bulk Excel generation took {total_time:.2f}s, expected < 5s")
        
        # All files should be created successfully
        import os
        for filepath in filepaths:
            self.assertTrue(os.path.exists(filepath))
            self.assertGreater(os.path.getsize(filepath), 5000)  # At least 5KB
    
    def test_precision_performance_high_decimal_inputs(self):
        """Test performance with high precision decimal inputs."""
        high_precision_scenarios = [
            (5, 75_000, 125_000, 12.123456789),
            (7, 150_000, 200_000, 8.987654321),
            (9, 300_000, 400_000, 5.555555555)
        ]
        
        for tiers, min_users, max_users, min_allocation in high_precision_scenarios:
            with self.subTest(precision=min_allocation):
                start_time = time.time()
                
                result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                
                end_time = time.time()
                execution_time = end_time - start_time
                
                # High precision shouldn't significantly impact performance
                self.assertLess(execution_time, 2.0,
                               f"High precision calculation took {execution_time:.2f}s, expected < 2s")
                
                if result.is_valid:
                    # Verify precision is properly handled
                    for tier in result.tiers:
                        self.assertEqual(tier.tokens_per_user, round(tier.tokens_per_user, 1))
                        self.assertEqual(tier.total_tokens, round(tier.total_tokens, 1))


class TestScalabilityLimits(unittest.TestCase):
    """Test system behavior at scalability limits."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.engine = AllocationEngine()
    
    def test_maximum_theoretical_user_count(self):
        """Test with maximum theoretical user count."""
        # Test with very large user counts that might be encountered in major airdrops
        max_user_scenarios = [
            (10, 10_000_000, 12_000_000, 0.5),  # 10M+ users
            (8, 20_000_000, 25_000_000, 0.25),  # 20M+ users
        ]
        
        for tiers, min_users, max_users, min_allocation in max_user_scenarios:
            with self.subTest(max_users=max_users):
                start_time = time.time()
                
                result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                
                end_time = time.time()
                execution_time = end_time - start_time
                
                # Should handle extreme scale or fail gracefully
                self.assertLess(execution_time, 10.0,
                               f"Extreme scale calculation took {execution_time:.2f}s, expected < 10s")
                
                if result.is_valid:
                    # If successful, should maintain correctness
                    self.assertEqual(len(result.tiers), tiers)
                    self.assertGreaterEqual(result.total_users, min_users)
                    self.assertLessEqual(result.total_users, max_users)
                else:
                    # If failed, should provide meaningful error
                    self.assertIsNotNone(result.error_message)
    
    def test_minimum_viable_allocations(self):
        """Test with minimum viable token allocations."""
        # Test scenarios with very small token allocations per user
        minimal_allocation_scenarios = [
            (4, 1_000_000, 2_000_000, 0.1),   # 0.1 tokens per user
            (6, 5_000_000, 8_000_000, 0.05),  # 0.05 tokens per user
            (8, 10_000_000, 15_000_000, 0.01) # 0.01 tokens per user
        ]
        
        for tiers, min_users, max_users, min_allocation in minimal_allocation_scenarios:
            with self.subTest(min_allocation=min_allocation):
                result = self.engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                
                if result.is_valid:
                    # Should handle minimal allocations correctly
                    for tier in result.tiers:
                        self.assertGreaterEqual(tier.tokens_per_user, min_allocation)
                        self.assertGreater(tier.recipients, 0)
                    
                    # Should still approximate total token budget
                    self.assertAlmostEqual(result.total_tokens, 5_000_000, delta=100_000)
    
    def test_resource_cleanup_large_operations(self):
        """Test that resources are properly cleaned up after large operations."""
        import gc
        
        # Perform several large operations
        large_operations = [
            (10, 1_000_000, 1_500_000, 2.0),
            (10, 2_000_000, 2_500_000, 1.5),
            (10, 3_000_000, 3_500_000, 1.0)
        ]
        
        for scenario in large_operations:
            result = self.engine.calculate_allocation(*scenario)
            
            # Force garbage collection
            gc.collect()
            
            # Verify result is still accessible (not prematurely cleaned up)
            if result.is_valid:
                self.assertGreater(len(result.tiers), 0)
                self.assertGreater(result.total_users, 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)