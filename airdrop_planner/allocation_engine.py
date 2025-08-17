"""
Core allocation engine for calculating tier distributions.
"""

import logging
from typing import List, Tuple, Optional
from .models import TierAllocation, AllocationResult, TokenConfig


class AllocationEngine:
    """Handles the core business logic for calculating tier distributions."""
    
    def __init__(self, token_config: TokenConfig = None):
        """Initialize the allocation engine with token configuration."""
        self.token_config = token_config or TokenConfig()
        self.logger = logging.getLogger(__name__)
    
    def calculate_allocation(
        self, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        min_allocation: float
    ) -> AllocationResult:
        """
        Calculate optimal token distribution across tiers.
        
        Args:
            tiers: Number of tiers (4-10)
            min_users: Minimum total users
            max_users: Maximum total users
            min_allocation: Minimum tokens for lowest tier users
            
        Returns:
            AllocationResult with tier allocations or error information
        """
        try:
            self.logger.info(f"Starting allocation calculation: {tiers} tiers, "
                           f"{min_users}-{max_users} users, min_allocation={min_allocation}")
            
            # Early validation for impossible constraint scenarios
            impossible_error = self._check_impossible_constraints(tiers, min_users, max_users, min_allocation)
            if impossible_error:
                self.logger.warning(f"Impossible constraints detected: {impossible_error}")
                return AllocationResult(
                    tiers=[],
                    total_users=0,
                    total_tokens=0,
                    is_valid=False,
                    error_message=impossible_error
                )
            
            # Tier 1 is fixed at 2000 users
            tier_1_users = 2000
            
            # Calculate Tier 1 allocation (approximately 40% of total allocation)
            tier_1_total_tokens = self.token_config.airdrop_allocation * 0.4
            tier_1_tokens_per_user = round(tier_1_total_tokens / tier_1_users, 1)
            
            # Remaining tokens for tiers 2-N
            remaining_tokens = self.token_config.airdrop_allocation - tier_1_total_tokens
            remaining_tiers = tiers - 1
            
            # Equal token allocation per remaining tier
            tokens_per_remaining_tier = remaining_tokens / remaining_tiers
            
            # Calculate user distribution for remaining tiers
            # Try to use a reasonable number within the range
            target_total_users = min(max_users, max(min_users, (min_users + max_users) // 2))
            remaining_users = target_total_users - tier_1_users
            
            # Ensure we have enough users for remaining tiers
            if remaining_users < (remaining_tiers * 1000):  # Minimum 1000 users per tier
                remaining_users = remaining_tiers * 1000
            
            # Distribute users across remaining tiers with descending pattern
            # Higher tier numbers get fewer users but more tokens per user
            tier_allocations = []
            
            # Add Tier 1
            tier_1_allocation = TierAllocation(
                tier=1,
                user_category="Tier 1 - Highest Value Users",
                recipients=tier_1_users,
                tokens_per_user=round(tier_1_tokens_per_user, 1),
                total_tokens=round(tier_1_tokens_per_user * tier_1_users, 1),
                percent_of_supply=round((tier_1_tokens_per_user * tier_1_users) / self.token_config.total_supply * 100, 4),
                est_value_per_user=round(tier_1_tokens_per_user * self.token_config.token_price, 2),
                selection_criteria="Top contributors, early adopters, high engagement"
            )
            tier_allocations.append(tier_1_allocation)
            
            # Calculate remaining tier distributions
            # Strategy: Distribute tokens such that tokens per user decreases consistently
            # Start with a base tokens per user for tier 2, then decrease by a factor for each subsequent tier
            
            # Calculate a reasonable starting tokens per user for tier 2 (should be less than tier 1)
            tier_2_tokens_per_user = tier_1_tokens_per_user * 0.6  # 60% of tier 1
            
            # Calculate decreasing tokens per user for each tier
            tier_tokens_per_user_list = []
            for i in range(remaining_tiers):
                # Decrease by 20% for each subsequent tier
                tokens_per_user = tier_2_tokens_per_user * (0.8 ** i)
                tier_tokens_per_user_list.append(round(tokens_per_user, 1))
            
            # Calculate users needed for each tier based on equal token allocation
            tier_users_list = []
            for tokens_per_user in tier_tokens_per_user_list:
                users_needed = int(tokens_per_remaining_tier / tokens_per_user)
                tier_users_list.append(users_needed)
            
            # Check if total users fit within constraints
            total_calculated_users = sum(tier_users_list) + tier_1_users
            
            # If we're outside the user range, adjust
            if total_calculated_users < min_users or total_calculated_users > max_users:
                # Scale the user distribution to fit within range
                target_remaining_users = min(max_users - tier_1_users, max(min_users - tier_1_users, remaining_users))
                scale_factor = target_remaining_users / sum(tier_users_list)
                tier_users_list = [max(1000, int(users * scale_factor)) for users in tier_users_list]
                
                # Recalculate tokens per user based on adjusted user counts
                tier_tokens_per_user_list = [round(tokens_per_remaining_tier / users, 1) for users in tier_users_list]
            
            for i, tier_num in enumerate(range(2, tiers + 1)):
                tier_users = tier_users_list[i]
                tier_tokens_per_user = tier_tokens_per_user_list[i]
                
                # Check minimum allocation constraint
                if tier_tokens_per_user < min_allocation:
                    return AllocationResult(
                        tiers=[],
                        total_users=0,
                        total_tokens=0,
                        is_valid=False,
                        error_message=f"Cannot satisfy minimum allocation of {min_allocation} tokens for tier {tier_num}. "
                                    f"Calculated {tier_tokens_per_user} tokens per user. "
                                    f"Try reducing the number of tiers or increasing max users."
                    )
                
                tier_allocation = TierAllocation(
                    tier=tier_num,
                    user_category=f"Tier {tier_num} - {'High' if tier_num <= 3 else 'Medium' if tier_num <= 6 else 'Standard'} Value Users",
                    recipients=tier_users,
                    tokens_per_user=round(tier_tokens_per_user, 1),
                    total_tokens=round(tier_tokens_per_user * tier_users, 1),
                    percent_of_supply=round((tier_tokens_per_user * tier_users) / self.token_config.total_supply * 100, 4),
                    est_value_per_user=round(tier_tokens_per_user * self.token_config.token_price, 2),
                    selection_criteria=f"Active users with moderate engagement" if tier_num <= 6 else "General community members"
                )
                tier_allocations.append(tier_allocation)
            
            # Calculate totals
            total_users = sum(allocation.recipients for allocation in tier_allocations)
            total_tokens = sum(allocation.total_tokens for allocation in tier_allocations)
            
            # Validate constraints using the enhanced validation method
            is_valid, error_message = self.validate_constraints(
                tier_allocations, min_users, max_users, min_allocation
            )
            
            if not is_valid:
                # Try to optimize the distribution to satisfy constraints
                try:
                    optimized_allocation = self.optimize_distribution(
                        tier_allocations, min_users, max_users, min_allocation
                    )
                    
                    # Validate the optimized allocation
                    is_optimized_valid, optimized_error = self.validate_constraints(
                        optimized_allocation, min_users, max_users, min_allocation
                    )
                    
                    if is_optimized_valid:
                        # Use the optimized allocation
                        total_users = sum(allocation.recipients for allocation in optimized_allocation)
                        total_tokens = sum(allocation.total_tokens for allocation in optimized_allocation)
                        
                        return AllocationResult(
                            tiers=optimized_allocation,
                            total_users=total_users,
                            total_tokens=total_tokens,
                            is_valid=True
                        )
                    else:
                        # Optimization failed, return detailed error
                        return AllocationResult(
                            tiers=[],
                            total_users=0,
                            total_tokens=0,
                            is_valid=False,
                            error_message=f"Cannot satisfy constraints even after optimization. "
                                        f"Original error: {error_message}. "
                                        f"Optimization error: {optimized_error}. "
                                        f"Try adjusting parameters: reduce minimum allocation, "
                                        f"increase user range, or reduce tier count."
                        )
                        
                except Exception as opt_error:
                    return AllocationResult(
                        tiers=[],
                        total_users=0,
                        total_tokens=0,
                        is_valid=False,
                        error_message=f"Constraint validation failed: {error_message}. "
                                    f"Optimization attempt failed: {str(opt_error)}. "
                                    f"The requested parameters may be impossible to satisfy."
                    )
            
            self.logger.info(f"Allocation calculation successful: {total_users} users, "
                           f"{total_tokens:.1f} tokens across {len(tier_allocations)} tiers")
            return AllocationResult(
                tiers=tier_allocations,
                total_users=total_users,
                total_tokens=total_tokens,
                is_valid=True
            )
            
        except Exception as e:
            self.logger.error(f"Error calculating allocation: {str(e)}", exc_info=True)
            return AllocationResult(
                tiers=[],
                total_users=0,
                total_tokens=0,
                is_valid=False,
                error_message=f"Error calculating allocation: {str(e)}"
            )
    
    def validate_constraints(
        self, 
        allocation: List[TierAllocation], 
        min_users: int = None, 
        max_users: int = None, 
        min_allocation: float = None
    ) -> Tuple[bool, str]:
        """
        Validate that all constraints are satisfied.
        
        Args:
            allocation: List of tier allocations to validate
            min_users: Minimum total users constraint (optional)
            max_users: Maximum total users constraint (optional)
            min_allocation: Minimum tokens per user constraint (optional)
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not allocation:
            return False, "Empty allocation provided"
        
        # Check that Tier 1 has exactly 2000 users
        tier_1 = next((tier for tier in allocation if tier.tier == 1), None)
        if not tier_1:
            return False, "Tier 1 allocation is missing"
        if tier_1.recipients != 2000:
            return False, f"Tier 1 must have exactly 2000 users, got {tier_1.recipients}"
        
        # Check that total allocation is approximately 5,000,000 tokens
        total_tokens = sum(tier.total_tokens for tier in allocation)
        if abs(total_tokens - self.token_config.airdrop_allocation) > 10000:  # Allow 10k token tolerance
            return False, f"Total allocation {total_tokens} deviates too much from target {self.token_config.airdrop_allocation}"
        
        # Check that tokens per user decreases as tier number increases
        sorted_tiers = sorted(allocation, key=lambda x: x.tier)
        for i in range(len(sorted_tiers) - 1):
            if sorted_tiers[i].tokens_per_user <= sorted_tiers[i + 1].tokens_per_user:
                return False, f"Tokens per user must decrease with tier number: Tier {sorted_tiers[i].tier} has {sorted_tiers[i].tokens_per_user}, Tier {sorted_tiers[i + 1].tier} has {sorted_tiers[i + 1].tokens_per_user}"
        
        # Check user count constraints if provided
        if min_users is not None or max_users is not None:
            total_users = sum(tier.recipients for tier in allocation)
            if min_users is not None and total_users < min_users:
                return False, f"Total users {total_users} is below minimum {min_users}"
            if max_users is not None and total_users > max_users:
                return False, f"Total users {total_users} exceeds maximum {max_users}"
        
        # Check minimum allocation constraint if provided
        if min_allocation is not None:
            lowest_tier = max(allocation, key=lambda x: x.tier)
            if lowest_tier.tokens_per_user < min_allocation:
                return False, f"Lowest tier (Tier {lowest_tier.tier}) allocation {lowest_tier.tokens_per_user} is below minimum {min_allocation}"
        
        # Validate that all tiers have positive values
        for tier in allocation:
            if tier.recipients <= 0:
                return False, f"Tier {tier.tier} has invalid recipient count: {tier.recipients}"
            if tier.tokens_per_user <= 0:
                return False, f"Tier {tier.tier} has invalid tokens per user: {tier.tokens_per_user}"
            if tier.total_tokens <= 0:
                return False, f"Tier {tier.tier} has invalid total tokens: {tier.total_tokens}"
        
        # Validate calculation consistency
        for tier in allocation:
            expected_total = round(tier.tokens_per_user * tier.recipients, 1)
            if abs(tier.total_tokens - expected_total) > 0.1:
                return False, f"Tier {tier.tier} total tokens calculation inconsistent: expected {expected_total}, got {tier.total_tokens}"
            
            expected_percent = round((tier.total_tokens / self.token_config.total_supply) * 100, 4)
            if abs(tier.percent_of_supply - expected_percent) > 0.0001:
                return False, f"Tier {tier.tier} percent of supply calculation inconsistent: expected {expected_percent}, got {tier.percent_of_supply}"
            
            expected_value = round(tier.tokens_per_user * self.token_config.token_price, 2)
            if abs(tier.est_value_per_user - expected_value) > 0.01:
                return False, f"Tier {tier.tier} estimated value calculation inconsistent: expected {expected_value}, got {tier.est_value_per_user}"
        
        return True, "All constraints satisfied"
    
    def optimize_distribution(
        self, 
        allocation: List[TierAllocation], 
        min_users: int, 
        max_users: int, 
        min_allocation: float
    ) -> List[TierAllocation]:
        """
        Optimize the distribution to better satisfy constraints within user count ranges.
        
        Args:
            allocation: Initial allocation to optimize
            min_users: Minimum total users constraint
            max_users: Maximum total users constraint
            min_allocation: Minimum tokens per user constraint
            
        Returns:
            Optimized allocation that better satisfies constraints
        """
        if not allocation:
            return allocation
        
        # Create a copy to avoid modifying the original
        optimized = [
            TierAllocation(
                tier=tier.tier,
                user_category=tier.user_category,
                recipients=tier.recipients,
                tokens_per_user=tier.tokens_per_user,
                total_tokens=tier.total_tokens,
                percent_of_supply=tier.percent_of_supply,
                est_value_per_user=tier.est_value_per_user,
                selection_criteria=tier.selection_criteria
            ) for tier in allocation
        ]
        
        # Sort by tier number for easier processing
        optimized.sort(key=lambda x: x.tier)
        
        # Calculate current totals
        current_total_users = sum(tier.recipients for tier in optimized)
        current_total_tokens = sum(tier.total_tokens for tier in optimized)
        
        # Check if we need to adjust user distribution to fit within constraints
        if current_total_users < min_users or current_total_users > max_users:
            # Calculate target user count within the range
            target_users = min(max_users, max(min_users, (min_users + max_users) // 2))
            
            # Tier 1 is fixed at 2000 users
            tier_1 = next(tier for tier in optimized if tier.tier == 1)
            remaining_target_users = target_users - 2000
            
            # Get remaining tiers (2-N)
            remaining_tiers = [tier for tier in optimized if tier.tier > 1]
            
            if remaining_tiers and remaining_target_users > 0:
                # Calculate total tokens available for remaining tiers
                tier_1_tokens = tier_1.total_tokens
                remaining_tokens = self.token_config.airdrop_allocation - tier_1_tokens
                tokens_per_remaining_tier = remaining_tokens / len(remaining_tiers)
                
                # Redistribute users among remaining tiers while maintaining descending tokens per user
                # Start with a reasonable tokens per user for tier 2
                tier_2_base_tokens = tier_1.tokens_per_user * 0.6
                
                # Calculate tokens per user for each remaining tier (descending)
                for i, tier in enumerate(remaining_tiers):
                    # Decrease tokens per user by 20% for each subsequent tier
                    tier.tokens_per_user = round(tier_2_base_tokens * (0.8 ** i), 1)
                    
                    # Ensure minimum allocation constraint is met
                    if tier.tokens_per_user < min_allocation:
                        tier.tokens_per_user = min_allocation
                    
                    # Calculate users needed for this tier based on equal token allocation
                    tier.recipients = max(1000, int(tokens_per_remaining_tier / tier.tokens_per_user))
                
                # Adjust user counts to fit within target
                current_remaining_users = sum(tier.recipients for tier in remaining_tiers)
                if current_remaining_users != remaining_target_users:
                    # Scale user counts proportionally
                    scale_factor = remaining_target_users / current_remaining_users
                    for tier in remaining_tiers:
                        tier.recipients = max(1000, int(tier.recipients * scale_factor))
                    
                    # Recalculate tokens per user based on adjusted user counts
                    for tier in remaining_tiers:
                        tier.tokens_per_user = round(tokens_per_remaining_tier / tier.recipients, 1)
                        
                        # Ensure minimum allocation constraint is still met
                        if tier.tokens_per_user < min_allocation:
                            # If we can't meet minimum allocation, reduce user count
                            tier.recipients = int(tokens_per_remaining_tier / min_allocation)
                            tier.tokens_per_user = min_allocation
        
        # Recalculate all derived values to ensure consistency
        for tier in optimized:
            tier.tokens_per_user = round(tier.tokens_per_user, 1)
            tier.total_tokens = round(tier.tokens_per_user * tier.recipients, 1)
            tier.percent_of_supply = round(tier.total_tokens / self.token_config.total_supply * 100, 4)
            tier.est_value_per_user = round(tier.tokens_per_user * self.token_config.token_price, 2)
        
        # Final adjustment to ensure total tokens is close to target
        total_tokens_after_optimization = sum(tier.total_tokens for tier in optimized)
        if abs(total_tokens_after_optimization - self.token_config.airdrop_allocation) > 10000:
            # Adjust the largest tier (usually tier 1) to compensate
            adjustment_needed = self.token_config.airdrop_allocation - total_tokens_after_optimization
            tier_1 = next(tier for tier in optimized if tier.tier == 1)
            
            # Adjust tier 1 tokens per user slightly
            tier_1.tokens_per_user = round(tier_1.tokens_per_user + (adjustment_needed / tier_1.recipients), 1)
            tier_1.total_tokens = round(tier_1.tokens_per_user * tier_1.recipients, 1)
            tier_1.percent_of_supply = round(tier_1.total_tokens / self.token_config.total_supply * 100, 4)
            tier_1.est_value_per_user = round(tier_1.tokens_per_user * self.token_config.token_price, 2)
        
        return optimized
    
    def _check_impossible_constraints(
        self, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        min_allocation: float
    ) -> Optional[str]:
        """
        Check for impossible constraint scenarios before attempting allocation.
        
        Returns:
            Error message if constraints are impossible, None if potentially feasible
        """
        # Check basic parameter validity
        if tiers < 4 or tiers > 10:
            return f"Tier count {tiers} is outside valid range [4, 10]"
        
        if min_users > max_users:
            return f"Minimum users {min_users} cannot be greater than maximum users {max_users}"
        
        if min_allocation <= 0:
            return f"Minimum allocation {min_allocation} must be positive"
        
        # Check if minimum users is too low (need at least 2000 for tier 1 + reasonable amounts for other tiers)
        min_required_users = 2000 + (tiers - 1) * 1000  # Tier 1 + 1000 minimum per other tier
        if max_users < min_required_users:
            return (f"Maximum users {max_users} is too low. Need at least {min_required_users} users "
                   f"for {tiers} tiers (2000 for Tier 1 + minimum 1000 per remaining tier)")
        
        # Check if minimum allocation is achievable given the constraints
        # More realistic estimate: tier 1 gets ~40%, remaining tiers share ~60%
        tier_1_allocation = self.token_config.airdrop_allocation * 0.4
        remaining_tokens = self.token_config.airdrop_allocation - tier_1_allocation
        remaining_tiers = tiers - 1
        
        if remaining_tiers > 0:
            # Calculate tokens per remaining tier
            tokens_per_remaining_tier = remaining_tokens / remaining_tiers
            
            # Estimate reasonable user distribution for remaining tiers
            # Use a more conservative estimate - assume lowest tier gets reasonable share
            max_users_for_remaining_tiers = max_users - 2000
            
            # Assume lowest tier gets at least 10% of remaining users
            min_users_for_lowest_tier = max(1000, int(max_users_for_remaining_tiers * 0.1))
            max_possible_tokens_per_user = tokens_per_remaining_tier / min_users_for_lowest_tier
            
            # Only flag as impossible if it's really impossible (with significant margin)
            if max_possible_tokens_per_user < min_allocation * 0.5:  # 50% margin for optimization
                return (f"Minimum allocation {min_allocation} is likely impossible to achieve. "
                       f"With {max_users} max users and {tiers} tiers, the lowest tier can only receive "
                       f"approximately {max_possible_tokens_per_user:.1f} tokens per user. "
                       f"Try reducing minimum allocation, increasing max users, or reducing tier count.")
        
        # Check if the user range is too restrictive
        if min_users > max_users * 0.95:  # Very narrow range
            return (f"User range [{min_users}, {max_users}] is too restrictive. "
                   f"Consider widening the range to allow for better optimization.")
        
        return None  # No impossible constraints detected