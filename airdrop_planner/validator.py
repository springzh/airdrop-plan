"""
Validation module for ensuring business rules and constraints.
"""

from typing import Optional, Tuple


class Validator:
    """Handles validation of input parameters and business constraints."""
    
    # Constants for validation
    MIN_TIERS = 4
    MAX_TIERS = 10
    TIER_1_USERS = 2000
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
    def validate_user_range(min_users: int, max_users: int) -> Tuple[bool, Optional[str]]:
        """
        Validate user range parameters are logical and feasible.
        
        Args:
            min_users: Minimum user count
            max_users: Maximum user count
            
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
        
        # Must accommodate at least Tier 1 users
        if max_users < Validator.TIER_1_USERS:
            return False, f"Maximum users ({max_users}) must be at least {Validator.TIER_1_USERS} to accommodate Tier 1"
        
        # Reasonable minimum for multi-tier distribution
        if min_users < Validator.TIER_1_USERS:
            return False, f"Minimum users ({min_users}) must be at least {Validator.TIER_1_USERS} for meaningful tier distribution"
        
        return True, None
    
    @staticmethod
    def validate_minimum_allocation(
        min_allocation: float, 
        total_allocation: int = None,
        max_users: int = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate minimum allocation constraint can be satisfied.
        
        Args:
            min_allocation: Minimum tokens per user
            total_allocation: Total tokens available (defaults to 5M)
            max_users: Maximum number of users
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if total_allocation is None:
            total_allocation = Validator.TOTAL_ALLOCATION
        
        # Type validation
        if not isinstance(min_allocation, (int, float)):
            return False, f"Minimum allocation must be a number, got {type(min_allocation).__name__}"
        
        # Positive value validation
        if min_allocation <= 0:
            return False, f"Minimum allocation must be positive, got {min_allocation}"
        
        # Basic feasibility check - if everyone got minimum allocation
        if max_users is not None:
            theoretical_minimum_needed = min_allocation * max_users
            if theoretical_minimum_needed > total_allocation:
                return False, (
                    f"Minimum allocation ({min_allocation} tokens/user) cannot be satisfied "
                    f"with {max_users} users and {total_allocation:,} total tokens. "
                    f"Would need at least {theoretical_minimum_needed:,.1f} tokens."
                )
        
        # Reasonable allocation check (not too high relative to total)
        max_reasonable_per_user = total_allocation / Validator.TIER_1_USERS  # If all went to Tier 1
        if min_allocation > max_reasonable_per_user:
            return False, (
                f"Minimum allocation ({min_allocation} tokens/user) is unreasonably high. "
                f"Maximum reasonable allocation is approximately {max_reasonable_per_user:.1f} tokens/user."
            )
        
        return True, None
    
    @staticmethod
    def validate_all_parameters(
        tiers: int, 
        min_users: int, 
        max_users: int, 
        min_allocation: float
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate all input parameters together for consistency.
        
        Args:
            tiers: Number of tiers
            min_users: Minimum user count
            max_users: Maximum user count
            min_allocation: Minimum tokens per user
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Validate each parameter individually
        is_valid, error = Validator.validate_tier_count(tiers)
        if not is_valid:
            return False, f"Tier validation failed: {error}"
        
        is_valid, error = Validator.validate_user_range(min_users, max_users)
        if not is_valid:
            return False, f"User range validation failed: {error}"
        
        is_valid, error = Validator.validate_minimum_allocation(min_allocation, max_users=max_users)
        if not is_valid:
            return False, f"Minimum allocation validation failed: {error}"
        
        # Cross-parameter validation
        # Check if we can reasonably distribute users across tiers
        remaining_users_for_other_tiers = max_users - Validator.TIER_1_USERS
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
        tolerance: float = 0.01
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
        
        # Check Tier 1 has exactly 2000 users
        tier_1 = next((t for t in tier_allocations if t.tier == 1), None)
        if not tier_1:
            return False, "Tier 1 allocation missing"
        
        if tier_1.recipients != Validator.TIER_1_USERS:
            return False, f"Tier 1 must have exactly {Validator.TIER_1_USERS} users, got {tier_1.recipients}"
        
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