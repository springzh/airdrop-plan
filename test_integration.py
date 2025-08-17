"""
Integration tests for the complete airdrop allocation workflow.
Tests end-to-end scenarios from CLI to Excel generation.
"""

import os
import tempfile
import unittest
from unittest.mock import patch, MagicMock
import shutil
from io import StringIO

from airdrop_planner.cli import main, parse_arguments, validate_parameters, display_summary
from airdrop_planner.allocation_engine import AllocationEngine
from airdrop_planner.excel_generator import ExcelGenerator
from airdrop_planner.validator import Validator
from airdrop_planner.models import TokenConfig, AllocationResult, TierAllocation


class TestIntegrationWorkflow(unittest.TestCase):
    """Integration tests for complete workflow scenarios."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()
        
    def tearDown(self):
        """Clean up test fixtures."""
        os.chdir(self.original_cwd)
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_end_to_end_minimum_configuration(self):
        """Test complete workflow with minimum configuration (4 tiers)."""
        test_args = [
            'test_program',
            '--tiers', '4',
            '--min-users', '50000',
            '--max-users', '80000',
            '--min-allocation', '10.0'
        ]
        
        with patch('sys.argv', test_args):
            with patch('airdrop_planner.cli.ExcelGenerator') as mock_excel_gen:
                # Mock Excel generator to avoid file system operations
                mock_instance = MagicMock()
                mock_instance.generate_report.return_value = "test_output.xlsx"
                mock_excel_gen.return_value = mock_instance
                
                # Capture output
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    main()
                
                output = captured_output.getvalue()
                
                # Verify successful execution
                self.assertIn("Parameters validated successfully", output)
                self.assertIn("Allocation calculated successfully", output)
                self.assertIn("Excel report generated successfully", output)
                self.assertIn("AIRDROP ALLOCATION PLAN GENERATED SUCCESSFULLY", output)
                
                # Verify Excel generator was called
                mock_instance.generate_report.assert_called_once()
    
    def test_end_to_end_maximum_configuration(self):
        """Test complete workflow with maximum configuration (10 tiers)."""
        test_args = [
            'test_program',
            '--tiers', '10',
            '--min-users', '100000',
            '--max-users', '150000',
            '--min-allocation', '5.0'
        ]
        
        with patch('sys.argv', test_args):
            with patch('airdrop_planner.cli.ExcelGenerator') as mock_excel_gen:
                mock_instance = MagicMock()
                mock_instance.generate_report.return_value = "test_output_10_tiers.xlsx"
                mock_excel_gen.return_value = mock_instance
                
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    main()
                
                output = captured_output.getvalue()
                
                # Verify successful execution
                self.assertIn("Parameters validated successfully", output)
                self.assertIn("Allocation calculated successfully", output)
                self.assertIn("Excel report generated successfully", output)
                self.assertIn("Number of Tiers: 10", output)
    
    def test_end_to_end_with_real_excel_generation(self):
        """Test complete workflow with actual Excel file generation."""
        # Use temporary directory for Excel output
        excel_generator = ExcelGenerator(output_dir=self.temp_dir)
        
        # Create allocation engine and calculate allocation
        engine = AllocationEngine()
        result = engine.calculate_allocation(
            tiers=5,
            min_users=60000,
            max_users=90000,
            min_allocation=8.0
        )
        
        # Verify allocation is valid
        self.assertTrue(result.is_valid, f"Allocation failed: {result.error_message}")
        
        # Generate Excel report
        filepath = excel_generator.generate_report(result)
        
        # Verify file was created
        self.assertTrue(os.path.exists(filepath))
        self.assertTrue(filepath.endswith('.xlsx'))
        
        # Verify file has content (size > 0)
        self.assertGreater(os.path.getsize(filepath), 1000)  # Should be at least 1KB
    
    def test_component_integration_validation_to_allocation(self):
        """Test integration between validation and allocation components."""
        # Test valid parameters
        is_valid, error = Validator.validate_all_parameters(6, 70000, 100000, 12.0)
        self.assertTrue(is_valid)
        
        # Use validated parameters in allocation engine
        engine = AllocationEngine()
        result = engine.calculate_allocation(6, 70000, 100000, 12.0)
        
        self.assertTrue(result.is_valid)
        self.assertEqual(len(result.tiers), 6)
        self.assertGreaterEqual(result.total_users, 70000)
        self.assertLessEqual(result.total_users, 100000)
        
        # Verify all tiers meet minimum allocation
        for tier in result.tiers:
            self.assertGreaterEqual(tier.tokens_per_user, 12.0)
    
    def test_component_integration_allocation_to_excel(self):
        """Test integration between allocation engine and Excel generator."""
        # Generate allocation
        engine = AllocationEngine()
        result = engine.calculate_allocation(4, 50000, 80000, 15.0)
        
        self.assertTrue(result.is_valid)
        
        # Generate Excel report
        excel_gen = ExcelGenerator(output_dir=self.temp_dir)
        filepath = excel_gen.generate_report(result)
        
        # Verify integration worked
        self.assertTrue(os.path.exists(filepath))
        
        # Load and verify Excel content matches allocation
        from openpyxl import load_workbook
        wb = load_workbook(filepath)
        ws = wb.active
        
        # Check that number of data rows matches number of tiers
        data_rows = 0
        for row in range(2, ws.max_row + 1):  # Skip header row
            if ws.cell(row=row, column=1).value and ws.cell(row=row, column=1).value != "TOTAL":
                data_rows += 1
        
        self.assertEqual(data_rows, len(result.tiers))
        
        # Verify tier 1 data matches
        tier_1 = next(tier for tier in result.tiers if tier.tier == 1)
        self.assertEqual(ws.cell(row=2, column=1).value, 1)  # Tier number
        self.assertEqual(ws.cell(row=2, column=3).value, tier_1.recipients)  # Recipients
        self.assertEqual(ws.cell(row=2, column=4).value, tier_1.tokens_per_user)  # Tokens per user
    
    def test_error_propagation_invalid_parameters(self):
        """Test that errors propagate correctly through the system."""
        test_args = [
            'test_program',
            '--tiers', '3',  # Invalid: too low
            '--min-users', '50000',
            '--max-users', '80000',
            '--min-allocation', '10.0'
        ]
        
        with patch('sys.argv', test_args):
            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                with self.assertRaises(SystemExit) as cm:
                    main()
            
            # Verify exit code indicates error
            self.assertEqual(cm.exception.code, 1)
            
            output = captured_output.getvalue()
            self.assertIn("Parameter validation failed", output)
            self.assertIn("Tier validation failed", output)
    
    def test_error_propagation_impossible_constraints(self):
        """Test error propagation for impossible constraint scenarios."""
        test_args = [
            'test_program',
            '--tiers', '10',
            '--min-users', '200000',
            '--max-users', '250000',
            '--min-allocation', '50.0'  # Impossible with these parameters
        ]
        
        with patch('sys.argv', test_args):
            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                with self.assertRaises(SystemExit) as cm:
                    main()
            
            self.assertEqual(cm.exception.code, 1)
            
            output = captured_output.getvalue()
            # The error could be caught at validation or allocation stage
            self.assertTrue(
                "Parameter validation failed" in output or "Allocation calculation failed" in output
            )
            # Check for error indicators
            self.assertTrue(
                "impossible" in output.lower() or 
                "cannot be satisfied" in output.lower() or
                "cannot satisfy" in output.lower()
            )
    
    def test_error_propagation_excel_generation_failure(self):
        """Test error propagation when Excel generation fails."""
        test_args = [
            'test_program',
            '--tiers', '5',
            '--min-users', '60000',
            '--max-users', '90000',
            '--min-allocation', '8.0'
        ]
        
        with patch('sys.argv', test_args):
            with patch('airdrop_planner.cli.ExcelGenerator') as mock_excel_gen:
                # Mock Excel generator to raise exception
                mock_instance = MagicMock()
                mock_instance.generate_report.side_effect = PermissionError("Access denied")
                mock_excel_gen.return_value = mock_instance
                
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    with self.assertRaises(SystemExit) as cm:
                        main()
                
                self.assertEqual(cm.exception.code, 1)
                
                output = captured_output.getvalue()
                self.assertIn("Excel generation failed", output)
                self.assertIn("Permission denied", output)
    
    def test_constraint_optimization_integration(self):
        """Test integration of constraint validation and optimization."""
        # Create a scenario that should trigger optimization
        engine = AllocationEngine()
        result = engine.calculate_allocation(
            tiers=8,
            min_users=120000,
            max_users=150000,
            min_allocation=6.0
        )
        
        # Should succeed after optimization
        self.assertTrue(result.is_valid, f"Optimization failed: {result.error_message}")
        
        # Verify constraints are satisfied
        self.assertGreaterEqual(result.total_users, 120000)
        self.assertLessEqual(result.total_users, 150000)
        
        # Verify minimum allocation constraint
        for tier in result.tiers:
            self.assertGreaterEqual(tier.tokens_per_user, 6.0)
        
        # Verify tier 1 constraint
        tier_1 = next(tier for tier in result.tiers if tier.tier == 1)
        self.assertEqual(tier_1.recipients, 2000)
    
    def test_logging_integration(self):
        """Test that logging works correctly throughout the system."""
        import logging
        
        # Set up a test log handler
        log_capture = []
        
        class TestLogHandler(logging.Handler):
            def emit(self, record):
                log_capture.append(self.format(record))
        
        # Add test handler to root logger
        test_handler = TestLogHandler()
        test_handler.setLevel(logging.INFO)
        logging.getLogger().addHandler(test_handler)
        logging.getLogger().setLevel(logging.INFO)
        
        try:
            # Run a simple allocation
            engine = AllocationEngine()
            result = engine.calculate_allocation(4, 50000, 80000, 10.0)
            
            # Generate Excel report
            excel_gen = ExcelGenerator(output_dir=self.temp_dir)
            if result.is_valid:
                excel_gen.generate_report(result)
            
            # Verify logging occurred
            log_messages = ' '.join(log_capture)
            self.assertIn("Starting allocation calculation", log_messages)
            
            if result.is_valid:
                self.assertIn("Allocation calculation successful", log_messages)
                self.assertIn("Excel report saved successfully", log_messages)
        
        finally:
            # Clean up handler
            logging.getLogger().removeHandler(test_handler)
    
    def test_boundary_conditions_integration(self):
        """Test integration with boundary condition scenarios."""
        boundary_scenarios = [
            # (tiers, min_users, max_users, min_allocation, should_succeed)
            (4, 10000, 20000, 5.0, True),    # Minimum viable configuration
            (10, 150000, 200000, 3.0, True), # Maximum tiers with large user base
            (6, 2000, 2000, 100.0, False),   # Impossible: too few users for 6 tiers
            (4, 100000, 50000, 10.0, False), # Impossible: min > max users
        ]
        
        for tiers, min_users, max_users, min_allocation, should_succeed in boundary_scenarios:
            with self.subTest(tiers=tiers, min_users=min_users, max_users=max_users):
                engine = AllocationEngine()
                result = engine.calculate_allocation(tiers, min_users, max_users, min_allocation)
                
                if should_succeed:
                    self.assertTrue(result.is_valid, 
                                  f"Expected success but got error: {result.error_message}")
                    
                    # If successful, verify Excel generation also works
                    excel_gen = ExcelGenerator(output_dir=self.temp_dir)
                    filepath = excel_gen.generate_report(result)
                    self.assertTrue(os.path.exists(filepath))
                else:
                    self.assertFalse(result.is_valid, 
                                   "Expected failure but allocation succeeded")
    
    def test_data_consistency_across_components(self):
        """Test that data remains consistent across all components."""
        # Generate allocation
        engine = AllocationEngine()
        result = engine.calculate_allocation(6, 80000, 120000, 7.0)
        
        self.assertTrue(result.is_valid)
        
        # Verify internal consistency
        calculated_total_users = sum(tier.recipients for tier in result.tiers)
        calculated_total_tokens = sum(tier.total_tokens for tier in result.tiers)
        
        self.assertEqual(result.total_users, calculated_total_users)
        self.assertAlmostEqual(result.total_tokens, calculated_total_tokens, places=1)
        
        # Verify each tier's internal consistency
        for tier in result.tiers:
            expected_total = round(tier.tokens_per_user * tier.recipients, 1)
            self.assertAlmostEqual(tier.total_tokens, expected_total, places=1)
            
            expected_percent = round((tier.total_tokens / 1_000_000_000) * 100, 4)
            self.assertAlmostEqual(tier.percent_of_supply, expected_percent, places=4)
            
            expected_value = round(tier.tokens_per_user * 1.0, 2)  # $1.00 token price
            self.assertAlmostEqual(tier.est_value_per_user, expected_value, places=2)
        
        # Generate Excel and verify data consistency
        excel_gen = ExcelGenerator(output_dir=self.temp_dir)
        filepath = excel_gen.generate_report(result)
        
        # Load Excel and verify data matches
        from openpyxl import load_workbook
        wb = load_workbook(filepath)
        ws = wb.active
        
        for i, tier in enumerate(result.tiers, 2):  # Start from row 2 (after header)
            self.assertEqual(ws.cell(row=i, column=1).value, tier.tier)
            self.assertEqual(ws.cell(row=i, column=3).value, tier.recipients)
            self.assertEqual(ws.cell(row=i, column=4).value, tier.tokens_per_user)
            self.assertEqual(ws.cell(row=i, column=5).value, tier.total_tokens)
            self.assertEqual(ws.cell(row=i, column=6).value, tier.percent_of_supply)
            self.assertEqual(ws.cell(row=i, column=7).value, tier.est_value_per_user)


class TestErrorHandlingIntegration(unittest.TestCase):
    """Integration tests focused on error handling scenarios."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_graceful_degradation_file_system_errors(self):
        """Test graceful handling of file system errors."""
        # Create allocation
        engine = AllocationEngine()
        result = engine.calculate_allocation(4, 50000, 80000, 10.0)
        self.assertTrue(result.is_valid)
        
        # Try to generate Excel in non-existent directory with no permissions
        invalid_dir = "/root/nonexistent/directory"  # Should fail on most systems
        
        with self.assertRaises(OSError):
            excel_gen = ExcelGenerator(output_dir=invalid_dir)
    
    def test_recovery_from_optimization_failures(self):
        """Test system behavior when optimization cannot resolve constraints."""
        engine = AllocationEngine()
        
        # Create truly impossible scenario
        result = engine.calculate_allocation(
            tiers=10,
            min_users=500000,  # Very high
            max_users=600000,  # Very high  
            min_allocation=100.0  # High minimum with high user count
        )
        
        # Should fail gracefully with informative error
        self.assertFalse(result.is_valid)
        self.assertIsNotNone(result.error_message)
        self.assertTrue(len(result.error_message) > 0)
        
        # Error message should be helpful
        error_lower = result.error_message.lower()
        self.assertTrue(
            any(keyword in error_lower for keyword in 
                ['impossible', 'cannot', 'try', 'reduce', 'increase'])
        )
    
    def test_component_isolation_on_failure(self):
        """Test that component failures don't cascade inappropriately."""
        # Test that Excel generation failure doesn't affect allocation
        engine = AllocationEngine()
        result = engine.calculate_allocation(5, 60000, 90000, 8.0)
        
        self.assertTrue(result.is_valid)
        
        # Even if Excel generation fails, allocation result should remain valid
        with self.assertRaises(OSError):
            excel_gen = ExcelGenerator(output_dir="/invalid/path")
        
        # Allocation result should still be valid
        self.assertTrue(result.is_valid)
        self.assertEqual(len(result.tiers), 5)


if __name__ == '__main__':
    unittest.main(verbosity=2)