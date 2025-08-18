"""
Core allocation engine for calculating tier distributions.
"""

import logging
from typing import List, Tuple, Optional
from .models import TierAllocation, AllocationResult, TokenConfig


class AllocationEngine:
    """Handles the core business logic for calculating tier distributions."""
    
    # Minimum token restrictions
    MIN_TIER_1_TOKENS = 300.0  # Minimum tokens for Tier 1 users
    MIN_LOWEST_TIER_TOKENS = 20.0  # Minimum tokens for lowest tier users
    MIN_TIER_2_RATIO = 0.20  # Tier 2 tokens should be at least 1/4 of Tier 1 tokens
    MAX_TIER_2_USERS_RATIO = 5.0  # Tier 2 users should be at most 5x Tier 1 users
    MIN_TIER_2_USERS_RATIO = 2.0  # Tier 2 users should be at least 2x Tier 1 users
    
    # Optimization parameters
    DEFAULT_USER_SCALE_FACTOR = 0.4  # Each higher tier has 40% fewer users
    DEFAULT_TOKEN_MULTIPLIER = 3.0   # Each higher tier gets 3x more tokens per user
    OPTIMIZATION_TARGET_TOLERANCE = 0.05  # 5% tolerance for 5M target
    OPTIMIZATION_MAX_ITERATIONS = 50  # Increased maximum optimization iterations
    OPTIMIZATION_FINAL_TOLERANCE = 0.05  # 5% tolerance for final allocation (consistent with target tolerance)
    
    def __init__(self, token_config: TokenConfig = None, min_tier_1_tokens: float = None):
        """Initialize the allocation engine with token configuration."""
        self.token_config = token_config or TokenConfig()
        self.min_tier_1_tokens = min_tier_1_tokens or self.MIN_TIER_1_TOKENS
        self.logger = logging.getLogger(__name__)
    
    def _ensure_no_duplicates_decimal(self, tier_tokens_per_user: list, min_allocation: float) -> None:
        """
        Ensure no duplicate token amounts and proper ordering with decimal precision.
        
        Args:
            tier_tokens_per_user: List of token amounts per user for each tier (modified in place)
            min_allocation: Minimum allocation constraint
        """
        tiers = len(tier_tokens_per_user)
        # Check for duplicates and fix them
        for i in range(len(tier_tokens_per_user) - 1):
            current = tier_tokens_per_user[i]
            next_val = tier_tokens_per_user[i + 1]
            
            if current <= next_val:
                # Ensure current tier has more tokens than next tier
                if i == 0:  # Tier 1 should be 2x-3x more than Tier 2
                    tier_tokens_per_user[i] = self._round_to_decimal_based(next_val * 2.5)
                else:
                    # Other tiers should have clear differences - stronger for higher tier counts
                    if tiers >= 8:
                        multiplier = 1.8 if i <= tiers - 3 else 1.7  # Stronger for higher tiers
                    elif tiers >= 6:
                        multiplier = 1.7 if i <= tiers - 3 else 1.6
                    else:
                        multiplier = 1.6
                    tier_tokens_per_user[i] = self._round_to_decimal_based(next_val * multiplier)
    
    def _ensure_no_duplicates(self, tier_tokens_per_user: list, min_allocation: float) -> None:
        """
        Ensure no duplicate token amounts after rounding by adjusting values.
        
        Args:
            tier_tokens_per_user: List of token amounts per user for each tier (modified in place)
            min_allocation: Minimum allocation constraint
        """
        # Check for duplicates and fix them
        for i in range(len(tier_tokens_per_user) - 1):
            current = tier_tokens_per_user[i]
            next_val = tier_tokens_per_user[i + 1]
            
            if current <= next_val:
                # Ensure current tier has more tokens than next tier
                if next_val >= min_allocation:
                    # Increase current tier to be at least 1.5x more than next
                    tier_tokens_per_user[i] = self._round_to_decimal_based(next_val * 1.5)
                else:
                    # If next tier is at minimum, increase it slightly and adjust current
                    tier_tokens_per_user[i + 1] = max(min_allocation, next_val + 0.1)
                    tier_tokens_per_user[i] = self._round_to_decimal_based(tier_tokens_per_user[i + 1] * 1.5)
    
    def _round_to_decimal_based(self, value: float) -> float:
        """
        Round token amounts to 1 decimal place for flexibility.
        
        Args:
            value: The value to round
            
        Returns:
            Rounded value to 1 decimal place
        """
        if value <= 0:
            return 0.0
        
        # Round to 1 decimal place
        return round(value, 1)
    
    def _round_users_to_100_based(self, users: int) -> int:
        """
        Round user count to multiples of 100.
        
        Args:
            users: The user count to round
            
        Returns:
            Rounded user count as multiple of 100
        """
        if users <= 0:
            return 0
        
        # Round to nearest 100
        return max(100, int(round(users / 100)) * 100)
    
    def _round_users_to_1000_based(self, users: int) -> int:
        """
        Round user count to multiples of 1000.
        
        Args:
            users: The user count to round
            
        Returns:
            Rounded user count as multiple of 1000
        """
        if users <= 0:
            return 0
        
        # Round to nearest 1000
        return max(1000, int(round(users / 1000)) * 1000)
    
    def _round_users_based_on_tier_count(self, users: int, tier_count: int) -> int:
        """
        Round user count based on the number of tiers using floor values.
        
        Args:
            users: The user count to round
            tier_count: Number of tiers in the configuration
            
        Returns:
            Rounded user count based on tier count rules (floored to nearest 100)
        """
        if users <= 0:
            return 0
        
        # Always use floor-based rounding to nearest 100
        return max(100, int(users // 100) * 100)
    
    def calculate_optimized_allocation(
        self, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float,
        user_scale_factor: float = None,
        token_multiplier: float = None,
        tier_1_users: int = 2000
    ) -> AllocationResult:
        """
        Calculate optimal token distribution using exponential scaling approach.
        
        Args:
            tiers: Number of tiers (4-10)
            min_users: Minimum total users
            max_users: Maximum total users
            last_tier_allocation: Fixed token amount for last tier users
            user_scale_factor: Each higher tier has (1-scale_factor) fewer users (default: 0.4)
            token_multiplier: Each higher tier gets multiplier more tokens per user (default: 3.0)
            
        Returns:
            AllocationResult with tier allocations or error information
        """
        try:
            user_scale_factor = user_scale_factor or self.DEFAULT_USER_SCALE_FACTOR
            token_multiplier = token_multiplier or self.DEFAULT_TOKEN_MULTIPLIER
            
            self.logger.info(f"Starting optimized allocation calculation: {tiers} tiers, "
                           f"{min_users}-{max_users} users, last_tier_allocation={last_tier_allocation}, "
                           f"user_scale_factor={user_scale_factor}, token_multiplier={token_multiplier}")
            
            # Early validation for impossible constraint scenarios
            impossible_error = self._check_impossible_constraints(tiers, min_users, max_users, last_tier_allocation)
            if impossible_error:
                self.logger.warning(f"Impossible constraints detected: {impossible_error}")
                return AllocationResult(
                    tiers=[],
                    total_users=0,
                    total_tokens=0,
                    is_valid=False,
                    error_message=impossible_error
                )
            
            # Create optimized tier structure using exponential scaling
            tier_allocations = self._create_optimized_tier_structure(
                tiers, min_users, max_users, last_tier_allocation, 
                user_scale_factor, token_multiplier, tier_1_users
            )
            
            if not tier_allocations:
                return AllocationResult(
                    tiers=[],
                    total_users=0,
                    total_tokens=0,
                    is_valid=False,
                    error_message="Failed to create optimized tier structure with given constraints"
                )
            
            # Calculate totals
            total_users = sum(allocation.recipients for allocation in tier_allocations)
            total_tokens = sum(allocation.total_tokens for allocation in tier_allocations)
            
            # Validate constraints using the enhanced validation method
            is_valid, error_message = self.validate_constraints(
                tier_allocations, min_users, max_users, last_tier_allocation, tier_1_users
            )
            
            if not is_valid:
                # Return the allocation with error message but include tier details for debugging
                return AllocationResult(
                    tiers=tier_allocations,
                    total_users=total_users,
                    total_tokens=total_tokens,
                    is_valid=False,
                    error_message=f"Constraint validation failed: {error_message}. "
                                f"Try adjusting parameters: reduce minimum allocation, "
                                f"increase user range, or reduce tier count."
                )
            
            # Calculate efficiency metrics
            target_tokens = self.token_config.airdrop_allocation
            token_efficiency = (total_tokens / target_tokens) * 100
            token_buffer = abs(total_tokens - target_tokens)
            buffer_percentage = (token_buffer / target_tokens) * 100
            
            self.logger.info(f"Optimized allocation successful: {total_users} users, "
                           f"{total_tokens:.1f} tokens ({token_efficiency:.1f}% of target), "
                           f"buffer: {token_buffer:.1f} tokens ({buffer_percentage:.1f}%)")
            
            return AllocationResult(
                tiers=tier_allocations,
                total_users=total_users,
                total_tokens=total_tokens,
                is_valid=True,
                efficiency_metrics={
                    'token_efficiency': token_efficiency,
                    'token_buffer': token_buffer,
                    'buffer_percentage': buffer_percentage,
                    'user_scale_factor': user_scale_factor,
                    'token_multiplier': token_multiplier
                }
            )
            
        except Exception as e:
            self.logger.error(f"Error calculating optimized allocation: {str(e)}", exc_info=True)
            return AllocationResult(
                tiers=[],
                total_users=0,
                total_tokens=0,
                is_valid=False,
                error_message=f"Error calculating optimized allocation: {str(e)}"
            )

    def _calculate_initial_allocation_for_optimization(
        self, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float,
        user_scale_factor: float = None,
        token_multiplier: float = None,
        tier_1_users: int = 2000
    ) -> AllocationResult:
        """
        Calculate initial allocation for optimization, bypassing the 10% target constraint.
        This method is used by the optimization logic to get a starting point that can be adjusted.
        
        Args:
            tiers: Number of tiers (4-10)
            min_users: Minimum total users
            max_users: Maximum total users
            last_tier_allocation: Fixed token amount for last tier users
            user_scale_factor: Each higher tier has (1-scale_factor) fewer users (default: 0.4)
            token_multiplier: Each higher tier gets multiplier more tokens per user (default: 3.0)
            
        Returns:
            AllocationResult with tier allocations or error information
        """
        try:
            user_scale_factor = user_scale_factor or self.DEFAULT_USER_SCALE_FACTOR
            token_multiplier = token_multiplier or self.DEFAULT_TOKEN_MULTIPLIER
            
            self.logger.info(f"Starting initial allocation for optimization: {tiers} tiers, "
                           f"{min_users}-{max_users} users, last_tier_allocation={last_tier_allocation}, "
                           f"user_scale_factor={user_scale_factor}, token_multiplier={token_multiplier}")
            
            # Early validation for impossible constraint scenarios
            impossible_error = self._check_impossible_constraints(tiers, min_users, max_users, last_tier_allocation)
            if impossible_error:
                self.logger.warning(f"Impossible constraints detected: {impossible_error}")
                return AllocationResult(
                    tiers=[],
                    total_users=0,
                    total_tokens=0,
                    is_valid=False,
                    error_message=impossible_error
                )
            
            # Create optimized tier structure using exponential scaling
            tier_allocations = self._create_optimized_tier_structure(
                tiers, min_users, max_users, last_tier_allocation, 
                user_scale_factor, token_multiplier, tier_1_users
            )
            
            if not tier_allocations:
                return AllocationResult(
                    tiers=[],
                    total_users=0,
                    total_tokens=0,
                    is_valid=False,
                    error_message="Failed to create optimized tier structure with given constraints"
                )
            
            # Calculate totals
            total_users = sum(allocation.recipients for allocation in tier_allocations)
            total_tokens = sum(allocation.total_tokens for allocation in tier_allocations)
            
            # Validate constraints using the enhanced validation method, BUT SKIP the 10% target constraint
            is_valid, error_message = self._validate_constraints_for_optimization(
                tier_allocations, min_users, max_users, last_tier_allocation, tier_1_users
            )
            
            if not is_valid:
                # Return the allocation with error message but include tier details for debugging
                return AllocationResult(
                    tiers=tier_allocations,
                    total_users=total_users,
                    total_tokens=total_tokens,
                    is_valid=False,
                    error_message=f"Constraint validation failed: {error_message}. "
                                f"Try adjusting parameters: reduce minimum allocation, "
                                f"increase user range, or reduce tier count."
                )
            
            # Calculate efficiency metrics
            target_tokens = self.token_config.airdrop_allocation
            token_efficiency = (total_tokens / target_tokens) * 100
            token_buffer = abs(total_tokens - target_tokens)
            buffer_percentage = (token_buffer / target_tokens) * 100
            
            self.logger.info(f"Initial allocation for optimization successful: {total_users} users, "
                           f"{total_tokens:.1f} tokens ({token_efficiency:.1f}% of target), "
                           f"buffer: {token_buffer:.1f} tokens ({buffer_percentage:.1f}%)")
            
            return AllocationResult(
                tiers=tier_allocations,
                total_users=total_users,
                total_tokens=total_tokens,
                is_valid=True,
                efficiency_metrics={
                    'token_efficiency': token_efficiency,
                    'token_buffer': token_buffer,
                    'buffer_percentage': buffer_percentage,
                    'user_scale_factor': user_scale_factor,
                    'token_multiplier': token_multiplier
                }
            )
            
        except Exception as e:
            self.logger.error(f"Error calculating initial allocation for optimization: {str(e)}", exc_info=True)
            return AllocationResult(
                tiers=[],
                total_users=0,
                total_tokens=0,
                is_valid=False,
                error_message=f"Error calculating initial allocation for optimization: {str(e)}"
            )

    def calculate_allocation(
        self, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float
    ) -> AllocationResult:
        """
        Calculate optimal token distribution across tiers with dramatic differences.
        
        Args:
            tiers: Number of tiers (4-10)
            min_users: Minimum total users
            max_users: Maximum total users
            last_tier_allocation: Fixed token amount for last tier users
            
        Returns:
            AllocationResult with tier allocations or error information
        """
        try:
            self.logger.info(f"Starting dramatic tier allocation calculation: {tiers} tiers, "
                           f"{min_users}-{max_users} users, last_tier_allocation={last_tier_allocation}")
            
            # Early validation for impossible constraint scenarios
            impossible_error = self._check_impossible_constraints(tiers, min_users, max_users, last_tier_allocation)
            if impossible_error:
                self.logger.warning(f"Impossible constraints detected: {impossible_error}")
                return AllocationResult(
                    tiers=[],
                    total_users=0,
                    total_tokens=0,
                    is_valid=False,
                    error_message=impossible_error
                )
            
            # Create dramatic tier structure with thousand-based numbers
            tier_allocations = self._create_dramatic_tier_structure(tiers, min_users, max_users, last_tier_allocation)
            
            if not tier_allocations:
                return AllocationResult(
                    tiers=[],
                    total_users=0,
                    total_tokens=0,
                    is_valid=False,
                    error_message="Failed to create dramatic tier structure with given constraints"
                )
            
            # Calculate totals
            total_users = sum(allocation.recipients for allocation in tier_allocations)
            total_tokens = sum(allocation.total_tokens for allocation in tier_allocations)
            
            # Validate constraints using the enhanced validation method
            is_valid, error_message = self.validate_constraints(
                tier_allocations, min_users, max_users, last_tier_allocation, tier_1_users
            )
            
            if not is_valid:
                # Return the allocation with error message but include tier details for debugging
                return AllocationResult(
                    tiers=tier_allocations,
                    total_users=total_users,
                    total_tokens=total_tokens,
                    is_valid=False,
                    error_message=f"Constraint validation failed: {error_message}. "
                                f"Try adjusting parameters: reduce minimum allocation, "
                                f"increase user range, or reduce tier count."
                )
            
            self.logger.info(f"Dramatic tier allocation successful: {total_users} users, "
                           f"{total_tokens:.1f} tokens across {len(tier_allocations)} tiers")
            # Calculate efficiency metrics for dramatic tier allocation
            token_efficiency = (total_tokens / self.token_config.airdrop_allocation) * 100
            token_buffer = self.token_config.airdrop_allocation - total_tokens
            buffer_percentage = (token_buffer / self.token_config.airdrop_allocation) * 100
            
            return AllocationResult(
                tiers=tier_allocations,
                total_users=total_users,
                total_tokens=total_tokens,
                is_valid=True,
                efficiency_metrics={
                    'token_efficiency': token_efficiency,
                    'token_buffer': token_buffer,
                    'buffer_percentage': buffer_percentage,
                    'user_scale_factor': 0.4,  # Default for dramatic tier allocation
                    'token_multiplier': 3.0   # Default for dramatic tier allocation
                }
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
    
    def _create_optimized_tier_structure(
        self, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float,
        user_scale_factor: float,
        token_multiplier: float,
        tier_1_users: int = 2000
    ) -> List[TierAllocation]:
        """
        Create optimized tier structure using exponential scaling approach.
        Uses mathematical model for predictable and optimal distribution.
        
        Args:
            tiers: Number of tiers (4-10)
            min_users: Minimum total users
            max_users: Maximum total users
            last_tier_allocation: Fixed token amount for last tier users
            user_scale_factor: Each higher tier has (1-scale_factor) fewer users
            token_multiplier: Each higher tier gets multiplier more tokens per user
            
        Returns:
            List of TierAllocation objects with optimized distribution
        """
        target_allocation = self.token_config.airdrop_allocation
        
        # Step 1: Calculate target total users (middle of range for flexibility)
        target_total_users = (min_users + max_users) // 2
        
        # Step 2: Calculate user distribution using exponential scaling
        # Start with Tier 1 (highest value, fewest users)
        tier_users = [0] * tiers
        
        # Tier 1 user count (special group of most important users)
        tier_users[0] = tier_1_users  # Tier 1
        
        # Calculate remaining users for other tiers using geometric series
        remaining_users = target_total_users - tier_1_users
        remaining_tiers = tiers - 1
        
        if remaining_tiers > 0:
            # Calculate base for remaining tiers using geometric series
            # Total remaining users = base * (1 + r + r^2 + ... + r^(n-1)) where r = (1 - user_scale_factor)
            ratio = 1.0 - user_scale_factor
            if ratio != 1.0:
                geometric_sum = (1.0 - ratio**remaining_tiers) / (1.0 - ratio)
            else:
                geometric_sum = remaining_tiers
            
            base_users = max(1000, int(remaining_users / geometric_sum))
            tier_users[1] = base_users  # Tier 2
            
            # Apply exponential scaling for other tiers (higher tiers should have more users)
            for i in range(2, tiers):
                tier_users[i] = int(tier_users[i-1] / ratio)  # Divide to get more users for higher tiers
        
        # Note: Exponential scaling already applied above
        
        # Ensure minimum user counts and round appropriately
        for i in range(tiers):
            if i == 0:  # Tier 1 uses the specified value
                tier_users[i] = self._round_users_to_100_based(max(100, tier_users[i]))
            else:
                tier_users[i] = self._round_users_to_1000_based(max(1000, tier_users[i]))
        
        # Ensure Tier 2 has more users than Tier 1
        if tiers >= 2 and tier_users[1] <= tier_users[0]:
            tier_users[1] = self._round_users_to_1000_based(tier_users[0] + 1000)
        
        # Ensure Tier 2 users are not more than 5x Tier 1 users
        if tiers >= 2:
            max_tier_2_users = int(tier_users[0] * self.MAX_TIER_2_USERS_RATIO)
            if tier_users[1] > max_tier_2_users:
                tier_users[1] = self._round_users_to_1000_based(max_tier_2_users)
            
            # Ensure Tier 2 users are at least 2x Tier 1 users
            min_tier_2_users = int(tier_users[0] * self.MIN_TIER_2_USERS_RATIO)
            if tier_users[1] < min_tier_2_users:
                tier_users[1] = self._round_users_to_1000_based(min_tier_2_users)
        
        # Adjust total to fit within constraints (preserve Tier 1 at specified value)
        current_total = sum(tier_users)
        if current_total < min_users or current_total > max_users:
            # Scale only tiers 2+ to preserve Tier 1 constraint
            current_tiers_2_plus = sum(tier_users[1:])
            target_tiers_2_plus = target_total_users - tier_1_users
            if current_tiers_2_plus > 0:
                scale_factor = target_tiers_2_plus / current_tiers_2_plus
                for i in range(1, tiers):  # Skip Tier 1
                    scaled_users = int(tier_users[i] * scale_factor)
                    tier_users[i] = self._round_users_to_1000_based(max(1000, scaled_users))
        
        # Ensure Tier 2 has more users than Tier 1 (after scaling)
        if tiers >= 2 and tier_users[1] <= tier_users[0]:
            tier_users[1] = self._round_users_to_1000_based(tier_users[0] + 500)
        
        # Ensure Tier 2 users are not more than 5x Tier 1 users (after scaling)
        if tiers >= 2:
            max_tier_2_users = int(tier_users[0] * self.MAX_TIER_2_USERS_RATIO)
            if tier_users[1] > max_tier_2_users:
                tier_users[1] = self._round_users_to_1000_based(max_tier_2_users)
            
            # Ensure Tier 2 users are at least 2x Tier 1 users (after scaling)
            min_tier_2_users = int(tier_users[0] * self.MIN_TIER_2_USERS_RATIO)
            if tier_users[1] < min_tier_2_users:
                tier_users[1] = self._round_users_to_1000_based(min_tier_2_users)
        
        # Step 3: Calculate token distribution using exponential scaling
        # Start with the lowest tier (fixed allocation) and work backwards
        tier_tokens = [0.0] * tiers
        tier_tokens[tiers - 1] = last_tier_allocation  # Last tier gets fixed allocation
        
        # Apply exponential token scaling backwards
        for i in range(tiers - 2, -1, -1):
            tier_tokens[i] = max(tier_tokens[i + 1] * token_multiplier, last_tier_allocation * (token_multiplier ** (tiers - 1 - i)))
        
        # Step 4: Calculate current total and adjust to hit target
        current_total_tokens = sum(tier_tokens[i] * tier_users[i] for i in range(tiers))
        
        if current_total_tokens > 0:
            # Apply scaling factor to hit target allocation
            scale_factor = target_allocation / current_total_tokens
            
            # Apply scaling while maintaining fixed allocation for last tier
            for i in range(tiers):
                if i == tiers - 1:  # Preserve exact fixed allocation
                    scaled_tokens = last_tier_allocation
                else:
                    scaled_tokens = tier_tokens[i] * scale_factor
                
                # Apply minimum constraints
                if i == 0:  # Tier 1 minimum
                    scaled_tokens = max(scaled_tokens, self.min_tier_1_tokens)
                
                tier_tokens[i] = self._round_to_decimal_based(scaled_tokens)
        
        # Step 5: Ensure tier relationships are maintained after scaling
        # Work backwards to ensure proper ordering
        for i in range(tiers - 2, -1, -1):
            if tier_tokens[i] <= tier_tokens[i + 1]:
                # Ensure current tier has more tokens than next tier
                if i == 0:  # Tier 1 should be 2x-3x more than Tier 2
                    min_multiplier = 2.0
                    max_multiplier = 3.0
                elif i <= 2:  # Tiers 2-3 should have clear differences
                    min_multiplier = 1.5
                    max_multiplier = 2.5
                else:  # Lower tiers can have smaller differences
                    min_multiplier = 1.2
                    max_multiplier = 1.8
                
                required_min = tier_tokens[i + 1] * min_multiplier
                required_max = tier_tokens[i + 1] * max_multiplier
                
                if tier_tokens[i] < required_min:
                    tier_tokens[i] = self._round_to_decimal_based(required_min)
                elif tier_tokens[i] > required_max:
                    tier_tokens[i] = self._round_to_decimal_based(required_max)
        
        # Step 6: Ensure Tier 1 minimum and Tier 2 ratio
        if tier_tokens[0] < self.min_tier_1_tokens:
            tier_tokens[0] = self._round_to_decimal_based(self.min_tier_1_tokens)
        
        if tiers >= 2:
            min_tier_2 = tier_tokens[0] * self.MIN_TIER_2_RATIO
            if tier_tokens[1] < min_tier_2:
                tier_tokens[1] = self._round_to_decimal_based(min_tier_2)
                
                # Re-check ordering after adjusting Tier 2
                if tier_tokens[1] >= tier_tokens[0]:
                    tier_tokens[0] = self._round_to_decimal_based(tier_tokens[1] * 2.5)
        
        # Step 7: Create TierAllocation objects
        tier_allocations = []
        for i in range(tiers):
            tier_num = i + 1
            tokens_per_user = tier_tokens[i]
            users = tier_users[i]
            
            total_tokens = round(tokens_per_user * users, 1)
            
            tier_allocation = TierAllocation(
                tier=tier_num,
                user_category=self._get_tier_category(tier_num, tiers),
                recipients=users,
                tokens_per_user=tokens_per_user,
                total_tokens=total_tokens,
                percent_of_supply=round(total_tokens / self.token_config.total_supply * 100, 4),
                est_value_per_user=round(tokens_per_user * self.token_config.token_price, 2),
                selection_criteria=self._get_tier_criteria(tier_num, tiers)
            )
            tier_allocations.append(tier_allocation)
        
        # Step 8: Handle remaining tokens allocation
        current_total_tokens = sum(t.total_tokens for t in tier_allocations)
        remaining_tokens = target_allocation - current_total_tokens
        
        # Only handle if remaining tokens > 2000 (new requirement)
        if remaining_tokens > 2000:
            # Add remaining tokens to the lowest tier (last tier)
            lowest_tier = tier_allocations[-1]
            # Calculate how many additional users to add based on lowest tier's token amount
            tokens_per_user = lowest_tier.tokens_per_user
            if tokens_per_user > 0:
                additional_users = int(remaining_tokens // tokens_per_user)
                
                if additional_users > 0:
                    # Round to nearest 1000 users (new requirement)
                    additional_users_rounded = self._round_users_to_1000_based(additional_users)
                    
                    if additional_users_rounded > 0:
                        # Add the additional users to the lowest tier
                        lowest_tier.recipients += additional_users_rounded
                        lowest_tier.total_tokens = round(lowest_tier.tokens_per_user * lowest_tier.recipients, 1)
                        lowest_tier.percent_of_supply = round(lowest_tier.total_tokens / self.token_config.total_supply * 100, 4)
                        
                        self.logger.info(f"Added {additional_users_rounded} users to lowest tier to utilize {remaining_tokens:.1f} remaining tokens")
                    
                    # Update the remaining tokens
                    remaining_tokens -= additional_users_rounded * lowest_tier.tokens_per_user
            
            # Ensure remaining tokens are less than 2000 (100 users * 20 tokens minimum)
            if remaining_tokens >= 2000:
                # This should not happen with proper calculation, but add safeguard
                self.logger.warning(f"Remaining tokens {remaining_tokens} exceed 2000 threshold")
        
        return tier_allocations

    def _create_dramatic_tier_structure(
        self, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float
    ) -> List[TierAllocation]:
        """
        Create dramatic tier structure with thousand-based numbers.
        Tier 1 has fewer users but more tokens per user than higher tiers.
        
        Args:
            tiers: Number of tiers (4-10)
            min_users: Minimum total users
            max_users: Maximum total users
            last_tier_allocation: Fixed token amount for last tier users (highest tier number)
            
        Returns:
            List of TierAllocation objects with dramatic differences
        """
        target_allocation = self.token_config.airdrop_allocation
        
        # Step 1: Create user distribution - Tier 1 is FIXED at 2000 users
        # Target total users - prefer min_users values for better convergence
        range_size = max_users - min_users
        
        # Prefer min-users values: target 30% into the range for better convergence
        target_total_users = min(max_users, max(min_users, min_users + range_size * 0.3))
        
        # For very constrained ranges, use a more conservative approach
        if range_size < 10000:
            target_total_users = min_users + (range_size // 3)  # Target closer to min
        elif range_size < 20000:
            target_total_users = min_users + (range_size // 2)  # Target middle-low
        
        # Tier 1 is always 2000 users (special group of most important users)
        tier_user_counts = [2000]
        
        # Calculate remaining users for other tiers
        remaining_users = target_total_users - 2000
        remaining_tiers = tiers - 1
        
        if remaining_tiers > 0:
            # Distribute remaining users across tiers 2-N using progressive distribution
            # Ensure each tier has strictly more users than the previous one
            
            # Set maximum limits for Tier 2 based on tier count
            if tiers <= 4:
                max_tier_2 = 8000  # Much smaller for 4 tiers
            elif tiers <= 6:
                max_tier_2 = 6000  # Smaller for 6 tiers
            elif tiers <= 8:
                max_tier_2 = 4000  # Much smaller for 8 tiers
            else:
                max_tier_2 = 3000  # Smallest for 10+ tiers
            
            # Calculate remaining users after Tier 1
            remaining_for_tiers_2_plus = remaining_users
            
            # Use progressive distribution: each tier gets progressively more users
            # Start with a smaller Tier 2 and increase progressively
            
            if tiers <= 4:
                # For 4 tiers: Start with smaller Tier 2 and increase progressively
                # Use base multiplier approach: Tier 2 = base, Tier 3 = base * 1.5, Tier 4 = base * 2.2
                # Sum = base * (1 + 1.5 + 2.2) = base * 4.7
                sum_multiplier = 4.7
                base_tier_2 = min(max_tier_2, int(remaining_for_tiers_2_plus / sum_multiplier))
                
                tier_2_users = base_tier_2
                tier_3_users = int(base_tier_2 * 1.5)
                tier_4_users = remaining_for_tiers_2_plus - tier_2_users - tier_3_users
                
                # Ensure Tier 4 > Tier 3
                if tier_4_users <= tier_3_users:
                    tier_4_users = tier_3_users + 1000
                    # Adjust Tier 2 if needed
                    if tier_2_users + tier_3_users + tier_4_users > remaining_for_tiers_2_plus:
                        tier_2_users = max(1000, remaining_for_tiers_2_plus - tier_3_users - tier_4_users)
                
                tier_user_counts.extend([
                    self._round_users_to_1000_based(tier_2_users),
                    self._round_users_to_1000_based(tier_3_users),
                    self._round_users_to_1000_based(tier_4_users)
                ])
                    
            elif tiers <= 6:
                # For 6 tiers: Progressive distribution with increasing multipliers
                # Tier 2 = base, Tier 3 = base * 1.3, Tier 4 = base * 1.6, Tier 5 = base * 1.9, Tier 6 = base * 2.3
                # Sum = base * (1 + 1.3 + 1.6 + 1.9 + 2.3) = base * 8.1
                sum_multiplier = 8.1
                base_tier_2 = min(max_tier_2, int(remaining_for_tiers_2_plus / sum_multiplier))
                
                tier_2_users = base_tier_2
                tier_3_users = int(base_tier_2 * 1.3)
                tier_4_users = int(base_tier_2 * 1.6)
                tier_5_users = int(base_tier_2 * 1.9)
                tier_6_users = remaining_for_tiers_2_plus - tier_2_users - tier_3_users - tier_4_users - tier_5_users
                
                # Ensure Tier 6 > Tier 5
                if tier_6_users <= tier_5_users:
                    tier_6_users = tier_5_users + 1000
                    # Adjust other tiers if needed
                    while tier_2_users + tier_3_users + tier_4_users + tier_5_users + tier_6_users > remaining_for_tiers_2_plus:
                        if tier_2_users > 1000:
                            tier_2_users -= 1000
                        else:
                            break
                
                if tiers >= 8:
                    tier_user_counts.extend([
                        self._round_users_to_1000_based(tier_2_users),
                        self._round_users_to_1000_based(tier_3_users),
                        self._round_users_to_1000_based(tier_4_users),
                        self._round_users_to_1000_based(tier_5_users),
                        self._round_users_to_1000_based(tier_6_users)
                    ])
                else:
                    tier_user_counts.extend([
                        self._round_users_to_1000_based(tier_2_users),
                        self._round_users_to_1000_based(tier_3_users),
                        self._round_users_to_1000_based(tier_4_users),
                        self._round_users_to_1000_based(tier_5_users),
                        self._round_users_to_1000_based(tier_6_users)
                    ])
                    
            else:
                # For 8+ tiers: Progressive distribution with careful scaling
                # Tier 2 = base, Tier 3 = base * 1.2, Tier 4 = base * 1.4, Tier 5 = base * 1.6, 
                # Tier 6 = base * 1.8, Tier 7 = base * 2.0, Tier 8 = base * 2.3, Tier 9 = base * 2.6, Tier 10 = base * 3.0
                # Sum for 8 tiers = base * (1 + 1.2 + 1.4 + 1.6 + 1.8 + 2.0 + 2.3) = base * 11.3
                # Sum for 10 tiers = base * (1 + 1.2 + 1.4 + 1.6 + 1.8 + 2.0 + 2.3 + 2.6 + 3.0) = base * 16.9
                
                if tiers == 8:
                    sum_multiplier = 11.3
                else:  # 10 tiers
                    sum_multiplier = 16.9
                    
                base_tier_2 = min(max_tier_2, int(remaining_for_tiers_2_plus / sum_multiplier))
                
                tier_2_users = base_tier_2
                tier_3_users = int(base_tier_2 * 1.2)
                tier_4_users = int(base_tier_2 * 1.4)
                tier_5_users = int(base_tier_2 * 1.6)
                tier_6_users = int(base_tier_2 * 1.8)
                tier_7_users = int(base_tier_2 * 2.0)
                
                if tiers == 8:
                    tier_8_users = remaining_for_tiers_2_plus - tier_2_users - tier_3_users - tier_4_users - tier_5_users - tier_6_users - tier_7_users
                    
                    # Ensure Tier 8 > Tier 7
                    if tier_8_users <= tier_7_users:
                        tier_8_users = tier_7_users + 100
                        # Adjust other tiers if needed
                        while tier_2_users + tier_3_users + tier_4_users + tier_5_users + tier_6_users + tier_7_users + tier_8_users > remaining_for_tiers_2_plus:
                            if tier_2_users > 100:
                                tier_2_users -= 100
                            else:
                                break
                    
                    tier_user_counts.extend([
                        self._round_users_to_1000_based(tier_2_users),
                        self._round_users_to_1000_based(tier_3_users),
                        self._round_users_to_1000_based(tier_4_users),
                        self._round_users_to_1000_based(tier_5_users),
                        self._round_users_to_1000_based(tier_6_users),
                        self._round_users_to_1000_based(tier_7_users),
                        self._round_users_to_1000_based(tier_8_users)
                    ])
                else:  # 10 tiers
                    tier_8_users = int(base_tier_2 * 2.3)
                    tier_9_users = int(base_tier_2 * 2.6)
                    tier_10_users = remaining_for_tiers_2_plus - tier_2_users - tier_3_users - tier_4_users - tier_5_users - tier_6_users - tier_7_users - tier_8_users - tier_9_users
                    
                    # Ensure Tier 10 > Tier 9
                    if tier_10_users <= tier_9_users:
                        tier_10_users = tier_9_users + 100
                        # Adjust other tiers if needed
                        while tier_2_users + tier_3_users + tier_4_users + tier_5_users + tier_6_users + tier_7_users + tier_8_users + tier_9_users + tier_10_users > remaining_for_tiers_2_plus:
                            if tier_2_users > 100:
                                tier_2_users -= 100
                            else:
                                break
                    
                    tier_user_counts.extend([
                        self._round_users_to_1000_based(tier_2_users),
                        self._round_users_to_1000_based(tier_3_users),
                        self._round_users_to_1000_based(tier_4_users),
                        self._round_users_to_1000_based(tier_5_users),
                        self._round_users_to_1000_based(tier_6_users),
                        self._round_users_to_1000_based(tier_7_users),
                        self._round_users_to_1000_based(tier_8_users),
                        self._round_users_to_1000_based(tier_9_users),
                        self._round_users_to_1000_based(tier_10_users)
                    ])
        
        # Adjust if total doesn't fit within range
        total_users = sum(tier_user_counts)
        if total_users < min_users or total_users > max_users:
            # Scale remaining tiers (keep Tier 1 at 2000)
            target_remaining = min(max_users - 2000, max(min_users - 2000, remaining_users))
            current_remaining = sum(tier_user_counts[1:])
            
            if current_remaining > 0:
                scale_factor = target_remaining / current_remaining
                for i in range(1, len(tier_user_counts)):
                    scaled_users = int(tier_user_counts[i] * scale_factor)
                    tier_user_counts[i] = self._round_users_to_1000_based(max(1000, scaled_users))
        
        # Final adjustment to ensure within range
        total_users = sum(tier_user_counts)
        if total_users < min_users:
            # Add users to higher tiers to reach minimum
            deficit = min_users - total_users
            # Distribute deficit proportionally to higher tiers (not Tier 1)
            increment = 100 if tiers >= 8 else 1000  # Use smaller increments for higher tier counts
            for i in range(len(tier_user_counts) - 1, 0, -1):  # Start from last tier, skip Tier 1
                if deficit <= 0:
                    break
                addition = min(deficit, increment)
                tier_user_counts[i] += addition
                deficit -= addition
        
        # Step 2: Calculate tokens per user with optimized budget distribution
        total_users = sum(tier_user_counts)
        tier_tokens_per_user = [0.0] * tiers
        
        # Use a more balanced approach: calculate target average first
        target_average_tokens = target_allocation / total_users
        
        # Start with the highest tier getting the fixed allocation amount
        # Use the user's requested amount directly, ignoring minimum constraints
        tier_tokens_per_user[tiers - 1] = float(last_tier_allocation)
        
        # Calculate progressive multipliers based on tier position
        # Use more conservative progression for higher tier counts to avoid overshooting
        for i in range(tiers - 2, -1, -1):
            tier_position = i + 1  # Convert to 1-based tier number
            if tier_position == 1:
                # Tier 1 should be significantly higher - ensure minimum 500 tokens
                base_multiplier = 3.5  # Reduced from 4.0
            elif tier_position == 2:
                # Tier 2 should be at least 20% of Tier 1 but significantly less
                if tiers >= 10:
                    base_multiplier = 1.6  # More conservative for 10 tiers
                elif tiers >= 8:
                    base_multiplier = 1.7  # More conservative for 8+ tiers
                else:
                    base_multiplier = 1.9 if tiers <= 4 else 1.8  # Reduced for all cases
            elif tier_position == 3:
                # Tier 3 should have clear difference from Tier 4
                if tiers >= 10:
                    base_multiplier = 1.4  # More conservative for 10 tiers
                elif tiers >= 8:
                    base_multiplier = 1.45  # More conservative for 8+ tiers
                else:
                    base_multiplier = 1.6 if tiers <= 4 else 1.5  # Reduced for all cases
            elif tier_position <= tiers - 3:
                # Middle tiers need clear differences
                if tiers >= 10:
                    base_multiplier = 1.3  # More conservative for 10 tiers
                elif tiers >= 8:
                    base_multiplier = 1.35  # More conservative for 8+ tiers
                else:
                    base_multiplier = 1.4 if tiers <= 4 else 1.35  # Reduced for all cases
            else:
                # Tiers just above the lowest - conservative for high tier counts
                if tiers >= 10:
                    base_multiplier = 1.2  # Very conservative for 10 tiers
                elif tiers >= 8:
                    base_multiplier = 1.25  # More conservative for 8+ tiers
                else:
                    base_multiplier = 1.3
            
            tier_tokens_per_user[i] = tier_tokens_per_user[i + 1] * base_multiplier
        
        # Calculate current total and adjust to match target
        current_total = sum(tier_tokens_per_user[i] * tier_user_counts[i] for i in range(tiers))
        
        if current_total > 0:
            # Apply scaling factor to get closer to target, but be more conservative for higher tier counts
            scale_factor = target_allocation / current_total
            if tiers >= 10:
                # For very high tier counts, use very dampened scaling to avoid overshooting
                scale_factor = 1.0 + (scale_factor - 1.0) * 0.15
            elif tiers > 4:
                # For higher tier counts, use dampened scaling to avoid overshooting
                scale_factor = 1.0 + (scale_factor - 1.0) * 0.3
            
            # Apply scaling with limits to maintain tier relationships
            for i in range(tiers):
                scaled_tokens = tier_tokens_per_user[i] * scale_factor
                
                # Ensure fixed allocation requirement is met EXACTLY for last tier
                if i == tiers - 1:  # Lowest tier
                    scaled_tokens = float(last_tier_allocation)  # Preserve exact fixed allocation
                elif i == 0:  # Tier 1
                    scaled_tokens = max(scaled_tokens, self.min_tier_1_tokens)
                
                tier_tokens_per_user[i] = self._round_to_decimal_based(scaled_tokens)
        
        # Ensure Tier 1 is 2x-3x more than Tier 2
        if tiers >= 2:
            tier_2_tokens = tier_tokens_per_user[1]
            min_tier_1_tokens = max(tier_2_tokens * 2.0, self.min_tier_1_tokens)
            max_tier_1_tokens = max(tier_2_tokens * 3.0, self.min_tier_1_tokens)
            
            if tier_tokens_per_user[0] < min_tier_1_tokens:
                tier_tokens_per_user[0] = self._round_to_decimal_based(min_tier_1_tokens)
            elif tier_tokens_per_user[0] > max_tier_1_tokens:
                tier_tokens_per_user[0] = self._round_to_decimal_based(max_tier_1_tokens)
        
        # Round all to 1 decimal place
        for i in range(tiers):
            tier_tokens_per_user[i] = self._round_to_decimal_based(tier_tokens_per_user[i])
        
        # Final optimization: iterative refinement to get closer to target
        max_iterations = 8
        for iteration in range(max_iterations):
            current_total = sum(tier_tokens_per_user[i] * tier_user_counts[i] for i in range(tiers))
            deviation = abs(current_total - target_allocation)
            
            # Stop if we're within 2% of target or improvement is minimal
            if deviation < target_allocation * 0.02:
                break
            
            # Calculate scaling factor with adaptive damping
            raw_scale_factor = target_allocation / current_total
            if iteration < 3:
                # Early iterations: be more aggressive
                scale_factor = 1.0 + (raw_scale_factor - 1.0) * 0.7
            else:
                # Later iterations: be more conservative
                scale_factor = 1.0 + (raw_scale_factor - 1.0) * 0.3
            
            # Apply gentle scaling to maintain relationships
            for i in range(tiers):
                old_value = tier_tokens_per_user[i]
                new_value = old_value * scale_factor
                
                # Apply constraints
                if i == 0:  # Tier 1
                    new_value = max(new_value, self.min_tier_1_tokens)
                    if tiers >= 2:
                        min_val = tier_tokens_per_user[1] * 2.0
                        max_val = tier_tokens_per_user[1] * 3.0
                        new_value = max(min_val, min(max_val, new_value))
                elif i == tiers - 1:  # Lowest tier
                    new_value = float(last_tier_allocation)  # Preserve exact fixed allocation
                elif i == 1 and tiers >= 2:  # Tier 2
                    min_val = tier_tokens_per_user[0] * self.MIN_TIER_2_RATIO
                    new_value = max(new_value, min_val)
                
                tier_tokens_per_user[i] = self._round_to_decimal_based(new_value)
            
            # CRITICAL: Re-enforce ordering after iterative scaling to prevent tier inversion
            # Skip the last tier to preserve fixed allocation
            for i in range(len(tier_tokens_per_user) - 2):
                if tier_tokens_per_user[i] <= tier_tokens_per_user[i + 1]:
                    # Force minimum difference based on tier count
                    if tiers >= 10:
                        required_diff = max(tier_tokens_per_user[i + 1] * 0.25, 2.0)
                    elif tiers >= 8:
                        required_diff = max(tier_tokens_per_user[i + 1] * 0.2, 2.0)
                    else:
                        required_diff = tier_tokens_per_user[i + 1] * 0.15
                    
                    tier_tokens_per_user[i] = max(tier_tokens_per_user[i], tier_tokens_per_user[i + 1] + required_diff)
                    tier_tokens_per_user[i] = self._round_to_decimal_based(tier_tokens_per_user[i])
            
            # Break if total is getting worse or we've converged enough
            new_total = sum(tier_tokens_per_user[i] * tier_user_counts[i] for i in range(tiers))
            new_deviation = abs(new_total - target_allocation)
            if new_deviation >= deviation or new_deviation < target_allocation * 0.01:
                break
        
        # Ensure strict ordering first (each tier has more tokens than the next)
        # This is critical - must be done before duplicate fixing
        # Skip the last tier to preserve fixed allocation
        for i in range(len(tier_tokens_per_user) - 2):
            if tier_tokens_per_user[i] <= tier_tokens_per_user[i + 1]:
                # Force minimum difference - stronger for higher tier counts
                if tiers >= 10:
                    required_diff = max(tier_tokens_per_user[i + 1] * 0.3, 3.0)  # 30% or at least 3 tokens difference
                elif tiers >= 8:
                    required_diff = max(tier_tokens_per_user[i + 1] * 0.25, 5.0)  # 25% or at least 5 tokens difference
                elif tiers >= 6:
                    required_diff = max(tier_tokens_per_user[i + 1] * 0.2, 3.0)  # 20% or at least 3 tokens difference
                else:
                    required_diff = tier_tokens_per_user[i + 1] * 0.2  # 20% more than next tier
                
                tier_tokens_per_user[i] = max(tier_tokens_per_user[i], tier_tokens_per_user[i + 1] + required_diff)
                tier_tokens_per_user[i] = self._round_to_decimal_based(tier_tokens_per_user[i])
        
        # Then ensure no duplicates and proper ordering
        self._ensure_no_duplicates_decimal(tier_tokens_per_user, last_tier_allocation)
        
        # Final check: ensure Tier 1 meets minimum requirement
        if tier_tokens_per_user[0] < self.min_tier_1_tokens:
            # Just set Tier 1 to minimum and don't compensate (to avoid overshooting)
            tier_tokens_per_user[0] = self.min_tier_1_tokens
        
                
        # Ensure Tier 2 meets minimum ratio requirement
        if tiers >= 2:
            tier_1_tokens = tier_tokens_per_user[0]
            tier_2_tokens = tier_tokens_per_user[1]
            min_tier_2_tokens = tier_1_tokens * self.MIN_TIER_2_RATIO
            
            if tier_2_tokens < min_tier_2_tokens:
                tier_tokens_per_user[1] = self._round_to_decimal_based(min_tier_2_tokens)
                
                # Re-check for duplicates after adjusting Tier 2
                self._ensure_no_duplicates_decimal(tier_tokens_per_user, last_tier_allocation)
        
        # Step 5: Create TierAllocation objects
        tier_allocations = []
        for i in range(tiers):
            tier_num = i + 1
            tokens_per_user = tier_tokens_per_user[i]
            users = tier_user_counts[i]
            
            total_tokens = round(tokens_per_user * users, 1)
            
            tier_allocation = TierAllocation(
                tier=tier_num,
                user_category=self._get_tier_category(tier_num, tiers),
                recipients=users,
                tokens_per_user=tokens_per_user,
                total_tokens=total_tokens,
                percent_of_supply=round(total_tokens / self.token_config.total_supply * 100, 4),
                est_value_per_user=round(tokens_per_user * self.token_config.token_price, 2),
                selection_criteria=self._get_tier_criteria(tier_num, tiers)
            )
            tier_allocations.append(tier_allocation)
        
        # Handle remaining tokens: if unallocated > 2000, add users to lowest tier
        tier_allocations = self._handle_remaining_tokens(tier_allocations, target_allocation)
        
        return tier_allocations
    
    def _handle_remaining_tokens(self, tier_allocations: List[TierAllocation], target_allocation: float) -> List[TierAllocation]:
        """
        Handle remaining tokens by adding users to the lowest tier if unallocated > 2000.
        
        Args:
            tier_allocations: Current tier allocations
            target_allocation: Target total tokens (5,000,000)
            
        Returns:
            Updated tier allocations with remaining tokens distributed
        """
        current_total = sum(tier.total_tokens for tier in tier_allocations)
        remaining_tokens = target_allocation - current_total
        
        # Only handle if remaining tokens > 2000
        if remaining_tokens > 2000:
            # Find the lowest tier (highest tier number)
            lowest_tier = max(tier_allocations, key=lambda x: x.tier)
            
            # Calculate how many additional users to add based on lowest tier's token amount
            tokens_per_user = lowest_tier.tokens_per_user
            if tokens_per_user > 0:
                additional_users = int(remaining_tokens // tokens_per_user)
                
                if additional_users > 0:
                    # Add users to lowest tier, rounded to nearest 1000
                    additional_users_rounded = self._round_users_to_1000_based(additional_users)
                    lowest_tier.recipients += additional_users_rounded
                    lowest_tier.total_tokens = round(lowest_tier.tokens_per_user * lowest_tier.recipients, 1)
                    lowest_tier.percent_of_supply = round(lowest_tier.total_tokens / self.token_config.total_supply * 100, 4)
                    
                    self.logger.info(f"Added {additional_users_rounded} users to lowest tier to utilize {remaining_tokens:.1f} remaining tokens")
        
        return tier_allocations
    
    def _get_tier_category(self, tier_num: int, total_tiers: int) -> str:
        """Get the category description for a tier."""
        if tier_num == 1:
            return "Tier 1 - Highest Value Users"
        elif tier_num <= total_tiers // 3:
            return f"Tier {tier_num} - High Value Users"
        elif tier_num <= (2 * total_tiers) // 3:
            return f"Tier {tier_num} - Medium Value Users"
        else:
            return f"Tier {tier_num} - Standard Value Users"
    
    def _get_tier_criteria(self, tier_num: int, total_tiers: int) -> str:
        """Get the selection criteria description for a tier."""
        if tier_num == 1:
            return "Top contributors, early adopters, highest engagement"
        elif tier_num <= total_tiers // 3:
            return "High engagement users, significant contributors"
        elif tier_num <= (2 * total_tiers) // 3:
            return "Active users with moderate engagement"
        else:
            return "General community members, basic participation"
    
    def validate_constraints(
        self, 
        allocation: List[TierAllocation], 
        min_users: int = None, 
        max_users: int = None, 
        last_tier_allocation: float = None,
        tier_1_users: int = 2000
    ) -> Tuple[bool, str]:
        """
        Validate that all constraints are satisfied.
        
        Args:
            allocation: List of tier allocations to validate
            min_users: Minimum total users constraint (optional)
            max_users: Maximum total users constraint (optional)
            last_tier_allocation: Fixed token amount for last tier users (optional)
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not allocation:
            return False, "Empty allocation provided"
        
        # Check that Tier 1 exists and has exactly 2000 users
        tier_1 = next((tier for tier in allocation if tier.tier == 1), None)
        if not tier_1:
            return False, "Tier 1 allocation is missing"
        if tier_1.recipients != tier_1_users:
            return False, f"Tier 1 must have exactly {tier_1_users} users, got {tier_1.recipients}"
        
        # Check that total allocation is close to 5,000,000 tokens (within 10%)
        total_tokens = sum(tier.total_tokens for tier in allocation)
        tolerance = self.token_config.airdrop_allocation * 0.1  # 10% tolerance
        if abs(total_tokens - self.token_config.airdrop_allocation) > tolerance:
            return False, f"Total allocation {total_tokens} should be closer to target {self.token_config.airdrop_allocation} (within 10%)"
        
        # Check that user counts increase with tier number (Tier 1 < Tier 2 < Tier 3, etc.)
        # and tokens per user decrease with tier number (Tier 1 > Tier 2 > Tier 3, etc.)
        sorted_tiers = sorted(allocation, key=lambda x: x.tier)
        for i in range(len(sorted_tiers) - 1):
            current_tier = sorted_tiers[i]
            next_tier = sorted_tiers[i + 1]
            
            # Check user count progression: higher tier numbers should have more users
            if current_tier.recipients >= next_tier.recipients:
                return False, f"User count must increase with tier number: Tier {current_tier.tier} has {current_tier.recipients} users, Tier {next_tier.tier} has {next_tier.recipients} users"
            
            # Check token amount progression: higher tier numbers should have fewer tokens per user
            if current_tier.tokens_per_user <= next_tier.tokens_per_user:
                return False, f"Tokens per user must decrease with tier number: Tier {current_tier.tier} has {current_tier.tokens_per_user}, Tier {next_tier.tier} has {next_tier.tokens_per_user}"
            
            # Check for obvious differences (adjust based on tier position and total tiers)
            ratio = current_tier.tokens_per_user / next_tier.tokens_per_user
            total_tiers = len(allocation)
            
            if current_tier.tier == 1:
                min_ratio = 2.0  # Tier 1 should be at least 2x more than Tier 2
            elif current_tier.tier <= 3:
                min_ratio = 1.5  # Moderate differences for tiers 2-3
            elif current_tier.tier <= 5:
                min_ratio = 1.3  # Smaller differences for tiers 4-5
            elif current_tier.tier <= total_tiers - 2:
                # For middle tiers in high tier counts, be more flexible
                if total_tiers >= 10:
                    if current_tier.tier >= 6:  # Lower middle tiers for 10+ configurations
                        min_ratio = 1.05  # Very flexible for tiers 6-8 in 10-tier setups
                    else:
                        min_ratio = 1.1  # More flexible for 10+ tiers
                elif total_tiers >= 8:
                    if current_tier.tier >= 5:  # Lower middle tiers for 8+ configurations
                        min_ratio = 1.15  # Flexible for tiers 5-6 in 8-tier setups
                    else:
                        min_ratio = 1.2  # More flexible for 8+ tiers
                else:
                    min_ratio = 1.25  # Middle tiers for lower tier counts
            else:
                # For the very lowest tiers (last 2), be more flexible to allow convergence
                if total_tiers >= 10:
                    min_ratio = 1.02  # Extremely flexible for the lowest tiers in 10+ configurations
                else:
                    min_ratio = 1.05  # Much more flexible for the lowest tiers
                
            if ratio < min_ratio * 0.99:  # Allow 1% tolerance for floating point precision
                return False, f"Insufficient difference between tiers: Tier {current_tier.tier} ({current_tier.tokens_per_user}) should have at least {min_ratio}x more tokens than Tier {next_tier.tier} ({next_tier.tokens_per_user}), ratio is {ratio:.2f}"
        
        # Check that Tier 1 has exactly the specified number of users and other tiers are multiples of 100
        for tier in allocation:
            if tier.tier == 1:
                if tier.recipients != tier_1_users:
                    return False, f"Tier 1 must have exactly {tier_1_users} users, got {tier.recipients}"
            else:
                if tier.recipients % 100 != 0:
                    return False, f"Tier {tier.tier} user count {tier.recipients} must be multiple of 100"
        
        # Additional check: ensure overall dramatic differences
        if len(sorted_tiers) >= 2:
            first_tier = sorted_tiers[0]
            last_tier = sorted_tiers[-1]
            overall_ratio = first_tier.tokens_per_user / last_tier.tokens_per_user if last_tier.tokens_per_user > 0 else 0
            if overall_ratio < 2.0:  # Overall, Tier 1 should have at least 2x more than the highest tier
                return False, f"Insufficient overall difference: Tier 1 ({first_tier.tokens_per_user}) should have at least 2x more tokens than Tier {last_tier.tier} ({last_tier.tokens_per_user}), ratio is {overall_ratio:.2f}"
        
        # Check user count constraints if provided
        if min_users is not None or max_users is not None:
            total_users = sum(tier.recipients for tier in allocation)
            if min_users is not None and total_users < min_users:
                return False, f"Total users {total_users} is below minimum {min_users}"
            if max_users is not None and total_users > max_users:
                return False, f"Total users {total_users} exceeds maximum {max_users}"
        
        # Check fixed last tier allocation constraint if provided
        if last_tier_allocation is not None:
            lowest_tier = max(allocation, key=lambda x: x.tier)
            if lowest_tier.tokens_per_user < last_tier_allocation:
                return False, f"Lowest tier (Tier {lowest_tier.tier}) allocation {lowest_tier.tokens_per_user} is below required {last_tier_allocation}"
            # Allow some tolerance for optimization but require it to be close to the requested amount
            tolerance = 0.1  # 10% tolerance
            if abs(lowest_tier.tokens_per_user - last_tier_allocation) > last_tier_allocation * tolerance:
                return False, f"Lowest tier (Tier {lowest_tier.tier}) allocation {lowest_tier.tokens_per_user} should be close to requested {last_tier_allocation}"
        
        # Check new minimum token restrictions
        tier_1 = next((tier for tier in allocation if tier.tier == 1), None)
        if tier_1 and tier_1.tokens_per_user < self.min_tier_1_tokens:
            return False, f"Tier 1 allocation {tier_1.tokens_per_user} is below minimum requirement {self.min_tier_1_tokens}"
        
        # Check Tier 2 minimum ratio requirement
        if len(allocation) >= 2:
            tier_2 = next((tier for tier in allocation if tier.tier == 2), None)
            if tier_1 and tier_2:
                min_tier_2_tokens = tier_1.tokens_per_user * self.MIN_TIER_2_RATIO
                if tier_2.tokens_per_user < min_tier_2_tokens:
                    return False, f"Tier 2 allocation {tier_2.tokens_per_user} is below minimum ratio requirement (should be at least {min_tier_2_tokens:.1f}, which is {self.MIN_TIER_2_RATIO*100:.0f}% of Tier 1)"
                
                # Check Tier 2 user count maximum ratio requirement
                max_tier_2_users = int(tier_1.recipients * self.MAX_TIER_2_USERS_RATIO)
                if tier_2.recipients > max_tier_2_users:
                    return False, f"Tier 2 user count {tier_2.recipients} exceeds maximum ratio requirement (should be at most {max_tier_2_users}, which is {self.MAX_TIER_2_USERS_RATIO}x Tier 1 users)"
                
                # Check Tier 2 user count minimum ratio requirement
                min_tier_2_users = int(tier_1.recipients * self.MIN_TIER_2_USERS_RATIO)
                if tier_2.recipients < min_tier_2_users:
                    return False, f"Tier 2 user count {tier_2.recipients} is below minimum ratio requirement (should be at least {min_tier_2_users}, which is {self.MIN_TIER_2_USERS_RATIO}x Tier 1 users)"
        
        lowest_tier = max(allocation, key=lambda x: x.tier)
        # Use the provided minimum allocation instead of hardcoded minimum
        min_required = last_tier_allocation if last_tier_allocation is not None else self.MIN_LOWEST_TIER_TOKENS
        if lowest_tier.tokens_per_user < min_required:
            return False, f"Lowest tier (Tier {lowest_tier.tier}) allocation {lowest_tier.tokens_per_user} is below minimum requirement {min_required}"
        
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
            if abs(tier.percent_of_supply - expected_percent) > 0.001:  # Increased tolerance
                return False, f"Tier {tier.tier} percent of supply calculation inconsistent: expected {expected_percent}, got {tier.percent_of_supply}"
            
            expected_value = round(tier.tokens_per_user * self.token_config.token_price, 2)
            if abs(tier.est_value_per_user - expected_value) > 0.05:  # Increased tolerance
                return False, f"Tier {tier.tier} estimated value calculation inconsistent: expected {expected_value}, got {tier.est_value_per_user}"
        
        return True, "All constraints satisfied"
    
    def validate_constraints_collect_errors(
        self, 
        allocation: List[TierAllocation], 
        min_users: int = None, 
        max_users: int = None, 
        last_tier_allocation: float = None,
        tier_1_users: int = 2000
    ) -> Tuple[bool, List[str]]:
        """
        Validate that all constraints are satisfied and collect all errors.
        
        Args:
            allocation: List of tier allocations to validate
            min_users: Minimum total users constraint (optional)
            max_users: Maximum total users constraint (optional)
            last_tier_allocation: Fixed token amount for last tier users (optional)
            
        Returns:
            Tuple of (is_valid, error_messages_list)
        """
        errors = []
        
        if not allocation:
            errors.append("No allocation provided")
            return False, errors
        
        # Sort by tier number for validation
        sorted_tiers = sorted(allocation, key=lambda x: x.tier)
        
        # Check tier count is reasonable
        if len(sorted_tiers) < 2:
            errors.append("At least 2 tiers required")
        
        # Check tier numbering is sequential
        expected_tiers = list(range(1, len(sorted_tiers) + 1))
        actual_tiers = [tier.tier for tier in sorted_tiers]
        if actual_tiers != expected_tiers:
            errors.append(f"Tier numbering must be sequential: got {actual_tiers}, expected {expected_tiers}")
        
        # Check user count progression
        for i in range(len(sorted_tiers) - 1):
            current_tier = sorted_tiers[i]
            next_tier = sorted_tiers[i + 1]
            
            if current_tier.recipients >= next_tier.recipients:
                errors.append(f"User count must increase with tier number: Tier {current_tier.tier} has {current_tier.recipients} users, Tier {next_tier.tier} has {next_tier.recipients} users")
        
        # Check token amount progression
        for i in range(len(sorted_tiers) - 1):
            current_tier = sorted_tiers[i]
            next_tier = sorted_tiers[i + 1]
            
            if current_tier.tokens_per_user <= next_tier.tokens_per_user:
                errors.append(f"Tokens per user must decrease with tier number: Tier {current_tier.tier} has {current_tier.tokens_per_user}, Tier {next_tier.tier} has {next_tier.tokens_per_user}")
        
        # Check user count constraints
        total_users = sum(tier.recipients for tier in allocation)
        if min_users is not None and total_users < min_users:
            errors.append(f"Total users {total_users} is below minimum {min_users}")
        
        if max_users is not None and total_users > max_users:
            errors.append(f"Total users {total_users} exceeds maximum {max_users}")
        
        # Check fixed last tier allocation constraint if provided
        if last_tier_allocation is not None:
            lowest_tier = max(allocation, key=lambda x: x.tier)
            if lowest_tier.tokens_per_user < last_tier_allocation:
                errors.append(f"Lowest tier (Tier {lowest_tier.tier}) allocation {lowest_tier.tokens_per_user} is below required {last_tier_allocation}")
        
        # Check Tier 1 constraints
        tier_1 = next((tier for tier in allocation if tier.tier == 1), None)
        if tier_1:
            if tier_1.tokens_per_user < self.min_tier_1_tokens:
                errors.append(f"Tier 1 allocation {tier_1.tokens_per_user} is below minimum requirement {self.min_tier_1_tokens}")
            
            if tier_1.recipients != tier_1_users:
                errors.append(f"Tier 1 must have exactly {tier_1_users} users, got {tier_1.recipients}")
        
        # Check Tier 2 constraints
        if len(allocation) >= 2:
            tier_1 = next((tier for tier in allocation if tier.tier == 1), None)
            tier_2 = next((tier for tier in allocation if tier.tier == 2), None)
            if tier_1 and tier_2:
                # Token ratio constraint
                min_tier_2_tokens = tier_1.tokens_per_user * self.MIN_TIER_2_RATIO
                if tier_2.tokens_per_user < min_tier_2_tokens:
                    errors.append(f"Tier 2 allocation {tier_2.tokens_per_user} is below minimum ratio requirement (should be at least {min_tier_2_tokens:.1f}, which is {self.MIN_TIER_2_RATIO*100:.0f}% of Tier 1)")
                
                # User count maximum ratio constraint
                max_tier_2_users = int(tier_1.recipients * self.MAX_TIER_2_USERS_RATIO)
                if tier_2.recipients > max_tier_2_users:
                    errors.append(f"Tier 2 user count {tier_2.recipients} exceeds maximum ratio requirement (should be at most {max_tier_2_users}, which is {self.MAX_TIER_2_USERS_RATIO}x Tier 1 users)")
                
                # User count minimum ratio constraint
                min_tier_2_users = int(tier_1.recipients * self.MIN_TIER_2_USERS_RATIO)
                if tier_2.recipients < min_tier_2_users:
                    errors.append(f"Tier 2 user count {tier_2.recipients} is below minimum ratio requirement (should be at least {min_tier_2_users}, which is {self.MIN_TIER_2_USERS_RATIO}x Tier 1 users)")
        
        # Check total allocation is within tolerance
        total_tokens = sum(tier.total_tokens for tier in allocation)
        target_tokens = self.token_config.airdrop_allocation
        tolerance = 0.1  # 10% tolerance
        min_allowed = target_tokens * (1 - tolerance)
        max_allowed = target_tokens * (1 + tolerance)
        
        if total_tokens < min_allowed or total_tokens > max_allowed:
            errors.append(f"Total allocation {total_tokens} should be closer to target {target_tokens} (within {tolerance*100:.0f}%)")
        
        # Validate calculations consistency
        for tier in allocation:
            expected_total = tier.recipients * tier.tokens_per_user
            if abs(tier.total_tokens - expected_total) > 0.1:
                errors.append(f"Tier {tier.tier} total tokens calculation inconsistent: expected {expected_total}, got {tier.total_tokens}")
            
            expected_percent = round((tier.total_tokens / self.token_config.total_supply) * 100, 4)
            if abs(tier.percent_of_supply - expected_percent) > 0.001:
                errors.append(f"Tier {tier.tier} percent of supply calculation inconsistent: expected {expected_percent}, got {tier.percent_of_supply}")
            
            expected_value = round(tier.tokens_per_user * self.token_config.token_price, 2)
            if abs(tier.est_value_per_user - expected_value) > 0.05:
                errors.append(f"Tier {tier.tier} estimated value calculation inconsistent: expected {expected_value}, got {tier.est_value_per_user}")
        
        return len(errors) == 0, errors
    
    def _validate_constraints_for_optimization(
        self, 
        allocation: List[TierAllocation], 
        min_users: int = None, 
        max_users: int = None, 
        last_tier_allocation: float = None,
        tier_1_users: int = 2000
    ) -> Tuple[bool, str]:
        """
        Validate that all constraints are satisfied EXCEPT the 10% target constraint.
        This method is used by the optimization logic to get a valid starting point.
        
        Args:
            allocation: List of tier allocations to validate
            min_users: Minimum total users constraint (optional)
            max_users: Maximum total users constraint (optional)
            last_tier_allocation: Fixed token amount for last tier users (optional)
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not allocation:
            return False, "Empty allocation provided"
        
        # Check that Tier 1 exists and has exactly 2000 users
        tier_1 = next((tier for tier in allocation if tier.tier == 1), None)
        if not tier_1:
            return False, "Tier 1 allocation is missing"
        if tier_1.recipients != tier_1_users:
            return False, f"Tier 1 must have exactly {tier_1_users} users, got {tier_1.recipients}"
        
        # SKIP the 10% target constraint check for optimization
        
        # Check that user counts increase with tier number (Tier 1 < Tier 2 < Tier 3, etc.)
        # and tokens per user decrease with tier number (Tier 1 > Tier 2 > Tier 3, etc.)
        sorted_tiers = sorted(allocation, key=lambda x: x.tier)
        for i in range(len(sorted_tiers) - 1):
            current_tier = sorted_tiers[i]
            next_tier = sorted_tiers[i + 1]
            
            # Check user count progression: higher tier numbers should have more users
            if current_tier.recipients >= next_tier.recipients:
                return False, f"User count must increase with tier number: Tier {current_tier.tier} has {current_tier.recipients} users, Tier {next_tier.tier} has {next_tier.recipients} users"
            
            # Check token amount progression: higher tier numbers should have fewer tokens per user
            if current_tier.tokens_per_user <= next_tier.tokens_per_user:
                return False, f"Tokens per user must decrease with tier number: Tier {current_tier.tier} has {current_tier.tokens_per_user}, Tier {next_tier.tier} has {next_tier.tokens_per_user}"
            
            # Check minimum ratios between adjacent tiers (ensure reasonable differences)
            ratio = current_tier.tokens_per_user / next_tier.tokens_per_user if next_tier.tokens_per_user > 0 else 0
            
            # Different requirements for different tier positions - MORE FLEXIBLE for optimization
            total_tiers = len(allocation)
            if current_tier.tier <= 2:  # Top tiers (Tier 1, Tier 2)
                if total_tiers >= 10:
                    min_ratio = 1.15  # Much more flexible for 10+ tiers
                elif total_tiers >= 8:
                    min_ratio = 1.2  # More flexible for 8+ tiers
                else:
                    min_ratio = 1.3  # Reduced requirement for lower tier counts
            elif current_tier.tier <= 4:  # Middle tiers (Tier 3, Tier 4)
                if total_tiers >= 10:
                    min_ratio = 1.08  # Much more flexible for 10+ tiers
                elif total_tiers >= 8:
                    min_ratio = 1.1  # More flexible for 8+ tiers
                else:
                    min_ratio = 1.15  # Reduced requirement for lower tier counts
            else:  # Lower tiers (Tier 5+)
                if total_tiers >= 10:
                    min_ratio = 1.02  # Very flexible for 10+ tiers
                elif total_tiers >= 8:
                    if current_tier.tier >= 5:  # Lower middle tiers for 8+ configurations
                        min_ratio = 1.05  # Very flexible for tiers 5-6 in 8-tier setups
                    else:
                        min_ratio = 1.08  # More flexible for 8+ tiers
                else:
                    min_ratio = 1.08  # Much more flexible for lower tier counts
            
            if ratio < min_ratio * 0.99:  # Allow 1% tolerance for floating point precision
                return False, f"Insufficient difference between tiers: Tier {current_tier.tier} ({current_tier.tokens_per_user}) should have at least {min_ratio}x more tokens than Tier {next_tier.tier} ({next_tier.tokens_per_user}), ratio is {ratio:.2f}"
        
        # Check that Tier 1 has exactly the specified number of users and other tiers are multiples of 100
        for tier in allocation:
            if tier.tier == 1:
                if tier.recipients != tier_1_users:
                    return False, f"Tier 1 must have exactly {tier_1_users} users, got {tier.recipients}"
            else:
                if tier.recipients % 100 != 0:
                    return False, f"Tier {tier.tier} user count {tier.recipients} must be multiple of 100"
        
        # Additional check: ensure overall dramatic differences
        if len(sorted_tiers) >= 2:
            first_tier = sorted_tiers[0]
            last_tier = sorted_tiers[-1]
            overall_ratio = first_tier.tokens_per_user / last_tier.tokens_per_user if last_tier.tokens_per_user > 0 else 0
            if overall_ratio < 2.0:  # Overall, Tier 1 should have at least 2x more than the highest tier
                return False, f"Insufficient overall difference: Tier 1 ({first_tier.tokens_per_user}) should have at least 2x more tokens than Tier {last_tier.tier} ({last_tier.tokens_per_user}), ratio is {overall_ratio:.2f}"
        
        # Check user count constraints if provided
        if min_users is not None or max_users is not None:
            total_users = sum(tier.recipients for tier in allocation)
            if min_users is not None and total_users < min_users:
                return False, f"Total users {total_users} is below minimum {min_users}"
            if max_users is not None and total_users > max_users:
                return False, f"Total users {total_users} exceeds maximum {max_users}"
        
        # Check fixed last tier allocation constraint if provided
        if last_tier_allocation is not None:
            lowest_tier = max(allocation, key=lambda x: x.tier)
            if lowest_tier.tokens_per_user < last_tier_allocation:
                return False, f"Lowest tier (Tier {lowest_tier.tier}) allocation {lowest_tier.tokens_per_user} is below required {last_tier_allocation}"
            # Allow some tolerance for optimization but require it to be close to the requested amount
            tolerance = 0.1  # 10% tolerance
            if abs(lowest_tier.tokens_per_user - last_tier_allocation) > last_tier_allocation * tolerance:
                return False, f"Lowest tier (Tier {lowest_tier.tier}) allocation {lowest_tier.tokens_per_user} should be close to requested {last_tier_allocation}"
        
        # Check new minimum token restrictions
        tier_1 = next((tier for tier in allocation if tier.tier == 1), None)
        if tier_1 and tier_1.tokens_per_user < self.min_tier_1_tokens:
            return False, f"Tier 1 allocation {tier_1.tokens_per_user} is below minimum requirement {self.min_tier_1_tokens}"
        
        # Check Tier 2 minimum ratio requirement
        if len(allocation) >= 2:
            tier_2 = next((tier for tier in allocation if tier.tier == 2), None)
            if tier_1 and tier_2:
                min_tier_2_tokens = tier_1.tokens_per_user * self.MIN_TIER_2_RATIO
                if tier_2.tokens_per_user < min_tier_2_tokens:
                    return False, f"Tier 2 allocation {tier_2.tokens_per_user} is below minimum ratio requirement (should be at least {min_tier_2_tokens:.1f}, which is {self.MIN_TIER_2_RATIO*100:.0f}% of Tier 1)"
                
                # Check Tier 2 user count maximum ratio requirement
                max_tier_2_users = int(tier_1.recipients * self.MAX_TIER_2_USERS_RATIO)
                if tier_2.recipients > max_tier_2_users:
                    return False, f"Tier 2 user count {tier_2.recipients} exceeds maximum ratio requirement (should be at most {max_tier_2_users}, which is {self.MAX_TIER_2_USERS_RATIO}x Tier 1 users)"
                
                # Check Tier 2 user count minimum ratio requirement
                min_tier_2_users = int(tier_1.recipients * self.MIN_TIER_2_USERS_RATIO)
                if tier_2.recipients < min_tier_2_users:
                    return False, f"Tier 2 user count {tier_2.recipients} is below minimum ratio requirement (should be at least {min_tier_2_users}, which is {self.MIN_TIER_2_USERS_RATIO}x Tier 1 users)"
        
        lowest_tier = max(allocation, key=lambda x: x.tier)
        # Use the provided minimum allocation instead of hardcoded minimum
        min_required = last_tier_allocation if last_tier_allocation is not None else self.MIN_LOWEST_TIER_TOKENS
        if lowest_tier.tokens_per_user < min_required:
            return False, f"Lowest tier (Tier {lowest_tier.tier}) allocation {lowest_tier.tokens_per_user} is below minimum requirement {min_required}"
        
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
            if abs(tier.percent_of_supply - expected_percent) > 0.001:  # Increased tolerance
                return False, f"Tier {tier.tier} percent of supply calculation inconsistent: expected {expected_percent}, got {tier.percent_of_supply}"
            
            expected_value = round(tier.tokens_per_user * self.token_config.token_price, 2)
            if abs(tier.est_value_per_user - expected_value) > 0.05:  # Increased tolerance
                return False, f"Tier {tier.tier} estimated value calculation inconsistent: expected {expected_value}, got {tier.est_value_per_user}"
        
        return True, "All constraints satisfied (except 10% target)"
    
    def _adjust_allocation_for_validation_error(
        self, 
        allocation: List[TierAllocation], 
        error_message: str, 
        last_tier_allocation: float,
        adjustment_round: int
    ) -> List[TierAllocation]:
        """
        Automatically adjust allocation to fix validation errors.
        
        Args:
            allocation: Current allocation that failed validation
            error_message: The validation error message
            last_tier_allocation: Fixed token amount for last tier users
            adjustment_round: Current adjustment round (1-5)
            
        Returns:
            Adjusted allocation that attempts to fix the validation error
        """
        # Create a copy to avoid modifying the original
        adjusted = [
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
        adjusted.sort(key=lambda x: x.tier)
        
        # Handle specific validation errors
        if "Tier 2 allocation" in error_message and "below minimum ratio requirement" in error_message:
            self.logger.info(f"Adjustment round {adjustment_round}: Fixing Tier 2 ratio requirement")
            
            # Extract Tier 1 and Tier 2
            tier_1 = next((t for t in adjusted if t.tier == 1), None)
            tier_2 = next((t for t in adjusted if t.tier == 2), None)
            
            if tier_1 and tier_2:
                # Calculate required Tier 2 tokens
                required_tier_2 = tier_1.tokens_per_user * self.MIN_TIER_2_RATIO
                
                if tier_2.tokens_per_user < required_tier_2:
                    # Strategy: Move tokens from lowest tiers to Tier 2
                    # Start with the lowest tier and work upwards
                    lowest_tiers = sorted(adjusted[2:], key=lambda x: x.tier, reverse=True)  # Skip Tier 1 and 2
                    
                    tokens_needed = (required_tier_2 - tier_2.tokens_per_user) * tier_2.recipients
                    
                    for lowest_tier in lowest_tiers:
                        if tokens_needed <= 0:
                            break
                            
                        # Calculate how many users to reduce from this tier
                        tokens_per_user_to_reduce = lowest_tier.tokens_per_user
                        users_to_reduce = min(
                            int(tokens_needed / tokens_per_user_to_reduce),
                            lowest_tier.recipients // 4  # Don't reduce more than 25% in one adjustment
                        )
                        
                        if users_to_reduce > 0:
                            users_to_reduce = self._round_users_to_1000_based(users_to_reduce)
                            tokens_freed = users_to_reduce * tokens_per_user_to_reduce
                            
                            # Reduce users from lowest tier
                            lowest_tier.recipients -= users_to_reduce
                            lowest_tier.recipients = max(1000, lowest_tier.recipients)  # Keep minimum users
                            lowest_tier.total_tokens = round(lowest_tier.tokens_per_user * lowest_tier.recipients, 1)
                            lowest_tier.percent_of_supply = round(lowest_tier.total_tokens / self.token_config.total_supply * 100, 4)
                            lowest_tier.est_value_per_user = round(lowest_tier.tokens_per_user * self.token_config.token_price, 2)
                            
                            # Increase Tier 2 tokens per user
                            tier_2.tokens_per_user = self._round_to_decimal_based(required_tier_2)
                            tier_2.total_tokens = round(tier_2.tokens_per_user * tier_2.recipients, 1)
                            tier_2.percent_of_supply = round(tier_2.total_tokens / self.token_config.total_supply * 100, 4)
                            tier_2.est_value_per_user = round(tier_2.tokens_per_user * self.token_config.token_price, 2)
                            
                            tokens_needed -= tokens_freed
                            self.logger.info(f"Reduced {users_to_reduce} users from Tier {lowest_tier.tier}, freed {tokens_freed:.1f} tokens")
        
        elif "Lowest tier" in error_message and "below minimum requirement" in error_message:
            self.logger.info(f"Adjustment round {adjustment_round}: Fixing lowest tier minimum requirement")
            
            # Find the lowest tier
            lowest_tier = max(adjusted, key=lambda x: x.tier)
            min_required = last_tier_allocation if last_tier_allocation is not None else self.MIN_LOWEST_TIER_TOKENS
            
            if lowest_tier.tokens_per_user < min_required:
                # Strategy: Move users from higher tiers to lowest tier or reduce higher tier allocations
                # Find tiers above the lowest that can give up users
                higher_tiers = [t for t in adjusted if t.tier < lowest_tier.tier and t.recipients > 2000]
                
                for higher_tier in sorted(higher_tiers, key=lambda x: x.tier, reverse=True):
                    # Reduce users from higher tier
                    users_to_reduce = min(1000, higher_tier.recipients - 2000)  # Reduce by 1000 or leave minimum
                    if users_to_reduce > 0:
                        users_to_reduce = self._round_users_to_1000_based(users_to_reduce)
                        
                        # Move users to lowest tier
                        lowest_tier.recipients += users_to_reduce
                        higher_tier.recipients -= users_to_reduce
                        
                        # Recalculate totals
                        for tier in [lowest_tier, higher_tier]:
                            tier.total_tokens = round(tier.tokens_per_user * tier.recipients, 1)
                            tier.percent_of_supply = round(tier.total_tokens / self.token_config.total_supply * 100, 4)
                            tier.est_value_per_user = round(tier.tokens_per_user * self.token_config.token_price, 2)
                        
                        self.logger.info(f"Moved {users_to_reduce} users from Tier {higher_tier.tier} to Tier {lowest_tier.tier}")
                        break
        
        elif "Total users" in error_message and "exceeds maximum" in error_message:
            self.logger.info(f"Adjustment round {adjustment_round}: Fixing user count exceeds maximum")
            
            # Strategy: Reduce users from the lowest tiers (they have the most users)
            max_users = int(error_message.split("maximum ")[1].split()[0])
            current_users = sum(tier.recipients for tier in adjusted)
            users_to_reduce = current_users - max_users
            
            # Start from the lowest tier and work upwards
            lowest_tiers = sorted(adjusted, key=lambda x: x.tier, reverse=True)
            
            for tier in lowest_tiers:
                if users_to_reduce <= 0:
                    break
                    
                # Calculate how many users to reduce from this tier
                reduce_from_tier = min(users_to_reduce, tier.recipients - 1000)  # Keep minimum 1000 users
                if reduce_from_tier > 0:
                    reduce_from_tier = self._round_users_to_1000_based(reduce_from_tier)
                    tier.recipients -= reduce_from_tier
                    tier.recipients = max(1000, tier.recipients)  # Keep minimum users
                    tier.total_tokens = round(tier.tokens_per_user * tier.recipients, 1)
                    tier.percent_of_supply = round(tier.total_tokens / self.token_config.total_supply * 100, 4)
                    tier.est_value_per_user = round(tier.tokens_per_user * self.token_config.token_price, 2)
                    
                    users_to_reduce -= reduce_from_tier
                    self.logger.info(f"Reduced {reduce_from_tier} users from Tier {tier.tier}")
        
        elif "Total users" in error_message and "below minimum" in error_message:
            self.logger.info(f"Adjustment round {adjustment_round}: Fixing user count below minimum")
            
            # Strategy: Add users to the lowest tier
            min_users = int(error_message.split("minimum ")[1].split()[0])
            current_users = sum(tier.recipients for tier in adjusted)
            users_to_add = min_users - current_users
            
            if users_to_add > 0:
                # Add users to the lowest tier
                lowest_tier = max(adjusted, key=lambda x: x.tier)
                users_to_add = self._round_users_to_1000_based(users_to_add)
                lowest_tier.recipients += users_to_add
                lowest_tier.total_tokens = round(lowest_tier.tokens_per_user * lowest_tier.recipients, 1)
                lowest_tier.percent_of_supply = round(lowest_tier.total_tokens / self.token_config.total_supply * 100, 4)
                lowest_tier.est_value_per_user = round(lowest_tier.tokens_per_user * self.token_config.token_price, 2)
                
                self.logger.info(f"Added {users_to_add} users to Tier {lowest_tier.tier}")
        
        elif "Insufficient difference between tiers" in error_message:
            self.logger.info(f"Adjustment round {adjustment_round}: Fixing insufficient tier differences")
            
            # Strategy: Increase token differences between adjacent tiers
            for i in range(len(adjusted) - 1):
                current_tier = adjusted[i]
                next_tier = adjusted[i + 1]
                
                # Ensure current tier has significantly more tokens than next tier
                if current_tier.tokens_per_user <= next_tier.tokens_per_user * 1.2:
                    # Increase current tier tokens by taking from lowest tier
                    lowest_tier = max(adjusted, key=lambda x: x.tier)
                    
                    if lowest_tier.tier != current_tier.tier and lowest_tier.recipients > 1000:
                        # Reduce users from lowest tier to free up tokens for current tier
                        users_to_reduce = 1000
                        tokens_freed = users_to_reduce * lowest_tier.tokens_per_user
                        
                        # Add tokens to current tier
                        additional_tokens_per_user = tokens_freed / current_tier.recipients
                        current_tier.tokens_per_user = self._round_to_decimal_based(
                            current_tier.tokens_per_user + additional_tokens_per_user
                        )
                        
                        # Reduce lowest tier users
                        lowest_tier.recipients -= users_to_reduce
                        lowest_tier.recipients = max(1000, lowest_tier.recipients)
                        
                        # Recalculate totals
                        for tier in [current_tier, lowest_tier]:
                            tier.total_tokens = round(tier.tokens_per_user * tier.recipients, 1)
                            tier.percent_of_supply = round(tier.total_tokens / self.token_config.total_supply * 100, 4)
                            tier.est_value_per_user = round(tier.tokens_per_user * self.token_config.token_price, 2)
                        
                        self.logger.info(f"Reduced {users_to_reduce} users from Tier {lowest_tier.tier} to increase Tier {current_tier.tier} tokens")
                        break
        
        # Final recalculation to ensure consistency
        for tier in adjusted:
            tier.total_tokens = round(tier.tokens_per_user * tier.recipients, 1)
            tier.percent_of_supply = round(tier.total_tokens / self.token_config.total_supply * 100, 4)
            tier.est_value_per_user = round(tier.tokens_per_user * self.token_config.token_price, 2)
        
        return adjusted

    def optimize_distribution(
        self, 
        allocation: List[TierAllocation], 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float
    ) -> List[TierAllocation]:
        """
        Optimize the distribution to better satisfy constraints while maintaining dramatic differences.
        
        Args:
            allocation: Initial allocation to optimize
            min_users: Minimum total users constraint
            max_users: Maximum total users constraint
            last_tier_allocation: Fixed token amount for last tier users
            
        Returns:
            Optimized allocation that better satisfies constraints with dramatic tier differences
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
        
        # Check if we need to adjust user distribution to fit within constraints
        if current_total_users < min_users or current_total_users > max_users:
            # Calculate target user count within the range
            target_users = min(max_users, max(min_users, (min_users + max_users) // 2))
            
            # Recalculate user distribution maintaining the tier structure
            # Tier 1 has fewest users, higher tiers have more users
            sum_multiplier = len(optimized) * (len(optimized) + 1) // 2
            base_users = max(1000, target_users // sum_multiplier)
            base_users = self._round_users_to_1000_based(base_users)
            
            # Redistribute users: Tier 1 = base, Tier 2 = base*2, etc.
            for i, tier in enumerate(optimized):
                tier_num = tier.tier
                users = self._round_users_to_1000_based(base_users * tier_num)
                tier.recipients = max(1000, users)
            
            # Adjust if total doesn't fit exactly
            current_total = sum(tier.recipients for tier in optimized)
            if abs(current_total - target_users) > 1000:
                scale_factor = target_users / current_total
                for tier in optimized:
                    scaled_users = int(tier.recipients * scale_factor)
                    tier.recipients = self._round_users_to_1000_based(max(1000, scaled_users))
            
            # Recalculate tokens per user maintaining dramatic differences
            # Start with highest tier (gets minimum allocation) and work backwards
            optimized_sorted = sorted(optimized, key=lambda x: x.tier)
            
            # Highest tier gets fixed allocation amount
            optimized_sorted[-1].tokens_per_user = self._round_to_decimal_based(max(last_tier_allocation, 1000))
            
            # Each lower tier gets more tokens per user (obvious differences)
            for i in range(len(optimized_sorted) - 2, -1, -1):
                multiplier = 2.5 if i < 3 else 2.0  # More dramatic for first 3 tiers
                next_tier_tokens = optimized_sorted[i + 1].tokens_per_user
                optimized_sorted[i].tokens_per_user = self._round_to_decimal_based(next_tier_tokens * multiplier)
        
        # Recalculate all derived values using decimal-based rounding
        for tier in optimized:
            tier.tokens_per_user = self._round_to_decimal_based(tier.tokens_per_user)
            tier.total_tokens = round(tier.tokens_per_user * tier.recipients, 1)
            tier.percent_of_supply = round(tier.total_tokens / self.token_config.total_supply * 100, 4)
            tier.est_value_per_user = round(tier.tokens_per_user * self.token_config.token_price, 2)
        
        # Final adjustment to ensure total tokens is close to target
        total_tokens_after_optimization = sum(tier.total_tokens for tier in optimized)
        if abs(total_tokens_after_optimization - self.token_config.airdrop_allocation) > 100000:
            # Adjust Tier 1 to compensate while maintaining decimal-based numbers
            adjustment_needed = self.token_config.airdrop_allocation - total_tokens_after_optimization
            tier_1 = next(tier for tier in optimized if tier.tier == 1)
            
            new_tokens_per_user = tier_1.tokens_per_user + (adjustment_needed / tier_1.recipients)
            tier_1.tokens_per_user = self._round_to_decimal_based(new_tokens_per_user)
            tier_1.total_tokens = round(tier_1.tokens_per_user * tier_1.recipients, 1)
            tier_1.percent_of_supply = round(tier_1.total_tokens / self.token_config.total_supply * 100, 4)
            tier_1.est_value_per_user = round(tier_1.tokens_per_user * self.token_config.token_price, 2)
        
        return optimized
    
    def _check_impossible_constraints(
        self, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float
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
        
        if last_tier_allocation <= 0:
            return f"Last tier allocation {last_tier_allocation} must be positive"
        
        # Check if minimum users is too low for the tier structure
        # Tier 1 gets 1x base, Tier 2 gets 2x base, etc. Sum = base * (1+2+...+tiers) = base * tiers * (tiers+1) / 2
        sum_multiplier = tiers * (tiers + 1) // 2
        min_required_users = sum_multiplier * 1000  # Minimum 1000 users for base
        if max_users < min_required_users:
            return (f"Maximum users {max_users} is too low. Need at least {min_required_users} users "
                   f"for {tiers} tiers with proper distribution")
        
        # Check if fixed last tier allocation is achievable given the constraints
        # Estimate actual user distribution based on optimized algorithm
        # Tier 1: 2000 users, other tiers: progressive distribution
        tier_1_users = 2000
        remaining_users = max_users - tier_1_users
        remaining_tiers = tiers - 1
        
        if remaining_tiers > 0:
            # Estimate user distribution for other tiers
            # Higher tiers get more users but fewer tokens per user
            highest_tier_users = remaining_users * 0.4  # Conservative estimate for highest tier
            
            # Estimate token distribution: lowest tier gets fixed allocation
            estimated_tokens_for_lowest_tier = self.token_config.airdrop_allocation * 0.15  # 15% to lowest tier
            max_possible_tokens_per_user = estimated_tokens_for_lowest_tier / highest_tier_users if highest_tier_users > 0 else 0
            
            # Check if the fixed allocation is reasonable
            if max_possible_tokens_per_user < last_tier_allocation * 0.3:  # 30% margin for fixed allocation
                return (f"Fixed last tier allocation {last_tier_allocation} is challenging to achieve. "
                       f"With {max_users} max users and {tiers} tiers, the lowest tier would receive "
                       f"approximately {max_possible_tokens_per_user:.1f} tokens per user. "
                       f"Try reducing last tier allocation to {max_possible_tokens_per_user:.0f}, "
                       f"increasing max users, or reducing tier count.")
        
        # Check if the user range is too restrictive
        if min_users > max_users * 0.95:  # Very narrow range
            return (f"User range [{min_users}, {max_users}] is too restrictive. "
                   f"Consider widening the range to allow for better optimization.")
        
        return None  # No impossible constraints detected

    def calculate_optimized_allocation_with_adjustments(
        self, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float,
        user_scale_factor: float = None,
        token_multiplier: float = None,
        tier_1_users: int = 2000
    ) -> AllocationResult:
        """
        Calculate optimized allocation with specific adjustment logic for 2% tolerance.
        
        Optimization Rules:
        - When total allocation < 5M: increase low level tiers user count
        - When total allocation > 5M: decrease high level tiers user count
        - Final allocation must be within 2% of 5M target
        - Double verification before reporting results
        
        Args:
            tiers: Number of tiers (4-10)
            min_users: Minimum total users
            max_users: Maximum total users
            last_tier_allocation: Fixed token amount for last tier users
            user_scale_factor: User scaling factor (default: 0.4)
            token_multiplier: Token multiplier (default: 3.0)
            
        Returns:
            AllocationResult with optimized allocation
        """
        try:
            user_scale_factor = user_scale_factor or self.DEFAULT_USER_SCALE_FACTOR
            token_multiplier = token_multiplier or self.DEFAULT_TOKEN_MULTIPLIER
            
            self.logger.info(f"Starting optimized allocation with adjustments: {tiers} tiers, "
                           f"{min_users}-{max_users} users, last_tier_allocation={last_tier_allocation}")
            
            target_tokens = self.token_config.airdrop_allocation
            max_allowed_tokens = target_tokens * (1 + self.OPTIMIZATION_FINAL_TOLERANCE)  # 5,250,000
            min_allowed_tokens = target_tokens * (1 - self.OPTIMIZATION_FINAL_TOLERANCE)  # 4,750,000
            
            # Step 1: Get initial allocation using existing algorithm (bypassing old constraints)
            initial_result = self._calculate_initial_allocation_for_optimization(
                tiers, min_users, max_users, last_tier_allocation,
                user_scale_factor, token_multiplier, tier_1_users
            )
            
            if not initial_result.is_valid:
                return initial_result
            
            # Step 2: Check if we need optimization (outside 5% tolerance)
            current_total = initial_result.total_tokens
            self.logger.info(f"Initial allocation: {current_total:,.1f} tokens, "
                           f"Target range: [{min_allowed_tokens:,.1f}, {max_allowed_tokens:,.1f}]")
            
            if min_allowed_tokens <= current_total <= max_allowed_tokens:
                # Already within tolerance, return as-is
                self.logger.info("Initial allocation already within tolerance, no optimization needed")
                return initial_result
            
            self.logger.info("Starting optimization process")
            
            # Step 3: Iterative optimization
            optimized_result = self._apply_iterative_optimization(
                initial_result, tiers, min_users, max_users, last_tier_allocation,
                min_allowed_tokens, max_allowed_tokens
            )
            
            # Step 4: Double verification
            verification_result = self._double_verify_allocation(
                optimized_result, tiers, min_users, max_users, last_tier_allocation,
                min_allowed_tokens, max_allowed_tokens, user_scale_factor, token_multiplier, tier_1_users
            )
            
            return verification_result
            
        except Exception as e:
            self.logger.error(f"Error in optimized allocation with adjustments: {str(e)}", exc_info=True)
            return AllocationResult(
                tiers=[],
                total_users=0,
                total_tokens=0,
                is_valid=False,
                error_message=f"Error in optimized allocation with adjustments: {str(e)}"
            )

    def _apply_iterative_optimization(
        self, 
        initial_result: AllocationResult, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float,
        min_allowed_tokens: float,
        max_allowed_tokens: float
    ) -> AllocationResult:
        """
        Apply iterative optimization to bring allocation within 5% tolerance.
        """
        current_allocation = [TierAllocation(
            tier=tier.tier,
            user_category=tier.user_category,
            recipients=tier.recipients,
            tokens_per_user=tier.tokens_per_user,
            total_tokens=tier.total_tokens,
            percent_of_supply=tier.percent_of_supply,
            est_value_per_user=tier.est_value_per_user,
            selection_criteria=tier.selection_criteria
        ) for tier in initial_result.tiers]
        
        target_tokens = self.token_config.airdrop_allocation
        
        for iteration in range(self.OPTIMIZATION_MAX_ITERATIONS):
            current_total = sum(tier.total_tokens for tier in current_allocation)
            
            # Debug logging
            self.logger.debug(f"Iteration {iteration}: Current total = {current_total:,.1f}, "
                            f"Target range = [{min_allowed_tokens:,.1f}, {max_allowed_tokens:,.1f}]")
            
            # Check if we're within tolerance
            if min_allowed_tokens <= current_total <= max_allowed_tokens:
                self.logger.info(f"Optimization converged after {iteration + 1} iterations")
                break
            
            # Determine adjustment strategy
            if current_total < min_allowed_tokens:
                # Need to increase allocation: increase low level tiers user count
                current_allocation = self._increase_low_tier_users(
                    current_allocation, min_users, max_users, target_tokens
                )
            else:
                # Need to decrease allocation: decrease high level tiers user count
                current_allocation = self._decrease_high_tier_users(
                    current_allocation, min_users, max_users, target_tokens
                )
            
            # For early iterations, use more conservative adjustments
            if iteration < 5:
                # Apply a smaller second round of adjustments for better convergence
                if current_total < min_allowed_tokens:
                    current_allocation = self._increase_low_tier_users(
                        current_allocation, min_users, max_users, target_tokens
                    )
                else:
                    current_allocation = self._decrease_high_tier_users(
                        current_allocation, min_users, max_users, target_tokens
                    )
            
            # Recalculate all fields after adjustment
            for tier in current_allocation:
                tier.total_tokens = round(tier.tokens_per_user * tier.recipients, 1)
                tier.percent_of_supply = round(tier.total_tokens / self.token_config.total_supply * 100, 4)
                tier.est_value_per_user = round(tier.tokens_per_user * self.token_config.token_price, 2)
            
            # Ensure tier ordering is maintained after adjustments
            self._ensure_tier_ordering(current_allocation, last_tier_allocation)
        
        # Final fine-tuning: if still outside tolerance, make one final small adjustment
        final_total = sum(tier.total_tokens for tier in current_allocation)
        current_total_users = sum(tier.recipients for tier in current_allocation)
        
        if final_total < min_allowed_tokens:
            # Need to increase allocation
            deficit = min_allowed_tokens - final_total
            
            # First try: add users to lowest tier if possible
            lowest_tier = current_allocation[-1]  # Last tier has lowest token allocation
            additional_users = min(int(deficit / lowest_tier.tokens_per_user), 100)
            
            if current_total_users + additional_users <= max_users and additional_users > 0:
                lowest_tier.recipients += additional_users
                lowest_tier.total_tokens = round(lowest_tier.tokens_per_user * lowest_tier.recipients, 1)
                lowest_tier.percent_of_supply = round(lowest_tier.total_tokens / self.token_config.total_supply * 100, 4)
                lowest_tier.est_value_per_user = round(lowest_tier.tokens_per_user * self.token_config.token_price, 2)
            else:
                # Second try: increase token values for higher tiers (not last tier)
                # Start from Tier 1 and work down, avoiding the last tier
                for i in range(len(current_allocation) - 1):
                    if deficit <= 0:
                        break
                    tier = current_allocation[i]
                    # Calculate needed token increase per user
                    token_increase = min(deficit / tier.recipients, 10.0)  # Max 10 tokens increase for final adjustment
                    if token_increase > 0:
                        tier.tokens_per_user = round(tier.tokens_per_user + token_increase, 1)
                        tier.total_tokens = round(tier.tokens_per_user * tier.recipients, 1)
                        tier.percent_of_supply = round(tier.total_tokens / self.token_config.total_supply * 100, 4)
                        tier.est_value_per_user = round(tier.tokens_per_user * self.token_config.token_price, 2)
                        deficit -= token_increase * tier.recipients
                        
        elif final_total > max_allowed_tokens:
            # Need to remove a few users from the higher tiers (not Tier 1)
            surplus = final_total - max_allowed_tokens
            # Start from Tier 2 and work down
            for tier in current_allocation[1:]:
                if surplus <= 0:
                    break
                users_to_remove = min(int(surplus / tier.tokens_per_user), 100)
                if users_to_remove > 0:
                    tier.recipients -= users_to_remove
                    tier.total_tokens = round(tier.tokens_per_user * tier.recipients, 1)
                    tier.percent_of_supply = round(tier.total_tokens / self.token_config.total_supply * 100, 4)
                    tier.est_value_per_user = round(tier.tokens_per_user * self.token_config.token_price, 2)
                    surplus -= users_to_remove * tier.tokens_per_user
        
        # Handle remaining tokens: if unallocated > 2000, add users to lowest tier
        current_allocation = self._handle_remaining_tokens(current_allocation, target_tokens)
        
        # Create final result
        total_users = sum(tier.recipients for tier in current_allocation)
        total_tokens = sum(tier.total_tokens for tier in current_allocation)
        
        return AllocationResult(
            tiers=current_allocation,
            total_users=total_users,
            total_tokens=total_tokens,
            is_valid=True
        )

    def _increase_low_tier_users(
        self, 
        allocation: List[TierAllocation], 
        min_users: int, 
        max_users: int, 
        target_tokens: float
    ) -> List[TierAllocation]:
        """
        Increase low level tiers user count to raise total allocation.
        Low level tiers = higher tier numbers (Tier 4, 5, 6, etc.)
        """
        # Sort by tier number (ascending)
        allocation.sort(key=lambda x: x.tier)
        
        # Focus on lower tiers (higher tier numbers) for user increases
        # Start from the lowest tier and work upwards
        tiers_count = len(allocation)
        
        # Calculate how much we need to increase
        current_total = sum(tier.total_tokens for tier in allocation)
        deficit = target_tokens - current_total
        
        if deficit <= 0:
            return allocation
        
        # Increase users in lower tiers (higher tier numbers)
        # Start from the lowest tier and move up
        for i in range(tiers_count - 1, tiers_count // 2, -1):  # Start from lowest tier
            if deficit <= 0:
                break
                
            tier = allocation[i]
            
            # Calculate how many additional users we need in this tier
            additional_users_needed = int(deficit / tier.tokens_per_user)
            
            # Apply constraints: don't exceed max_users and maintain user count progression
            current_total_users = sum(t.recipients for t in allocation)
            max_additional_users = max_users - current_total_users
            
            if max_additional_users <= 0:
                break
            
            # Add users (in moderate increments for better convergence)
            increment = 200
            users_to_add = min(additional_users_needed, max_additional_users, increment)
            
            if users_to_add > 0:
                tier.recipients += users_to_add
                deficit -= users_to_add * tier.tokens_per_user
        
        return allocation

    def _decrease_high_tier_users(
        self, 
        allocation: List[TierAllocation], 
        min_users: int, 
        max_users: int, 
        target_tokens: float
    ) -> List[TierAllocation]:
        """
        Decrease high level tiers user count to reduce total allocation.
        High level tiers = lower tier numbers (Tier 1, 2, 3)
        """
        # Sort by tier number (ascending)
        allocation.sort(key=lambda x: x.tier)
        
        # Focus on higher tiers (lower tier numbers) for user decreases
        # But preserve Tier 1 users (skip Tier 1 when decreasing users)
        tiers_count = len(allocation)
        
        # Calculate how much we need to decrease
        current_total = sum(tier.total_tokens for tier in allocation)
        surplus = current_total - target_tokens
        
        if surplus <= 0:
            return allocation
        
        # Decrease users in higher tiers (lower tier numbers), starting from Tier 2
        for i in range(1, min(tiers_count // 2 + 1, tiers_count)):  # Skip Tier 1, focus on Tier 2, 3, etc.
            if surplus <= 0:
                break
                
            tier = allocation[i]
            
            # Calculate how many users we need to remove from this tier
            users_to_remove = int(surplus / tier.tokens_per_user)
            
            # Apply constraints: don't go below minimum users and maintain user count progression
            min_users_for_tier = 100
            
            if i > 1:  # Ensure we don't break the progression with previous tier
                prev_tier = allocation[i - 1]
                min_users_for_tier = max(min_users_for_tier, prev_tier.recipients + 100)
            
            max_removeable_users = tier.recipients - min_users_for_tier
            
            if max_removeable_users <= 0:
                continue
            
            # Remove users (in moderate increments for better convergence)
            increment = 200
            users_to_remove = min(users_to_remove, max_removeable_users, increment)
            
            if users_to_remove > 0:
                tier.recipients -= users_to_remove
                surplus -= users_to_remove * tier.tokens_per_user
        
        return allocation

    def _ensure_tier_ordering(
        self, 
        allocation: List[TierAllocation], 
        last_tier_allocation: float
    ) -> None:
        """
        Ensure proper tier ordering: tokens per user must decrease with tier number.
        """
        # Sort by tier number
        allocation.sort(key=lambda x: x.tier)
        
        # Ensure the last tier has exactly the fixed allocation
        allocation[-1].tokens_per_user = last_tier_allocation
        
        # Work backwards to ensure proper ordering
        for i in range(len(allocation) - 2, -1, -1):
            current_tier = allocation[i]
            next_tier = allocation[i + 1]
            
            # Ensure current tier has more tokens than next tier
            if current_tier.tier == 1:
                # Tier 1 should be 2x-3x more than Tier 2
                min_multiplier = 2.0
                max_multiplier = 3.0
            elif current_tier.tier <= 3:
                # Higher tiers should have clear differences
                min_multiplier = 1.5
                max_multiplier = 2.5
            else:
                # Lower tiers can have smaller differences
                min_multiplier = 1.2
                max_multiplier = 1.8
            
            # Calculate required minimum tokens
            required_min = next_tier.tokens_per_user * min_multiplier
            required_max = next_tier.tokens_per_user * max_multiplier
            
            # For Tier 1, ensure we never go below minimum requirement
            if current_tier.tier == 1:
                required_min = max(required_min, self.min_tier_1_tokens)
                required_max = max(required_max, self.min_tier_1_tokens)
            
            # Adjust current tier tokens if needed
            if current_tier.tokens_per_user < required_min:
                current_tier.tokens_per_user = self._round_to_decimal_based(required_min)
            elif current_tier.tokens_per_user > required_max:
                current_tier.tokens_per_user = self._round_to_decimal_based(required_max)
            
            # Recalculate total_tokens to maintain consistency
            current_tier.total_tokens = round(current_tier.tokens_per_user * current_tier.recipients, 1)

    def _double_verify_allocation(
        self, 
        allocation_result: AllocationResult, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float,
        min_allowed_tokens: float,
        max_allowed_tokens: float,
        user_scale_factor: float = None,
        token_multiplier: float = None,
        tier_1_users: int = 2000
    ) -> AllocationResult:
        """
        Double verify the allocation meets all constraints before reporting.
        Includes automatic adjustment mechanism with up to 5 rounds of retry.
        """
        current_allocation = allocation_result.tiers
        adjustment_round = 0
        max_adjustment_rounds = 5
        
        while adjustment_round <= max_adjustment_rounds:
            # First verification: Check basic constraints with optimization flexibility
            is_valid, error_message = self._validate_constraints_for_optimization(
                current_allocation, min_users, max_users, last_tier_allocation, tier_1_users
            )
            
            if not is_valid:
                if adjustment_round < max_adjustment_rounds:
                    adjustment_round += 1
                    self.logger.info(f"Adjustment round {adjustment_round}: Attempting to fix validation error: {error_message}")
                    
                    # Try to adjust the allocation
                    current_allocation = self._adjust_allocation_for_validation_error(
                        current_allocation, error_message, last_tier_allocation, adjustment_round
                    )
                    
                    # Recalculate total users and tokens for the adjusted allocation
                    total_users = sum(tier.recipients for tier in current_allocation)
                    total_tokens = sum(tier.total_tokens for tier in current_allocation)
                    
                    self.logger.info(f"After adjustment {adjustment_round}: {total_users:,} users, {total_tokens:,.1f} tokens")
                    continue
                else:
                    # Max adjustment rounds reached, return error
                    return AllocationResult(
                        tiers=current_allocation,
                        total_users=sum(tier.recipients for tier in current_allocation),
                        total_tokens=sum(tier.total_tokens for tier in current_allocation),
                        is_valid=False,
                        error_message=f"Double verification failed after {max_adjustment_rounds} adjustment rounds: {error_message}"
                    )
            
            # Second verification: Check 5% tolerance specifically
            current_total = sum(tier.total_tokens for tier in current_allocation)
            if not (min_allowed_tokens <= current_total <= max_allowed_tokens):
                if adjustment_round < max_adjustment_rounds:
                    adjustment_round += 1
                    self.logger.info(f"Adjustment round {adjustment_round}: Attempting to fix token tolerance issue")
                    
                    # Try to adjust the allocation
                    error_message = f"Allocation {current_total:,.1f} is outside 5% tolerance [{min_allowed_tokens:,.1f}, {max_allowed_tokens:,.1f}]"
                    current_allocation = self._adjust_allocation_for_validation_error(
                        current_allocation, error_message, last_tier_allocation, adjustment_round
                    )
                    
                    # Recalculate totals
                    total_users = sum(tier.recipients for tier in current_allocation)
                    total_tokens = sum(tier.total_tokens for tier in current_allocation)
                    
                    self.logger.info(f"After adjustment {adjustment_round}: {total_users:,} users, {total_tokens:,.1f} tokens")
                    continue
                else:
                    return AllocationResult(
                        tiers=current_allocation,
                        total_users=sum(tier.recipients for tier in current_allocation),
                        total_tokens=sum(tier.total_tokens for tier in current_allocation),
                        is_valid=False,
                        error_message=f"Double verification failed after {max_adjustment_rounds} adjustment rounds: Allocation {current_total:,.1f} is outside 5% tolerance "
                                   f"[{min_allowed_tokens:,.1f}, {max_allowed_tokens:,.1f}]"
                    )
            
            # Third verification: Recalculate all totals to ensure consistency
            recalculated_total = sum(tier.tokens_per_user * tier.recipients for tier in current_allocation)
            if abs(recalculated_total - current_total) > 0.1:
                if adjustment_round < max_adjustment_rounds:
                    adjustment_round += 1
                    self.logger.info(f"Adjustment round {adjustment_round}: Fixing calculation inconsistency")
                    
                    # Fix calculation inconsistency
                    for tier in current_allocation:
                        tier.total_tokens = round(tier.tokens_per_user * tier.recipients, 1)
                        tier.percent_of_supply = round(tier.total_tokens / self.token_config.total_supply * 100, 4)
                        tier.est_value_per_user = round(tier.tokens_per_user * self.token_config.token_price, 2)
                    
                    current_total = sum(tier.total_tokens for tier in current_allocation)
                    self.logger.info(f"After adjustment {adjustment_round}: Fixed calculation, total tokens: {current_total:,.1f}")
                    continue
                else:
                    return AllocationResult(
                        tiers=current_allocation,
                        total_users=sum(tier.recipients for tier in current_allocation),
                        total_tokens=sum(tier.total_tokens for tier in current_allocation),
                        is_valid=False,
                        error_message="Double verification failed after 5 adjustment rounds: Total tokens calculation inconsistency"
                    )
            
            # All verifications passed
            if adjustment_round > 0:
                self.logger.info(f"✅ Allocation validated successfully after {adjustment_round} adjustment rounds")
            
            token_efficiency = (current_total / self.token_config.airdrop_allocation) * 100
            token_buffer = abs(current_total - self.token_config.airdrop_allocation)
            buffer_percentage = (token_buffer / self.token_config.airdrop_allocation) * 100
            
            return AllocationResult(
                tiers=current_allocation,
                total_users=sum(tier.recipients for tier in current_allocation),
                total_tokens=current_total,
                is_valid=True,
                efficiency_metrics={
                    'token_efficiency': token_efficiency,
                    'token_buffer': token_buffer,
                    'buffer_percentage': buffer_percentage,
                    'user_scale_factor': user_scale_factor if user_scale_factor is not None else 0.4,
                    'token_multiplier': token_multiplier if token_multiplier is not None else 3.0,
                    'optimization_iterations': 'applied',
                    'verification_status': 'double_verified',
                    'adjustment_rounds': adjustment_round
                }
            )
        
        # Should not reach here, but just in case
        return AllocationResult(
            tiers=current_allocation,
            total_users=sum(tier.recipients for tier in current_allocation),
            total_tokens=sum(tier.total_tokens for tier in current_allocation),
            is_valid=False,
            error_message="Unexpected error in double verification"
        )

    def find_optimal_configuration(
        self, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float
    ) -> Tuple[AllocationResult, List[dict]]:
        """
        Find the optimal configuration by testing multiple scenarios.
        
        Args:
            tiers: Number of tiers (4-10)
            min_users: Minimum total users
            max_users: Maximum total users
            last_tier_allocation: Fixed token amount for last tier users
            
        Returns:
            Tuple of (best_result, all_scenarios)
        """
        # Test different parameter combinations
        user_scale_factors = [0.3, 0.4, 0.5, 0.6, 0.7]
        token_multipliers = [2.5, 3.0, 3.5, 4.0, 5.0]
        
        scenarios = []
        best_result = None
        best_score = float('inf')
        
        target_tokens = self.token_config.airdrop_allocation
        
        for user_scale in user_scale_factors:
            for token_mult in token_multipliers:
                try:
                    result = self.calculate_optimized_allocation(
                        tiers, min_users, max_users, last_tier_allocation,
                        user_scale, token_mult
                    )
                    
                    if result.is_valid:
                        # Calculate optimization score (lower is better)
                        token_deviation = abs(result.total_tokens - target_tokens) / target_tokens
                        constraint_violations = 0
                        
                        # Check tier differences
                        if len(result.tiers) >= 2:
                            for i in range(len(result.tiers) - 1):
                                ratio = result.tiers[i].tokens_per_user / result.tiers[i + 1].tokens_per_user
                                if ratio < 1.2:  # Too small difference
                                    constraint_violations += 1
                        
                        score = token_deviation * 100 + constraint_violations * 10
                        
                        scenario = {
                            'user_scale_factor': user_scale,
                            'token_multiplier': token_mult,
                            'result': result,
                            'score': score,
                            'token_efficiency': (result.total_tokens / target_tokens) * 100,
                            'token_buffer': abs(result.total_tokens - target_tokens)
                        }
                        
                        scenarios.append(scenario)
                        
                        if score < best_score:
                            best_score = score
                            best_result = result
                            
                except Exception as e:
                    self.logger.warning(f"Scenario failed for user_scale={user_scale}, token_mult={token_mult}: {e}")
                    continue
        
        # Sort scenarios by score
        scenarios.sort(key=lambda x: x['score'])
        
        return best_result, scenarios

    def get_optimization_recommendations(
        self, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float
    ) -> dict:
        """
        Get optimization recommendations based on parameter analysis.
        
        Returns:
            Dictionary with recommendations and analysis
        """
        best_result, scenarios = self.find_optimal_configuration(
            tiers, min_users, max_users, last_tier_allocation
        )
        
        if not scenarios:
            return {
                'success': False,
                'error': 'No valid configurations found',
                'recommendations': []
            }
        
        # Analyze patterns in successful scenarios
        successful_scenarios = [s for s in scenarios if s['result'].is_valid]
        
        if not successful_scenarios:
            return {
                'success': False,
                'error': 'All configurations failed validation',
                'recommendations': []
            }
        
        # Find best parameters
        best_scenario = successful_scenarios[0]
        
        # Analyze parameter sensitivity
        user_scale_scores = {}
        token_mult_scores = {}
        
        for scenario in successful_scenarios:
            us = scenario['user_scale_factor']
            tm = scenario['token_multiplier']
            score = scenario['score']
            
            if us not in user_scale_scores:
                user_scale_scores[us] = []
            if tm not in token_mult_scores:
                token_mult_scores[tm] = []
                
            user_scale_scores[us].append(score)
            token_mult_scores[tm].append(score)
        
        # Calculate average scores
        avg_user_scale = {us: sum(scores)/len(scores) for us, scores in user_scale_scores.items()}
        avg_token_mult = {tm: sum(scores)/len(scores) for tm, scores in token_mult_scores.items()}
        
        # Generate recommendations
        recommendations = []
        
        # User scale recommendations
        best_user_scale = min(avg_user_scale.keys(), key=lambda x: avg_user_scale[x])
        recommendations.append({
            'type': 'user_scale_factor',
            'recommended_value': best_user_scale,
            'reasoning': f'User scale factor {best_user_scale} gives best average performance'
        })
        
        # Token multiplier recommendations
        best_token_mult = min(avg_token_mult.keys(), key=lambda x: avg_token_mult[x])
        recommendations.append({
            'type': 'token_multiplier',
            'recommended_value': best_token_mult,
            'reasoning': f'Token multiplier {best_token_mult} gives best average performance'
        })
        
        # Performance analysis
        avg_efficiency = sum(s['token_efficiency'] for s in successful_scenarios) / len(successful_scenarios)
        avg_buffer = sum(s['token_buffer'] for s in successful_scenarios) / len(successful_scenarios)
        
        return {
            'success': True,
            'best_configuration': {
                'user_scale_factor': best_scenario['user_scale_factor'],
                'token_multiplier': best_scenario['token_multiplier'],
                'token_efficiency': best_scenario['token_efficiency'],
                'token_buffer': best_scenario['token_buffer'],
                'score': best_scenario['score']
            },
            'performance_analysis': {
                'total_scenarios_tested': len(scenarios),
                'successful_scenarios': len(successful_scenarios),
                'success_rate': len(successful_scenarios) / len(scenarios) * 100,
                'average_efficiency': avg_efficiency,
                'average_buffer': avg_buffer
            },
            'recommendations': recommendations,
            'parameter_analysis': {
                'user_scale_factors': avg_user_scale,
                'token_multipliers': avg_token_mult
            }
        }
    
    def calculate_allocation_with_verification(
        self, 
        tiers: int, 
        min_users: int, 
        max_users: int, 
        last_tier_allocation: float,
        user_scale_factor: float = None,
        token_multiplier: float = None,
        tier_1_users: int = 2000
    ) -> AllocationResult:
        """
        Calculate allocation with 5 rounds of verification, always returning Excel results.
        
        After 5 verification rounds, always return the result even if validation fails.
        Validation errors are collected and included in the result for Excel output.
        
        Args:
            tiers: Number of tiers (4-10)
            min_users: Minimum total users
            max_users: Maximum total users
            last_tier_allocation: Fixed token amount for last tier users
            user_scale_factor: User scaling factor (default: 0.4)
            token_multiplier: Token multiplier (default: 3.0)
            tier_1_users: Number of users in Tier 1 (default: 2000)
            
        Returns:
            AllocationResult with verification rounds and validation errors
        """
        MAX_VERIFICATION_ROUNDS = 5
        
        try:
            self.logger.info(f"Starting allocation with {MAX_VERIFICATION_ROUNDS} verification rounds: {tiers} tiers, "
                           f"{min_users}-{max_users} users, last_tier_allocation={last_tier_allocation}")
            
            # Start with the optimized allocation method
            initial_result = self.calculate_optimized_allocation_with_adjustments(
                tiers=tiers,
                min_users=min_users,
                max_users=max_users,
                last_tier_allocation=last_tier_allocation,
                user_scale_factor=user_scale_factor,
                token_multiplier=token_multiplier,
                tier_1_users=tier_1_users
            )
            
            current_allocation = initial_result.tiers
            verification_rounds = 1
            
            self.logger.info(f"Initial allocation completed: {initial_result.total_users} users, {initial_result.total_tokens:.1f} tokens")
            
            # Perform verification rounds
            for round_num in range(2, MAX_VERIFICATION_ROUNDS + 1):
                self.logger.info(f"Starting verification round {round_num}")
                
                # Validate current allocation and collect all errors
                is_valid, validation_errors = self.validate_constraints_collect_errors(
                    current_allocation, min_users, max_users, last_tier_allocation, tier_1_users
                )
                
                if is_valid:
                    self.logger.info(f"Verification round {round_num}: All constraints satisfied")
                    break
                else:
                    self.logger.info(f"Verification round {round_num}: Found {len(validation_errors)} validation errors")
                    for error in validation_errors[:3]:  # Log first 3 errors
                        self.logger.debug(f"  - {error}")
                    
                    # Try to fix the allocation by adjusting parameters
                    if round_num < MAX_VERIFICATION_ROUNDS:
                        # Try with adjusted user scale factor
                        adjusted_scale_factor = (user_scale_factor or self.DEFAULT_USER_SCALE_FACTOR) * (0.9 + (round_num * 0.05))
                        adjusted_scale_factor = min(0.8, max(0.2, adjusted_scale_factor))
                        
                        try:
                            adjusted_result = self.calculate_optimized_allocation_with_adjustments(
                                tiers=tiers,
                                min_users=min_users,
                                max_users=max_users,
                                last_tier_allocation=last_tier_allocation,
                                user_scale_factor=adjusted_scale_factor,
                                token_multiplier=token_multiplier,
                                tier_1_users=tier_1_users
                            )
                            
                            if adjusted_result.is_valid:
                                current_allocation = adjusted_result.tiers
                                self.logger.info(f"Verification round {round_num}: Improved allocation found")
                            else:
                                self.logger.info(f"Verification round {round_num}: Could not improve allocation, keeping current best")
                        except Exception as e:
                            self.logger.warning(f"Verification round {round_num}: Adjustment failed: {str(e)}")
                    
                    verification_rounds = round_num
            
            # Final validation after all verification rounds
            final_is_valid, final_validation_errors = self.validate_constraints_collect_errors(
                current_allocation, min_users, max_users, last_tier_allocation, tier_1_users
            )
            
            # Create final result
            total_users = sum(tier.recipients for tier in current_allocation)
            total_tokens = sum(tier.total_tokens for tier in current_allocation)
            
            # Determine error message
            error_message = None
            if not final_is_valid:
                if len(final_validation_errors) == 1:
                    error_message = final_validation_errors[0]
                else:
                    error_message = f"Multiple validation errors found: {len(final_validation_errors)} issues"
            
            # Create result with verification information
            result = AllocationResult(
                tiers=current_allocation,
                total_users=total_users,
                total_tokens=total_tokens,
                is_valid=final_is_valid,
                error_message=error_message,
                efficiency_metrics=getattr(initial_result, 'efficiency_metrics', None),
                verification_rounds=verification_rounds,
                validation_errors=final_validation_errors if not final_is_valid else None
            )
            
            self.logger.info(f"Allocation with verification completed: {verification_rounds} rounds, "
                           f"{'Valid' if final_is_valid else 'Invalid'} with {len(final_validation_errors) if not final_is_valid else 0} errors")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Allocation with verification failed: {str(e)}")
            # Even in case of failure, return a basic result for Excel output
            return AllocationResult(
                tiers=[],
                total_users=0,
                total_tokens=0,
                is_valid=False,
                error_message=f"Allocation failed: {str(e)}",
                verification_rounds=verification_rounds if 'verification_rounds' in locals() else 0,
                validation_errors=[f"Allocation failed: {str(e)}"]
            )