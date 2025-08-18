"""
Core data models for the Airdrop Allocation Planner.
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class TokenConfig:
    """Configuration for the token being airdropped."""
    name: str = "ABC Token"
    ticker: str = "ABC"
    decimals: int = 18
    total_supply: int = 1_000_000_000
    airdrop_allocation: int = 3_000_000
    token_price: float = 1.0


@dataclass
class TierAllocation:
    """Represents the allocation details for a specific tier."""
    tier: int
    user_category: str
    recipients: int
    tokens_per_user: float
    total_tokens: float
    percent_of_supply: float
    est_value_per_user: float
    selection_criteria: str


@dataclass
class AllocationResult:
    """Result of the allocation calculation process."""
    tiers: List[TierAllocation]
    total_users: int
    total_tokens: float
    is_valid: bool
    error_message: Optional[str] = None
    efficiency_metrics: Optional[dict] = None
    verification_rounds: int = 0
    validation_errors: List[str] = None