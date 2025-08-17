"""
Unit tests for the CLI module.
"""

import unittest
from unittest.mock import patch, MagicMock
import argparse
import sys
from io import StringIO

from airdrop_planner.cli import parse_arguments, validate_parameters, display_summary, main
from airdrop_planner.models import TierAllocation, AllocationResult


class TestCLI(unittest.TestCase):
    """Test cases for CLI functionality."""
    
    def test_parse_arguments_valid(self):
        """Test parsing valid command-line arguments."""
        test_args = [
            "--tiers", "6",
            "--min-users", "50000", 
            "--max-users", "80000",
            "--min-allocation", "100.5"
        ]
        
        with patch('sys.argv', ['test'] + test_args):
            args = parse_arguments()
            
            self.assertEqual(args.tiers, 6)
            self.assertEqual(args.min_users, 50000)
            self.assertEqual(args.max_users, 80000)
            self.assertEqual(args.min_allocation, 100.5)
    
    def test_parse_arguments_missing_required(self):
        """Test parsing with missing required arguments."""
        test_args = ["--tiers", "6"]  # Missing other required args
        
        with patch('sys.argv', ['test'] + test_args):
            with self.assertRaises(SystemExit):
                parse_arguments()
    
    def test_parse_arguments_invalid_types(self):
        """Test parsing with invalid argument types."""
        test_args = [
            "--tiers", "invalid",
            "--min-users", "50000",
            "--max-users", "80000", 
            "--min-allocation", "100"
        ]
        
        with patch('sys.argv', ['test'] + test_args):
            with self.assertRaises(SystemExit):
                parse_arguments()
    
    def test_validate_parameters_valid(self):
        """Test parameter validation with valid parameters."""
        args = argparse.Namespace(
            tiers=6,
            min_users=30000,
            max_users=50000,
            min_allocation=50.0
        )
        
        is_valid, error_message = validate_parameters(args)
        self.assertTrue(is_valid)
        self.assertEqual(error_message, "")
    
    def test_validate_parameters_invalid_tiers(self):
        """Test parameter validation with invalid tier count."""
        args = argparse.Namespace(
            tiers=3,  # Too low
            min_users=50000,
            max_users=80000,
            min_allocation=100.0
        )
        
        is_valid, error_message = validate_parameters(args)
        self.assertFalse(is_valid)
        self.assertIn("Tier validation failed", error_message)
    
    def test_validate_parameters_invalid_user_range(self):
        """Test parameter validation with invalid user range."""
        args = argparse.Namespace(
            tiers=6,
            min_users=80000,  # Greater than max
            max_users=50000,
            min_allocation=100.0
        )
        
        is_valid, error_message = validate_parameters(args)
        self.assertFalse(is_valid)
        self.assertIn("User range validation failed", error_message)
    
    def test_validate_parameters_invalid_min_allocation(self):
        """Test parameter validation with invalid minimum allocation."""
        args = argparse.Namespace(
            tiers=6,
            min_users=50000,
            max_users=80000,
            min_allocation=-100.0  # Negative
        )
        
        is_valid, error_message = validate_parameters(args)
        self.assertFalse(is_valid)
        self.assertIn("Minimum allocation validation failed", error_message)
    
    def test_validate_parameters_exception_handling(self):
        """Test parameter validation exception handling."""
        # Create args with invalid attribute to trigger exception
        args = MagicMock()
        args.tiers = None  # This will cause an exception in validation
        
        is_valid, error_message = validate_parameters(args)
        self.assertFalse(is_valid)
        # The validator actually handles this gracefully, so check for the actual error
        self.assertIn("Tier validation failed", error_message)
    
    def test_display_summary(self):
        """Test display summary functionality."""
        # Create mock allocation result
        tier_allocations = [
            TierAllocation(
                tier=1,
                user_category="Tier 1 - Highest Value Users",
                recipients=2000,
                tokens_per_user=1000.0,
                total_tokens=2000000.0,
                percent_of_supply=0.2000,
                est_value_per_user=1000.00,
                selection_criteria="Top contributors"
            ),
            TierAllocation(
                tier=2,
                user_category="Tier 2 - High Value Users",
                recipients=5000,
                tokens_per_user=600.0,
                total_tokens=3000000.0,
                percent_of_supply=0.3000,
                est_value_per_user=600.00,
                selection_criteria="Active users"
            )
        ]
        
        allocation_result = AllocationResult(
            tiers=tier_allocations,
            total_users=7000,
            total_tokens=5000000.0,
            is_valid=True
        )
        
        # Capture stdout
        captured_output = StringIO()
        with patch('sys.stdout', captured_output):
            display_summary(allocation_result, "test_output.xlsx")
        
        output = captured_output.getvalue()
        
        # Verify key information is displayed
        self.assertIn("AIRDROP ALLOCATION PLAN GENERATED SUCCESSFULLY", output)
        self.assertIn("Total Users: 7,000", output)
        self.assertIn("Total Tokens: 5,000,000.0 ABC", output)
        self.assertIn("Number of Tiers: 2", output)
        self.assertIn("Tier 1", output)
        self.assertIn("Tier 2", output)
        self.assertIn("test_output.xlsx", output)
    
    @patch('airdrop_planner.cli.ExcelGenerator')
    @patch('airdrop_planner.cli.AllocationEngine')
    @patch('airdrop_planner.cli.TokenConfig')
    @patch('airdrop_planner.cli.validate_parameters')
    @patch('sys.argv', ['test', '--tiers', '6', '--min-users', '30000', '--max-users', '50000', '--min-allocation', '50'])
    def test_main_success(self, mock_validate, mock_token_config, mock_allocation_engine, mock_excel_generator):
        """Test successful main execution."""
        # Mock successful validation
        mock_validate.return_value = (True, "")
        
        # Mock successful allocation result
        mock_tier = TierAllocation(
            tier=1,
            user_category="Tier 1 - Highest Value Users",
            recipients=2000,
            tokens_per_user=1000.0,
            total_tokens=2000000.0,
            percent_of_supply=0.2000,
            est_value_per_user=1000.00,
            selection_criteria="Top contributors"
        )
        
        mock_result = AllocationResult(
            tiers=[mock_tier],
            total_users=2000,
            total_tokens=2000000.0,
            is_valid=True
        )
        
        # Configure mocks
        mock_engine_instance = MagicMock()
        mock_engine_instance.calculate_allocation.return_value = mock_result
        mock_allocation_engine.return_value = mock_engine_instance
        
        mock_generator_instance = MagicMock()
        mock_generator_instance.generate_report.return_value = "test_output.xlsx"
        mock_excel_generator.return_value = mock_generator_instance
        
        # Capture stdout
        captured_output = StringIO()
        with patch('sys.stdout', captured_output):
            main()
        
        output = captured_output.getvalue()
        
        # Verify successful execution messages
        self.assertIn("Parameters validated successfully", output)
        self.assertIn("Allocation calculated successfully", output)
        self.assertIn("Excel report generated successfully", output)
        self.assertIn("AIRDROP ALLOCATION PLAN GENERATED SUCCESSFULLY", output)
    
    @patch('sys.argv', ['test', '--tiers', '3', '--min-users', '50000', '--max-users', '80000', '--min-allocation', '100'])
    def test_main_parameter_validation_failure(self):
        """Test main execution with parameter validation failure."""
        captured_output = StringIO()
        
        with patch('sys.stdout', captured_output):
            with self.assertRaises(SystemExit) as cm:
                main()
        
        # Verify exit code is 1 (error)
        self.assertEqual(cm.exception.code, 1)
        
        output = captured_output.getvalue()
        self.assertIn("Parameter validation failed", output)
    
    @patch('airdrop_planner.cli.AllocationEngine')
    @patch('airdrop_planner.cli.TokenConfig')
    @patch('airdrop_planner.cli.validate_parameters')
    @patch('sys.argv', ['test', '--tiers', '6', '--min-users', '30000', '--max-users', '50000', '--min-allocation', '50'])
    def test_main_allocation_failure(self, mock_validate, mock_token_config, mock_allocation_engine):
        """Test main execution with allocation calculation failure."""
        # Mock successful validation
        mock_validate.return_value = (True, "")
        
        # Mock failed allocation result
        mock_result = AllocationResult(
            tiers=[],
            total_users=0,
            total_tokens=0,
            is_valid=False,
            error_message="Cannot satisfy constraints"
        )
        
        mock_engine_instance = MagicMock()
        mock_engine_instance.calculate_allocation.return_value = mock_result
        mock_allocation_engine.return_value = mock_engine_instance
        
        captured_output = StringIO()
        
        with patch('sys.stdout', captured_output):
            with self.assertRaises(SystemExit) as cm:
                main()
        
        # Verify exit code is 1 (error)
        self.assertEqual(cm.exception.code, 1)
        
        output = captured_output.getvalue()
        self.assertIn("Allocation calculation failed", output)
        self.assertIn("Cannot satisfy constraints", output)
    
    @patch('airdrop_planner.cli.ExcelGenerator')
    @patch('airdrop_planner.cli.AllocationEngine')
    @patch('airdrop_planner.cli.TokenConfig')
    @patch('airdrop_planner.cli.validate_parameters')
    @patch('sys.argv', ['test', '--tiers', '6', '--min-users', '30000', '--max-users', '50000', '--min-allocation', '50'])
    def test_main_excel_generation_failure(self, mock_validate, mock_token_config, mock_allocation_engine, mock_excel_generator):
        """Test main execution with Excel generation failure."""
        # Mock successful validation
        mock_validate.return_value = (True, "")
        
        # Mock successful allocation result
        mock_tier = TierAllocation(
            tier=1,
            user_category="Tier 1 - Highest Value Users",
            recipients=2000,
            tokens_per_user=1000.0,
            total_tokens=2000000.0,
            percent_of_supply=0.2000,
            est_value_per_user=1000.00,
            selection_criteria="Top contributors"
        )
        
        mock_result = AllocationResult(
            tiers=[mock_tier],
            total_users=2000,
            total_tokens=2000000.0,
            is_valid=True
        )
        
        # Configure mocks
        mock_engine_instance = MagicMock()
        mock_engine_instance.calculate_allocation.return_value = mock_result
        mock_allocation_engine.return_value = mock_engine_instance
        
        # Mock Excel generation failure
        mock_generator_instance = MagicMock()
        mock_generator_instance.generate_report.side_effect = Exception("Excel generation failed")
        mock_excel_generator.return_value = mock_generator_instance
        
        captured_output = StringIO()
        
        with patch('sys.stdout', captured_output):
            with self.assertRaises(SystemExit) as cm:
                main()
        
        # Verify exit code is 1 (error)
        self.assertEqual(cm.exception.code, 1)
        
        output = captured_output.getvalue()
        self.assertIn("Excel generation failed", output)
    
    @patch('sys.argv', ['test', '--tiers', '6', '--min-users', '50000', '--max-users', '80000', '--min-allocation', '100'])
    def test_main_keyboard_interrupt(self):
        """Test main execution with keyboard interrupt."""
        captured_output = StringIO()
        
        with patch('airdrop_planner.cli.parse_arguments', side_effect=KeyboardInterrupt):
            with patch('sys.stdout', captured_output):
                with self.assertRaises(SystemExit) as cm:
                    main()
        
        # Verify exit code is 1 (error)
        self.assertEqual(cm.exception.code, 1)
        
        output = captured_output.getvalue()
        self.assertIn("Operation cancelled by user", output)
    
    @patch('sys.argv', ['test', '--tiers', '6', '--min-users', '50000', '--max-users', '80000', '--min-allocation', '100'])
    def test_main_unexpected_error(self):
        """Test main execution with unexpected error."""
        captured_output = StringIO()
        
        with patch('airdrop_planner.cli.parse_arguments', side_effect=Exception("Unexpected error")):
            with patch('sys.stdout', captured_output):
                with self.assertRaises(SystemExit) as cm:
                    main()
        
        # Verify exit code is 1 (error)
        self.assertEqual(cm.exception.code, 1)
        
        output = captured_output.getvalue()
        self.assertIn("Unexpected error", output)


if __name__ == '__main__':
    unittest.main()