"""
Command-line interface for the Airdrop Allocation Planner.
"""

import argparse
import logging
import sys
from typing import Tuple

from .validator import Validator
from .allocation_engine import AllocationEngine
from .excel_generator import ExcelGenerator
from .models import TokenConfig


def parse_arguments() -> argparse.Namespace:
    """Parse and validate command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate strategic airdrop token allocation plans",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m airdrop_planner --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100
  python -m airdrop_planner --tiers 4 --min-users 30000 --max-users 50000 --min-allocation 50
        """
    )
    
    parser.add_argument(
        "--tiers",
        type=int,
        required=True,
        help="Number of user tiers (4-10)"
    )
    
    parser.add_argument(
        "--min-users",
        type=int,
        required=True,
        help="Minimum total number of users"
    )
    
    parser.add_argument(
        "--max-users",
        type=int,
        required=True,
        help="Maximum total number of users"
    )
    
    parser.add_argument(
        "--min-allocation",
        type=float,
        required=True,
        help="Minimum token allocation for lowest tier users"
    )
    
    return parser.parse_args()


def validate_parameters(args: argparse.Namespace) -> Tuple[bool, str]:
    """
    Validate all input parameters using the Validator class.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        is_valid, error_message = Validator.validate_all_parameters(
            tiers=args.tiers,
            min_users=args.min_users,
            max_users=args.max_users,
            min_allocation=args.min_allocation
        )
        return is_valid, error_message or ""
    except Exception as e:
        return False, f"Parameter validation error: {str(e)}"


def display_summary(allocation_result, filepath: str) -> None:
    """
    Display a summary of the generated allocation plan.
    
    Args:
        allocation_result: The allocation result to summarize
        filepath: Path to the generated Excel file
    """
    print("\n" + "="*60)
    print("AIRDROP ALLOCATION PLAN GENERATED SUCCESSFULLY")
    print("="*60)
    
    print(f"\nTotal Users: {allocation_result.total_users:,}")
    print(f"Total Tokens: {allocation_result.total_tokens:,.1f} ABC")
    print(f"Number of Tiers: {len(allocation_result.tiers)}")
    
    print(f"\nTier Breakdown:")
    print("-" * 80)
    print(f"{'Tier':<6} {'Category':<25} {'Users':<10} {'Tokens/User':<12} {'Total Tokens':<15} {'Est. Value':<12}")
    print("-" * 80)
    
    for tier in allocation_result.tiers:
        print(f"{tier.tier:<6} {tier.user_category[:24]:<25} {tier.recipients:<10,} "
              f"{tier.tokens_per_user:<12.1f} {tier.total_tokens:<15,.1f} "
              f"${tier.est_value_per_user:<11.2f}")
    
    print("-" * 80)
    print(f"{'TOTAL':<6} {'All Categories':<25} {allocation_result.total_users:<10,} "
          f"{'N/A':<12} {allocation_result.total_tokens:<15,.1f} {'N/A':<12}")
    
    print(f"\nExcel Report Generated: {filepath}")
    print(f"Report saved in: output/")
    print("\nThe allocation plan is ready for implementation!")


def setup_logging(verbose: bool = False) -> None:
    """
    Set up logging configuration.
    
    Args:
        verbose: Enable verbose logging if True
    """
    log_level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def main():
    """Main entry point for the CLI application."""
    logger = logging.getLogger(__name__)
    
    try:
        # Parse command-line arguments
        args = parse_arguments()
        
        # Setup logging (could be extended to accept verbose flag)
        setup_logging(verbose=False)
        
        logger.info("Starting Airdrop Allocation Planner")
        logger.debug(f"Parameters: tiers={args.tiers}, min_users={args.min_users}, "
                    f"max_users={args.max_users}, min_allocation={args.min_allocation}")
        
        print("Airdrop Allocation Planner")
        print("=" * 30)
        print(f"Tiers: {args.tiers}")
        print(f"User Range: {args.min_users:,} - {args.max_users:,}")
        print(f"Minimum Allocation: {args.min_allocation} tokens/user")
        print()
        
        # Validate parameters
        print("Validating parameters...")
        logger.info("Validating input parameters")
        is_valid, error_message = validate_parameters(args)
        if not is_valid:
            logger.error(f"Parameter validation failed: {error_message}")
            print(f"❌ Parameter validation failed: {error_message}")
            print("\nPlease check your parameters and try again.")
            sys.exit(1)
        
        logger.info("Parameters validated successfully")
        print("✅ Parameters validated successfully")
        
        # Initialize components
        print("Initializing allocation engine...")
        logger.info("Initializing components")
        try:
            token_config = TokenConfig()
            allocation_engine = AllocationEngine(token_config)
            excel_generator = ExcelGenerator()
            logger.debug("All components initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize components: {str(e)}")
            print(f"❌ Failed to initialize components: {str(e)}")
            sys.exit(1)
        
        # Calculate allocation
        print("Calculating optimal allocation...")
        logger.info("Starting allocation calculation")
        try:
            allocation_result = allocation_engine.calculate_allocation(
                tiers=args.tiers,
                min_users=args.min_users,
                max_users=args.max_users,
                min_allocation=args.min_allocation
            )
            logger.debug(f"Allocation calculation completed. Valid: {allocation_result.is_valid}")
        except Exception as e:
            logger.error(f"Allocation calculation failed with exception: {str(e)}")
            print(f"❌ Allocation calculation failed: {str(e)}")
            print("This may be due to incompatible parameters. Please try adjusting your inputs.")
            sys.exit(1)
        
        # Check if allocation was successful
        if not allocation_result.is_valid:
            logger.error(f"Allocation result invalid: {allocation_result.error_message}")
            print(f"❌ Allocation calculation failed: {allocation_result.error_message}")
            print("\nSuggestions:")
            print("- Try reducing the minimum allocation amount")
            print("- Increase the maximum user count")
            print("- Reduce the number of tiers")
            print("- Widen the user range (min-users to max-users)")
            sys.exit(1)
        
        logger.info(f"Allocation calculated successfully. Total users: {allocation_result.total_users}, "
                   f"Total tokens: {allocation_result.total_tokens}")
        print("✅ Allocation calculated successfully")
        
        # Generate Excel report
        print("Generating Excel report...")
        logger.info("Starting Excel report generation")
        try:
            filepath = excel_generator.generate_report(allocation_result)
            logger.info(f"Excel report generated successfully: {filepath}")
            print("✅ Excel report generated successfully")
        except ValueError as e:
            logger.error(f"Excel generation failed due to invalid data: {str(e)}")
            print(f"❌ Excel generation failed: {str(e)}")
            print("The allocation data is invalid for report generation.")
            sys.exit(1)
        except PermissionError as e:
            logger.error(f"Excel generation failed due to permission error: {str(e)}")
            print(f"❌ Excel generation failed: Permission denied")
            print("Please check that you have write permissions to the output directory.")
            sys.exit(1)
        except OSError as e:
            logger.error(f"Excel generation failed due to OS error: {str(e)}")
            print(f"❌ Excel generation failed: {str(e)}")
            print("Please check disk space and file system permissions.")
            sys.exit(1)
        except Exception as e:
            logger.error(f"Excel generation failed with unexpected error: {str(e)}")
            print(f"❌ Excel generation failed: {str(e)}")
            print("The allocation was calculated successfully, but the Excel report could not be generated.")
            sys.exit(1)
        
        # Display summary
        logger.info("Displaying results summary")
        display_summary(allocation_result, filepath)
        logger.info("Airdrop Allocation Planner completed successfully")
        
    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
        print("\n\nOperation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error in main: {str(e)}", exc_info=True)
        print(f"\n❌ Unexpected error: {str(e)}")
        print("Please check your parameters and try again.")
        print("If the problem persists, please check the logs for more details.")
        sys.exit(1)


if __name__ == "__main__":
    main()