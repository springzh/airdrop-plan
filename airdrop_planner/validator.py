"""
Validation module for ensuring business rules and constraints.
"""

from typing import Optional, Tuple


class Validator:
    """Handles validation of input parameters and business constraints."""
    
    # Constants for validation
    MIN_TIERS = 4
    MAX_TIERS = 10
    DEFAULT_TIER_1_USERS = 2000
    TOTAL_ALLOCATION = 5_000_000
    
    @staticmethod
    def validate_tier_count(tiers: int) -> Tuple[bool, Optional[str]]:
        """
        Validate tier count is within acceptable range (4-10).
        
        Args:
            tiers: Number of tiers to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not isinstance(tiers, int):
            return False, f"Tier count must be an integer, got {type(tiers).__name__}"
        
        if tiers < Validator.MIN_TIERS:
            return False, f"Tier count must be at least {Validator.MIN_TIERS}, got {tiers}"
        
        if tiers > Validator.MAX_TIERS:
            return False, f"Tier count must be at most {Validator.MAX_TIERS}, got {tiers}"
        
        return True, None
    
    @staticmethod
    def validate_user_range(min_users: int, max_users: int, tier_1_users: int = None) -> Tuple[bool, Optional[str]]:
        """
        Validate user range parameters are logical and feasible.
        
        Args:
            min_users: Minimum user count
            max_users: Maximum user count
            tier_1_users: Number of users in Tier 1 (defaults to 2000)
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Type validation
        if not isinstance(min_users, int):
            return False, f"Minimum users must be an integer, got {type(min_users).__name__}"
        
        if not isinstance(max_users, int):
            return False, f"Maximum users must be an integer, got {type(max_users).__name__}"
        
        # Positive values validation
        if min_users <= 0:
            return False, f"Minimum users must be positive, got {min_users}"
        
        if max_users <= 0:
            return False, f"Maximum users must be positive, got {max_users}"
        
        # Range logic validation
        if min_users > max_users:
            return False, f"Minimum users ({min_users}) cannot be greater than maximum users ({max_users})"
        
        # Use provided tier_1_users or default
        if tier_1_users is None:
            tier_1_users = Validator.DEFAULT_TIER_1_USERS
        
        # Must accommodate at least Tier 1 users
        if max_users < tier_1_users:
            return False, f"Maximum users ({max_users}) must be at least {tier_1_users} to accommodate Tier 1"
        
        # Reasonable minimum for multi-tier distribution
        if min_users < tier_1_users:
            return False, f"Minimum users ({min_users}) must be at least {tier_1_users} for meaningful tier distribution"
        
        return True, None
    
    @staticmethod
    def validate_last_tier_allocation(
        last_tier_allocation: float, 
        total_allocation: int = None,
        max_users: int = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate fixed last tier allocation constraint can be satisfied.
        
        Args:
            last_tier_allocation: Fixed token amount for last tier users
            total_allocation: Total tokens available (defaults to 5M)
            max_users: Maximum number of users
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if total_allocation is None:
            total_allocation = Validator.TOTAL_ALLOCATION
        
        # Type validation
        if not isinstance(last_tier_allocation, (int, float)):
            return False, f"Last tier allocation must be a number, got {type(last_tier_allocation).__name__}"
        
        # Positive value validation
        if last_tier_allocation <= 0:
            return False, f"Last tier allocation must be positive, got {last_tier_allocation}"
        
        # Feasibility check - account for tier distribution
        if max_users is not None:
            # Estimate actual needed considering tier structure
            # Last tier users typically get 30-40% of total users
            estimated_last_tier_users = max_users * 0.4  # Conservative estimate
            estimated_tokens_needed = last_tier_allocation * estimated_last_tier_users
            
            # Add buffer for other tiers getting more tokens
            estimated_tokens_needed *= 2.0  # 100% buffer for higher tiers
            
            if estimated_tokens_needed > total_allocation:
                return False, (
                    f"Fixed last tier allocation ({last_tier_allocation} tokens/user) cannot be satisfied "
                    f"with {max_users} users and {total_allocation:,} total tokens. "
                    f"Estimated minimum needed: {estimated_tokens_needed:,.1f} tokens."
                )
        
        # Reasonable allocation check (not too high relative to total)
        max_reasonable_per_user = total_allocation / Validator.DEFAULT_TIER_1_USERS  # If all went to Tier 1
        if last_tier_allocation > max_reasonable_per_user:
            return False, (
                f"Fixed last tier allocation ({last_tier_allocation} tokens/user) is unreasonably high. "
                f"Maximum reasonable allocation is approximately {max_reasonable_per_user:.1f} tokens/user."
            )
        
        return True, None
    
    @staticmethod
    def validate_all_parameters(
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float,
        tier_1_users: int = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate all input parameters together for consistency.
        
        Args:
            tiers: Number of tiers
            min_users: Minimum user count
            max_users: Maximum user count
            last_tier_allocation: Fixed token amount for last tier users
            tier_1_users: Number of users in Tier 1 (defaults to 2000)
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Validate each parameter individually
        is_valid, error = Validator.validate_tier_count(tiers)
        if not is_valid:
            return False, f"Tier validation failed: {error}"
        
        is_valid, error = Validator.validate_user_range(min_users, max_users, tier_1_users)
        if not is_valid:
            return False, f"User range validation failed: {error}"
        
        is_valid, error = Validator.validate_last_tier_allocation(last_tier_allocation, max_users=max_users)
        if not is_valid:
            return False, f"Last tier allocation validation failed: {error}"
        
        # Use provided tier_1_users or default
        if tier_1_users is None:
            tier_1_users = Validator.DEFAULT_TIER_1_USERS
        
        # Cross-parameter validation
        # Check if we can reasonably distribute users across tiers
        remaining_users_for_other_tiers = max_users - tier_1_users
        other_tiers_count = tiers - 1
        
        if other_tiers_count > 0:
            avg_users_per_other_tier = remaining_users_for_other_tiers / other_tiers_count
            if avg_users_per_other_tier < 100:  # Minimum reasonable tier size
                return False, (
                    f"With {tiers} tiers and maximum {max_users} users, "
                    f"non-Tier-1 tiers would average only {avg_users_per_other_tier:.0f} users each. "
                    f"Consider reducing tier count or increasing maximum users."
                )
        
        return True, None
    
    @staticmethod
    def validate_allocation_result(
        tier_allocations: list,
        expected_total_tokens: int = None,
        tolerance: float = 0.01,
        tier_1_users: int = 2000
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate that calculated allocation results meet business requirements.
        
        Args:
            tier_allocations: List of TierAllocation objects
            expected_total_tokens: Expected total token allocation
            tolerance: Acceptable deviation from expected total (as percentage)
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if expected_total_tokens is None:
            expected_total_tokens = Validator.TOTAL_ALLOCATION
        
        if not tier_allocations:
            return False, "No tier allocations provided"
        
        # Check Tier 1 has the expected number of users
        tier_1 = next((t for t in tier_allocations if t.tier == 1), None)
        if not tier_1:
            return False, "Tier 1 allocation missing"
        
        if tier_1.recipients != tier_1_users:
            return False, f"Tier 1 must have exactly {tier_1_users} users, got {tier_1.recipients}"
        
        # Check total allocation is within tolerance
        total_allocated = sum(t.total_tokens for t in tier_allocations)
        deviation = abs(total_allocated - expected_total_tokens) / expected_total_tokens
        
        if deviation > tolerance:
            return False, (
                f"Total allocation ({total_allocated:,.1f}) deviates too much from expected "
                f"({expected_total_tokens:,}). Deviation: {deviation:.2%}, tolerance: {tolerance:.2%}"
            )
        
        # Check tiers are in descending order by tokens per user
        sorted_tiers = sorted(tier_allocations, key=lambda t: t.tier)
        for i in range(len(sorted_tiers) - 1):
            current_tier = sorted_tiers[i]
            next_tier = sorted_tiers[i + 1]
            
            if current_tier.tokens_per_user <= next_tier.tokens_per_user:
                return False, (
                    f"Tier {current_tier.tier} ({current_tier.tokens_per_user:.1f} tokens/user) "
                    f"should have more tokens per user than Tier {next_tier.tier} "
                    f"({next_tier.tokens_per_user:.1f} tokens/user)"
                )
        
        return True, None