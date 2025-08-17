"""
Unit tests for the Excel generator module.
"""

import os
import tempfile
import unittest
from datetime import datetime
from unittest.mock import patch, MagicMock

import pandas as pd
from openpyxl import load_workbook

from airdrop_planner.excel_generator import ExcelGenerator
from airdrop_planner.models import TierAllocation, AllocationResult


class TestExcelGenerator(unittest.TestCase):
    """Test cases for ExcelGenerator class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create temporary directory for test outputs
        self.temp_dir = tempfile.mkdtemp()
        self.generator = ExcelGenerator(output_dir=self.temp_dir)
        
        # Create sample allocation data
        self.sample_tiers = [
            TierAllocation(
                tier=1,
                user_category="Tier 1 - Premium Users",
                recipients=2000,
                tokens_per_user=1500.0,
                total_tokens=3000000.0,
                percent_of_supply=0.3000,
                est_value_per_user=1500.00,
                selection_criteria="Top value users with highest engagement"
            ),
            TierAllocation(
                tier=2,
                user_category="Tier 2 - High Value Users",
                recipients=5000,
                tokens_per_user=400.0,
                total_tokens=2000000.0,
                percent_of_supply=0.2000,
                est_value_per_user=400.00,
                selection_criteria="High transaction volume users"
            )
        ]
        
        self.sample_allocation = AllocationResult(
            tiers=self.sample_tiers,
            total_users=7000,
            total_tokens=5000000.0,
            is_valid=True
        )
    
    def tearDown(self):
        """Clean up test fixtures."""
        # Clean up temporary files
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_init_creates_output_directory(self):
        """Test that initialization creates output directory."""
        new_temp_dir = os.path.join(self.temp_dir, "new_output")
        generator = ExcelGenerator(output_dir=new_temp_dir)
        self.assertTrue(os.path.exists(new_temp_dir))
    
    def test_generate_timestamp_format(self):
        """Test timestamp generation format."""
        timestamp = self.generator._generate_timestamp()
        # Should be in format YYYYMMDD_HHMMSS
        self.assertEqual(len(timestamp), 15)  # 8 + 1 + 6
        self.assertIn("_", timestamp)
        
        # Verify it's a valid datetime format
        datetime.strptime(timestamp, "%Y%m%d_%H%M%S")
    
    def test_format_currency(self):
        """Test currency formatting."""
        self.assertEqual(self.generator._format_currency(1500.0), "$1500.00")
        self.assertEqual(self.generator._format_currency(1500.123), "$1500.12")
        self.assertEqual(self.generator._format_currency(0), "$0.00")
    
    def test_format_percentage(self):
        """Test percentage formatting."""
        self.assertEqual(self.generator._format_percentage(0.3000), "0.3000%")
        self.assertEqual(self.generator._format_percentage(0.12345), "0.1235%")
    
    def test_generate_report_invalid_allocation(self):
        """Test that invalid allocation raises ValueError."""
        invalid_allocation = AllocationResult(
            tiers=[],
            total_users=0,
            total_tokens=0.0,
            is_valid=False,
            error_message="Test error"
        )
        
        with self.assertRaises(ValueError) as context:
            self.generator.generate_report(invalid_allocation)
        
        self.assertIn("Test error", str(context.exception))
    
    @patch('airdrop_planner.excel_generator.datetime')
    def test_generate_report_creates_file(self, mock_datetime):
        """Test that generate_report creates Excel file with correct name."""
        # Mock datetime to return predictable timestamp
        mock_datetime.now.return_value.strftime.return_value = "20240115_143000"
        
        filepath = self.generator.generate_report(self.sample_allocation)
        
        expected_filename = "airdrop_plan_20240115_143000.xlsx"
        expected_filepath = os.path.join(self.temp_dir, expected_filename)
        
        self.assertEqual(filepath, expected_filepath)
        self.assertTrue(os.path.exists(filepath))
    
    def test_generate_report_excel_content(self):
        """Test that generated Excel file contains correct content."""
        filepath = self.generator.generate_report(self.sample_allocation)
        
        # Load the generated Excel file
        wb = load_workbook(filepath)
        ws = wb.active
        
        # Check worksheet title
        self.assertEqual(ws.title, "Airdrop Allocation Plan")
        
        # Check headers
        expected_headers = [
            "Tier", "User Category", "Recipients", "Tokens per User",
            "Total Tokens", "% of Supply", "Est. Value per User", "Selection Criteria"
        ]
        
        for col, expected_header in enumerate(expected_headers, 1):
            self.assertEqual(ws.cell(row=1, column=col).value, expected_header)
        
        # Check first tier data
        self.assertEqual(ws.cell(row=2, column=1).value, 1)  # Tier
        self.assertEqual(ws.cell(row=2, column=2).value, "Tier 1 - Premium Users")  # User Category
        self.assertEqual(ws.cell(row=2, column=3).value, 2000)  # Recipients
        self.assertEqual(ws.cell(row=2, column=4).value, 1500.0)  # Tokens per User
        self.assertEqual(ws.cell(row=2, column=5).value, 3000000.0)  # Total Tokens
        self.assertEqual(ws.cell(row=2, column=6).value, 0.3000)  # % of Supply
        self.assertEqual(ws.cell(row=2, column=7).value, 1500.00)  # Est. Value per User
        
        # Check second tier data
        self.assertEqual(ws.cell(row=3, column=1).value, 2)  # Tier
        self.assertEqual(ws.cell(row=3, column=3).value, 5000)  # Recipients
        
        # Check summary row (should be at row 5: 2 data rows + 1 empty row + 1 summary)
        summary_row = 5
        self.assertEqual(ws.cell(row=summary_row, column=1).value, "TOTAL")
        self.assertEqual(ws.cell(row=summary_row, column=3).value, 7000)  # Total users
        self.assertEqual(ws.cell(row=summary_row, column=5).value, 5000000.0)  # Total tokens
    
    def test_generate_report_with_single_tier(self):
        """Test Excel generation with single tier."""
        single_tier = [
            TierAllocation(
                tier=1,
                user_category="Tier 1 - All Users",
                recipients=10000,
                tokens_per_user=500.0,
                total_tokens=5000000.0,
                percent_of_supply=0.5000,
                est_value_per_user=500.00,
                selection_criteria="All eligible users"
            )
        ]
        
        single_tier_allocation = AllocationResult(
            tiers=single_tier,
            total_users=10000,
            total_tokens=5000000.0,
            is_valid=True
        )
        
        filepath = self.generator.generate_report(single_tier_allocation)
        self.assertTrue(os.path.exists(filepath))
        
        # Verify content
        wb = load_workbook(filepath)
        ws = wb.active
        
        # Should have header row, one data row, and summary row
        self.assertEqual(ws.cell(row=2, column=1).value, 1)  # First tier
        self.assertEqual(ws.cell(row=4, column=1).value, "TOTAL")  # Summary row
    
    def test_generate_report_with_maximum_tiers(self):
        """Test Excel generation with maximum number of tiers (10)."""
        max_tiers = []
        for i in range(1, 11):  # 10 tiers
            max_tiers.append(
                TierAllocation(
                    tier=i,
                    user_category=f"Tier {i} - Users",
                    recipients=1000,
                    tokens_per_user=500.0,
                    total_tokens=500000.0,
                    percent_of_supply=0.0500,
                    est_value_per_user=500.00,
                    selection_criteria=f"Tier {i} selection criteria"
                )
            )
        
        max_tier_allocation = AllocationResult(
            tiers=max_tiers,
            total_users=10000,
            total_tokens=5000000.0,
            is_valid=True
        )
        
        filepath = self.generator.generate_report(max_tier_allocation)
        self.assertTrue(os.path.exists(filepath))
        
        # Verify all tiers are present
        wb = load_workbook(filepath)
        ws = wb.active
        
        for i in range(1, 11):
            self.assertEqual(ws.cell(row=i+1, column=1).value, i)  # Tier number
    
    def test_generate_report_decimal_precision(self):
        """Test that decimal values are properly rounded in Excel output."""
        # Create tier with precise decimal values
        precise_tier = [
            TierAllocation(
                tier=1,
                user_category="Tier 1 - Test",
                recipients=2000,
                tokens_per_user=1500.123456,  # Should round to 1500.1
                total_tokens=3000246.789,     # Should round to 3000246.8
                percent_of_supply=0.30002468, # Should round to 0.3000
                est_value_per_user=1500.123456, # Should round to 1500.12
                selection_criteria="Test criteria"
            )
        ]
        
        precise_allocation = AllocationResult(
            tiers=precise_tier,
            total_users=2000,
            total_tokens=3000246.789,
            is_valid=True
        )
        
        filepath = self.generator.generate_report(precise_allocation)
        
        # Load and check precision
        wb = load_workbook(filepath)
        ws = wb.active
        
        self.assertEqual(ws.cell(row=2, column=4).value, 1500.1)    # Tokens per User (1 decimal)
        self.assertEqual(ws.cell(row=2, column=5).value, 3000246.8) # Total Tokens (1 decimal)
        self.assertEqual(ws.cell(row=2, column=6).value, 0.3000)    # % of Supply (4 decimals)
        self.assertEqual(ws.cell(row=2, column=7).value, 1500.12)   # Est. Value (2 decimals)
    
    def test_percentage_of_supply_calculation_in_excel(self):
        """Test that percentage of supply calculations in Excel use 1B total supply."""
        # Create allocation with known values for easy calculation
        test_tiers = [
            TierAllocation(
                tier=1,
                user_category="Tier 1 - Test",
                recipients=2000,
                tokens_per_user=1000.0,
                total_tokens=2000000.0,  # 2M tokens
                percent_of_supply=0.2000,  # 2M / 1B * 100 = 0.2%
                est_value_per_user=1000.00,
                selection_criteria="Test criteria"
            ),
            TierAllocation(
                tier=2,
                user_category="Tier 2 - Test",
                recipients=3000,
                tokens_per_user=1000.0,
                total_tokens=3000000.0,  # 3M tokens
                percent_of_supply=0.3000,  # 3M / 1B * 100 = 0.3%
                est_value_per_user=1000.00,
                selection_criteria="Test criteria"
            )
        ]
        
        test_allocation = AllocationResult(
            tiers=test_tiers,
            total_users=5000,
            total_tokens=5000000.0,  # 5M tokens total
            is_valid=True
        )
        
        filepath = self.generator.generate_report(test_allocation)
        
        # Load and verify calculations
        wb = load_workbook(filepath)
        ws = wb.active
        
        # Check individual tier percentages
        self.assertEqual(ws.cell(row=2, column=6).value, 0.2000)  # Tier 1: 2M/1B*100
        self.assertEqual(ws.cell(row=3, column=6).value, 0.3000)  # Tier 2: 3M/1B*100
        
        # Check summary row percentage (5M/1B*100 = 0.5%)
        summary_row = 5  # Header + 2 data rows + 1 empty + summary
        expected_total_percent = round(5000000.0 / 1_000_000_000 * 100, 4)
        self.assertEqual(ws.cell(row=summary_row, column=6).value, expected_total_percent)
    
    def test_estimated_value_calculation_in_excel(self):
        """Test that estimated value calculations in Excel use $1.00 token price."""
        # Create allocation with various token amounts
        test_tiers = [
            TierAllocation(
                tier=1,
                user_category="Tier 1 - Test",
                recipients=2000,
                tokens_per_user=1500.5,  # Should give $1500.50
                total_tokens=3001000.0,
                percent_of_supply=0.3001,
                est_value_per_user=1500.50,  # 1500.5 * $1.00
                selection_criteria="Test criteria"
            ),
            TierAllocation(
                tier=2,
                user_category="Tier 2 - Test",
                recipients=3000,
                tokens_per_user=666.7,  # Should give $666.70
                total_tokens=2000100.0,
                percent_of_supply=0.2000,
                est_value_per_user=666.70,  # 666.7 * $1.00
                selection_criteria="Test criteria"
            )
        ]
        
        test_allocation = AllocationResult(
            tiers=test_tiers,
            total_users=5000,
            total_tokens=5001100.0,
            is_valid=True
        )
        
        filepath = self.generator.generate_report(test_allocation)
        
        # Load and verify value calculations
        wb = load_workbook(filepath)
        ws = wb.active
        
        # Check estimated values match tokens_per_user * $1.00
        self.assertEqual(ws.cell(row=2, column=7).value, 1500.50)  # Tier 1
        self.assertEqual(ws.cell(row=3, column=7).value, 666.70)   # Tier 2
        
        # Verify the calculation is correct
        tier_1_tokens = ws.cell(row=2, column=4).value
        tier_1_value = ws.cell(row=2, column=7).value
        self.assertAlmostEqual(tier_1_value, tier_1_tokens * 1.00, places=2)
        
        tier_2_tokens = ws.cell(row=3, column=4).value
        tier_2_value = ws.cell(row=3, column=7).value
        self.assertAlmostEqual(tier_2_value, tier_2_tokens * 1.00, places=2)
    
    def test_token_amount_rounding_in_excel(self):
        """Test that token amounts are properly rounded to 1 decimal place in Excel."""
        # Create allocation with various precision token amounts
        test_tiers = [
            TierAllocation(
                tier=1,
                user_category="Tier 1 - Test",
                recipients=2000,
                tokens_per_user=1234.56789,  # Should round to 1234.6
                total_tokens=2469135.78,     # Should round to 2469135.8
                percent_of_supply=0.2469,
                est_value_per_user=1234.57,
                selection_criteria="Test criteria"
            ),
            TierAllocation(
                tier=2,
                user_category="Tier 2 - Test",
                recipients=5000,
                tokens_per_user=500.123456,  # Should round to 500.1
                total_tokens=2500617.28,     # Should round to 2500617.3
                percent_of_supply=0.2501,
                est_value_per_user=500.12,
                selection_criteria="Test criteria"
            )
        ]
        
        test_allocation = AllocationResult(
            tiers=test_tiers,
            total_users=7000,
            total_tokens=4969753.06,
            is_valid=True
        )
        
        filepath = self.generator.generate_report(test_allocation)
        
        # Load and verify rounding
        wb = load_workbook(filepath)
        ws = wb.active
        
        # Check tokens per user rounding (1 decimal place)
        self.assertEqual(ws.cell(row=2, column=4).value, 1234.6)
        self.assertEqual(ws.cell(row=3, column=4).value, 500.1)
        
        # Check total tokens rounding (1 decimal place)
        self.assertEqual(ws.cell(row=2, column=5).value, 2469135.8)
        self.assertEqual(ws.cell(row=3, column=5).value, 2500617.3)
        
        # Check summary row total tokens rounding
        summary_row = 5
        self.assertEqual(ws.cell(row=summary_row, column=5).value, round(4969753.06, 1))
    
    def test_monetary_precision_consistency(self):
        """Test that all monetary values maintain consistent precision throughout Excel."""
        filepath = self.generator.generate_report(self.sample_allocation)
        
        # Load the Excel file
        wb = load_workbook(filepath)
        ws = wb.active
        
        # Check all data rows for consistent precision
        for row in range(2, len(self.sample_tiers) + 2):  # Data rows start at row 2
            tokens_per_user = ws.cell(row=row, column=4).value
            total_tokens = ws.cell(row=row, column=5).value
            percent_supply = ws.cell(row=row, column=6).value
            est_value = ws.cell(row=row, column=7).value
            
            # Verify tokens_per_user has at most 1 decimal place
            if tokens_per_user is not None:
                self.assertEqual(tokens_per_user, round(tokens_per_user, 1))
            
            # Verify total_tokens has at most 1 decimal place
            if total_tokens is not None:
                self.assertEqual(total_tokens, round(total_tokens, 1))
            
            # Verify percent_supply has at most 4 decimal places
            if percent_supply is not None:
                self.assertEqual(percent_supply, round(percent_supply, 4))
            
            # Verify est_value has at most 2 decimal places
            if est_value is not None:
                self.assertEqual(est_value, round(est_value, 2))


if __name__ == '__main__':
    unittest.main()