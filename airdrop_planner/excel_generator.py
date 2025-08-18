"""
Excel report generation functionality for airdrop allocation plans.
"""

import os
import logging
from datetime import datetime
from typing import List
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows

from .models import TierAllocation, AllocationResult


class ExcelGenerator:
    """Generates Excel reports for airdrop allocation plans."""
    
    def __init__(self, output_dir: str = "output"):
        """
        Initialize the Excel generator.
        
        Args:
            output_dir: Directory where Excel files will be saved
        """
        self.output_dir = output_dir
        self.logger = logging.getLogger(__name__)
        self._ensure_output_directory()
    
    def _ensure_output_directory(self) -> None:
        """Create output directory if it doesn't exist."""
        try:
            if not os.path.exists(self.output_dir):
                os.makedirs(self.output_dir)
                self.logger.debug(f"Created output directory: {self.output_dir}")
            else:
                self.logger.debug(f"Output directory already exists: {self.output_dir}")
        except OSError as e:
            self.logger.error(f"Failed to create output directory {self.output_dir}: {str(e)}")
            raise OSError(f"Cannot create output directory '{self.output_dir}': {str(e)}")
    
    def _generate_timestamp(self) -> str:
        """Generate timestamp for filename."""
        return datetime.now().strftime("%Y%m%d_%H%M%S")
    
    def _format_currency(self, value: float) -> str:
        """Format value as currency."""
        return f"${value:.2f}"
    
    def _format_percentage(self, value: float) -> str:
        """Format value as percentage."""
        return f"{value:.4f}%"
    
    def generate_report(self, allocation_result: AllocationResult) -> str:
        """
        Generate Excel report for allocation plan.
        
        Args:
            allocation_result: The allocation result to generate report for
            
        Returns:
            Path to the generated Excel file
            
        Raises:
            OSError: If file cannot be created or written
            PermissionError: If insufficient permissions to write file
        """
        self.logger.info("Starting Excel report generation")
        
        # Allow invalid allocations but log the issues
        if not allocation_result.is_valid:
            self.logger.warning(f"Generating report for invalid allocation: {allocation_result.error_message}")
        
        if not allocation_result.tiers:
            error_msg = "Cannot generate report: no tier data provided"
            self.logger.error(error_msg)
            raise ValueError(error_msg)
        
        # Generate filename with timestamp
        timestamp = self._generate_timestamp()
        filename = f"airdrop_plan_{timestamp}.xlsx"
        filepath = os.path.join(self.output_dir, filename)
        
        self.logger.debug(f"Generating Excel file: {filepath}")
        
        try:
            # Create workbook and worksheet
            wb = Workbook()
            ws = wb.active
            ws.title = "Airdrop Allocation Plan"
            
            self.logger.debug(f"Created workbook with {len(allocation_result.tiers)} tiers")
            
            # Define headers
            headers = [
            "Tier",
            "User Category", 
            "Recipients",
            "Tokens per User",
            "Total Tokens",
            "% of Supply",
            "Est. Value per User",
            "Selection Criteria"
            ]
            
            # Write headers
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = Border(
                    left=Side(style="thin"),
                    right=Side(style="thin"),
                    top=Side(style="thin"),
                    bottom=Side(style="thin")
                )
            
            # Write data rows
            for row_idx, tier in enumerate(allocation_result.tiers, 2):
                ws.cell(row=row_idx, column=1, value=tier.tier)
                ws.cell(row=row_idx, column=2, value=tier.user_category)
                ws.cell(row=row_idx, column=3, value=tier.recipients)
                ws.cell(row=row_idx, column=4, value=round(tier.tokens_per_user, 1))
                ws.cell(row=row_idx, column=5, value=round(tier.total_tokens, 1))
                ws.cell(row=row_idx, column=6, value=round(tier.percent_of_supply, 4))
                ws.cell(row=row_idx, column=7, value=round(tier.est_value_per_user, 2))
                ws.cell(row=row_idx, column=8, value=tier.selection_criteria)
                
                # Apply borders to data cells
                for col in range(1, 9):
                    cell = ws.cell(row=row_idx, column=col)
                    cell.border = Border(
                        left=Side(style="thin"),
                        right=Side(style="thin"),
                        top=Side(style="thin"),
                        bottom=Side(style="thin")
                    )
            
            # Add summary row
            summary_row = len(allocation_result.tiers) + 3
            ws.cell(row=summary_row, column=1, value="TOTAL")
            ws.cell(row=summary_row, column=2, value="All Categories")
            ws.cell(row=summary_row, column=3, value=allocation_result.total_users)
            ws.cell(row=summary_row, column=4, value="")
            ws.cell(row=summary_row, column=5, value=round(allocation_result.total_tokens, 1))
            ws.cell(row=summary_row, column=6, value=round(allocation_result.total_tokens / 1_000_000_000 * 100, 4))  # % of 1B supply
            ws.cell(row=summary_row, column=7, value="")
            ws.cell(row=summary_row, column=8, value="Summary")
            
            # Format summary row
            for col in range(1, 9):
                cell = ws.cell(row=summary_row, column=col)
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color="E6E6E6", end_color="E6E6E6", fill_type="solid")
                cell.border = Border(
                    left=Side(style="thin"),
                    right=Side(style="thin"),
                    top=Side(style="thin"),
                    bottom=Side(style="thin")
                )
            
            # Auto-adjust column widths
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width
    
            # Add validation errors if allocation is invalid
            if not allocation_result.is_valid:
                self._add_validation_errors(ws, allocation_result)
            
            # Save the workbook
            wb.save(filepath)
            self.logger.info(f"Excel report saved successfully: {filepath}")
            
            return filepath
            
        except PermissionError as e:
            error_msg = f"Permission denied when saving Excel file to {filepath}: {str(e)}"
            self.logger.error(error_msg)
            raise PermissionError(error_msg)
        except OSError as e:
            error_msg = f"OS error when saving Excel file to {filepath}: {str(e)}"
            self.logger.error(error_msg)
            raise OSError(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error during Excel generation: {str(e)}"
            self.logger.error(error_msg)
            raise Exception(error_msg)
    
    def _add_validation_errors(self, ws, allocation_result: AllocationResult) -> None:
        """
        Add validation errors as notes to the worksheet.
        
        Args:
            ws: The worksheet to add notes to
            allocation_result: The allocation result containing validation errors
        """
        if not allocation_result.validation_errors:
            return
        
        # Find the last row with data
        last_row = ws.max_row + 2  # Leave 2 rows gap
        
        # Add validation errors section
        ws.cell(row=last_row, column=1, value="VALIDATION ERRORS").font = Font(bold=True, color="FF0000")
        ws.cell(row=last_row, column=2, value=f"Found {len(allocation_result.validation_errors)} issue(s):").font = Font(bold=True, color="FF0000")
        
        # Add each validation error as a separate row
        for i, error in enumerate(allocation_result.validation_errors):
            error_row = last_row + 2 + i
            ws.cell(row=error_row, column=1, value=f"Error {i+1}:")
            ws.cell(row=error_row, column=2, value=error)
            
            # Wrap text for long error messages
            ws.cell(row=error_row, column=2).alignment = Alignment(wrap_text=True)
        
        # Add verification rounds info if available
        if hasattr(allocation_result, 'verification_rounds') and allocation_result.verification_rounds > 0:
            verification_row = last_row + 2 + len(allocation_result.validation_errors) + 1
            ws.cell(row=verification_row, column=1, value="Verification Rounds:")
            ws.cell(row=verification_row, column=2, value=f"Completed {allocation_result.verification_rounds} verification round(s)")
        
        # Auto-adjust column widths for the new content
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 100)  # Allow wider columns for error messages
            ws.column_dimensions[column_letter].width = adjusted_width