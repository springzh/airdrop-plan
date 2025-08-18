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
  python -m airdrop_planner --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 20
  python -m airdrop_planner --tiers 4 --min-users 30000 --max-users 50000 --min-allocation 15 --min-tier-1-tokens 600
  python -m airdrop_planner --tiers 4 --min-users 40000 --max-users 60000 --min-allocation 25 --tier-1-users 1000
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
        help="Fixed token amount for last tier users (e.g., if you input 20 with 6 tiers, all Tier 6 users get exactly 20 tokens)"
    )
    
    parser.add_argument(
        "--min-tier-1-tokens",
        type=float,
        default=None,
        help="Override minimum tokens for Tier 1 users (default: 500)"
    )
    
    parser.add_argument(
        "--tier-1-users",
        type=int,
        default=2000,
        help="Number of users in Tier 1 (default: 2000)"
    )
    
    parser.add_argument(
        "--user-scale-factor",
        type=float,
        default=None,
        help="User scaling factor (0.1-0.8). Higher values = more exclusive higher tiers (default: 0.4)"
    )
    
    parser.add_argument(
        "--token-multiplier",
        type=float,
        default=None,
        help="Token multiplier between tiers (2-10). Higher values = bigger differences (default: 3.0)"
    )
    
    parser.add_argument(
        "--optimize",
        action="store_true",
        help="Run optimization analysis to find best parameters automatically"
    )
    
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show detailed optimization analysis and recommendations"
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
            last_tier_allocation=args.min_allocation,
            tier_1_users=args.tier_1_users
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
    
    # Show efficiency metrics if available
    if hasattr(allocation_result, 'efficiency_metrics') and allocation_result.efficiency_metrics:
        metrics = allocation_result.efficiency_metrics
        print(f"Token Efficiency: {metrics['token_efficiency']:.1f}% of target")
        print(f"Token Buffer: {metrics['token_buffer']:.1f} tokens ({metrics['buffer_percentage']:.1f}%)")
        print(f"User Scale Factor: {metrics['user_scale_factor']}")
        print(f"Token Multiplier: {metrics['token_multiplier']}")
    
    # Show verification rounds information
    if hasattr(allocation_result, 'verification_rounds') and allocation_result.verification_rounds > 0:
        print(f"Verification Rounds: {allocation_result.verification_rounds}")
    
    # Show validation status
    if not allocation_result.is_valid:
        print(f"Validation Status: FAILED - {len(allocation_result.validation_errors) if allocation_result.validation_errors else 0} error(s)")
        print("⚠️  See Excel report for detailed validation errors")
    else:
        print(f"Validation Status: PASSED")
    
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
    
    if allocation_result.is_valid:
        print("\nThe allocation plan is ready for implementation!")
    else:
        print("\n⚠️  Review validation errors in Excel report before implementation!")
        print("The allocation plan requires adjustments to meet all constraints.")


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
        print(f"Tier 1 Users: {args.tier_1_users}")
        if args.min_tier_1_tokens:
            print(f"Tier 1 Minimum Tokens: {args.min_tier_1_tokens} tokens/user")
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
            allocation_engine = AllocationEngine(token_config, args.min_tier_1_tokens)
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
            if args.optimize:
                # Run optimization analysis
                print("🔍 Running optimization analysis...")
                recommendations = allocation_engine.get_optimization_recommendations(
                    tiers=args.tiers,
                    min_users=args.min_users,
                    max_users=args.max_users,
                    last_tier_allocation=args.min_allocation
                )
                
                if not recommendations['success']:
                    print(f"❌ Optimization failed: {recommendations['error']}")
                    sys.exit(1)
                
                # Use best configuration
                best_config = recommendations['best_configuration']
                allocation_result = allocation_engine.calculate_optimized_allocation(
                    tiers=args.tiers,
                    min_users=args.min_users,
                    max_users=args.max_users,
                    last_tier_allocation=args.min_allocation,
                    user_scale_factor=best_config['user_scale_factor'],
                    token_multiplier=best_config['token_multiplier'],
                    tier_1_users=args.tier_1_users
                )
                
                if args.verbose:
                    print(f"\n🎯 Optimization Results:")
                    print(f"Best User Scale Factor: {best_config['user_scale_factor']}")
                    print(f"Best Token Multiplier: {best_config['token_multiplier']}")
                    print(f"Token Efficiency: {best_config['token_efficiency']:.1f}%")
                    print(f"Token Buffer: {best_config['token_buffer']:.1f}")
                    print(f"Success Rate: {recommendations['performance_analysis']['success_rate']:.1f}%")
                    print()
                
            else:
                # Use the new verification-based allocation method (always returns Excel after 5 rounds)
                allocation_result = allocation_engine.calculate_allocation_with_verification(
                    tiers=args.tiers,
                    min_users=args.min_users,
                    max_users=args.max_users,
                    last_tier_allocation=args.min_allocation,
                    user_scale_factor=args.user_scale_factor,
                    token_multiplier=args.token_multiplier,
                    tier_1_users=args.tier_1_users
                )
            
            logger.debug(f"Allocation calculation completed. Valid: {allocation_result.is_valid}")
        except Exception as e:
            logger.error(f"Allocation calculation failed with exception: {str(e)}")
            print(f"❌ Allocation calculation failed: {str(e)}")
            print("This may be due to incompatible parameters. Please try adjusting your inputs.")
            sys.exit(1)
        
        # Check if allocation was successful
        if not allocation_result.is_valid:
            logger.warning(f"Allocation result has validation issues: {allocation_result.error_message}")
            print(f"⚠️  Allocation has validation issues: {allocation_result.error_message}")
            
            # Show verification rounds information
            if hasattr(allocation_result, 'verification_rounds') and allocation_result.verification_rounds > 0:
                print(f"🔄 Completed {allocation_result.verification_rounds} verification round(s)")
            
            # Show validation errors count
            if hasattr(allocation_result, 'validation_errors') and allocation_result.validation_errors:
                print(f"📋 Found {len(allocation_result.validation_errors)} validation error(s) - see Excel report for details")
            
            # Show detailed allocation information 
            print("\n📊 Current Allocation Details:")
            print("-" * 80)
            print(f"{'Tier':<6} {'Users':<10} {'Tokens/User':<12} {'Total Tokens':<15} {'Category':<20}")
            print("-" * 80)
            
            for tier in allocation_result.tiers:
                print(f"{tier.tier:<6} {tier.recipients:<10,} "
                      f"{tier.tokens_per_user:<12.1f} {tier.total_tokens:<15,.1f} "
                      f"{tier.user_category[:19]:<20}")
            
            print("-" * 80)
            total_tokens = sum(tier.total_tokens for tier in allocation_result.tiers)
            print(f"{'TOTAL':<6} {sum(tier.recipients for tier in allocation_result.tiers):<10,} "
                  f"{'N/A':<12} {total_tokens:<15,.1f} {'All Categories':<20}")
            
            print(f"\n📈 Summary:")
            print(f"Total Users: {sum(tier.recipients for tier in allocation_result.tiers):,}")
            print(f"Total Tokens: {total_tokens:,.1f}")
            print(f"Target Tokens: 5,000,000")
            print(f"Convergence: {(total_tokens / 5000000) * 100:.1f}%")
            
            print("\n💡 Note: Excel report will be generated with validation errors included")
        else:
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
        # ValueError handling removed since we now support invalid allocations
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