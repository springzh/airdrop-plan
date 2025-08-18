# Design Document

## Overview

The Airdrop Allocation Planner is a Python command-line application that generates strategic token distribution plans for ERC20 airdrops. The system takes configurable parameters (tier count, user ranges, minimum allocation) and produces optimized allocation strategies that distribute 5,000,000 ABC tokens across user tiers, with tier 1 users receiving priority allocation and remaining tiers sharing equal token pools.

## Architecture

### High-Level Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   CLI Interface │───▶│  Allocation      │───▶│   Excel         │
│   (argparse)    │    │  Engine          │    │   Generator     │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌──────────────────┐
                       │   Validation     │
                       │   & Error        │
                       │   Handling       │
                       └──────────────────┘
```

### Core Components

1. **CLI Interface**: Handles command-line argument parsing and validation
2. **Allocation Engine**: Core business logic for calculating tier distributions
3. **Excel Generator**: Creates formatted Excel output with timestamp
4. **Validation Module**: Ensures all constraints are met before processing

## Components and Interfaces

### 1. CLI Interface (`cli.py`)

**Purpose**: Handle command-line interactions and parameter validation

**Key Functions**:
- `parse_arguments()`: Parse and validate CLI parameters
- `main()`: Entry point orchestrating the entire process

**Parameters**:
- `--tiers`: Number of tiers (4-10)
- `--min-users`: Minimum total users
- `--max-users`: Maximum total users  
- `--min-allocation`: Minimum tokens for lowest tier users

### 2. Allocation Engine (`allocation_engine.py`)

**Purpose**: Calculate optimal token distribution across tiers

**Key Classes**:

```python
class TierAllocation:
    tier: int
    user_category: str
    recipients: int
    tokens_per_user: float
    total_tokens: float
    percent_of_supply: float
    est_value_per_user: float
    selection_criteria: str

class AllocationEngine:
    def calculate_allocation(self, tiers, min_users, max_users, min_allocation) -> List[TierAllocation]
    def validate_constraints(self, allocation) -> bool
    def optimize_distribution(self, allocation) -> List[TierAllocation]
```

**Algorithm Strategy**:
1. Reserve allocation for Tier 1 (2000 users) with thousand-based tokens per user
2. Calculate remaining tokens for tiers 2-N
3. Distribute remaining tokens with dramatic differences - each higher tier gets ~2x more tokens per user
4. Determine user counts per tier with ~50% reduction for each higher tier
5. Round all values to thousand-based numbers (1000, 2000, 5000, 10000, 20000, 23000, etc.)
6. Validate minimum allocation constraint and dramatic tier differences
7. Adjust if constraints cannot be met while maintaining thousand-based structure

### 3. Excel Generator (`excel_generator.py`)

**Purpose**: Create formatted Excel reports with comprehensive allocation data

**Key Functions**:
- `generate_report(allocation_data, output_path)`: Create Excel file
- `format_currency(value)`: Format monetary values
- `calculate_timestamp()`: Generate timestamp for filename

**Excel Structure**:
- Sheet: "Airdrop Allocation Plan"
- Columns: Tier, User Category, Recipients, Tokens per User, Total Tokens, % of Supply, Est. Value per User, Selection Criteria
- Summary row with totals

### 4. Validation Module (`validator.py`)

**Purpose**: Ensure all business rules and constraints are satisfied

**Key Validations**:
- Tier count within 4-10 range
- User count within specified min-max range
- Minimum allocation constraint satisfied
- Total allocation approximately equals 5,000,000 tokens
- Tier 1 has exactly 2000 users

## Data Models

### Token Configuration
```python
@dataclass
class TokenConfig:
    name: str = "ABC Token"
    ticker: str = "ABC"
    decimals: int = 18
    total_supply: int = 1_000_000_000
    airdrop_allocation: int = 5_000_000
    token_price: float = 1.00
```

### Allocation Result
```python
@dataclass
class AllocationResult:
    tiers: List[TierAllocation]
    total_users: int
    total_tokens: float
    is_valid: bool
    error_message: Optional[str]
```

## Error Handling

### Input Validation Errors
- Invalid tier count (< 4 or > 10)
- Invalid user range (min > max)
- Impossible constraints (min allocation too high)

### Calculation Errors
- Cannot satisfy minimum allocation constraint
- User count outside specified range
- Mathematical precision issues

### File System Errors
- Cannot create output directory
- Permission issues writing Excel file
- Disk space limitations

**Error Response Strategy**:
- Clear, actionable error messages
- Suggest parameter adjustments when possible
- Graceful exit with appropriate error codes

## Testing Strategy

### Unit Tests
- **CLI Module**: Parameter parsing, validation logic
- **Allocation Engine**: Distribution algorithms, constraint checking
- **Excel Generator**: File creation, formatting accuracy
- **Validator**: All business rule validations

### Integration Tests
- **End-to-End Scenarios**: Complete workflow from CLI to Excel output
- **Edge Cases**: Boundary conditions for tier counts and user ranges
- **Error Scenarios**: Invalid inputs and constraint violations

### Test Data Sets
- Minimum configuration (4 tiers, 50K users)
- Maximum configuration (10 tiers, 100K users)
- Edge cases (tight constraints, minimum allocations)
- Invalid inputs for error handling verification

### Performance Tests
- Large user counts (100K+ users)
- Complex tier configurations (10 tiers)
- Excel generation with large datasets

## Implementation Notes

### Allocation Algorithm Details

**Tier 1 Strategy**:
- Fixed 2000 users
- Receives base allocation using thousand-based numbers (e.g., 1000, 2000, or 3000 tokens per user)
- Serves as foundation for dramatic tier differences

**Tiers 2-N Strategy**:
- Dramatic token per user increases (minimum 2x per tier)
- Significant user count reductions (~50% per tier)
- All values rounded to thousand-based numbers
- Higher tiers become increasingly exclusive with much higher rewards

**Mathematical Approach**:
1. Start with Tier 1: 2000 users at thousand-based tokens per user (e.g., 1000-3000)
2. For each higher tier: double tokens per user, halve user count
3. Round all values to nearest thousand-based numbers (1000, 2000, 5000, 10000, 20000, 23000, etc.)
4. Adjust final tier to consume remaining token allocation
5. Validate that total allocation ≈ 5,000,000 tokens
6. Ensure minimum allocation constraint is satisfied
7. Verify dramatic differences between all tiers

**Example Tier Structure (5 tiers, targeting 5M tokens)**:
- Tier 1: 2000 users × 1000 tokens = 2,000,000 tokens (base tier)
- Tier 2: 15000 users × 100 tokens = 1,500,000 tokens (10x fewer tokens, 7.5x more users)
- Tier 3: 8000 users × 200 tokens = 1,600,000 tokens (2x more tokens, ~50% fewer users)
- Tier 4: 4000 users × 400 tokens = 1,600,000 tokens (2x more tokens, 50% fewer users)
- Tier 5: 2000 users × 1000 tokens = 2,000,000 tokens (2.5x more tokens, 50% fewer users)
- Total: 31K users, 8.7M tokens

Note: Algorithm will adjust proportionally to meet 5M token target while maintaining thousand-based numbers and dramatic tier differences.

### Excel Formatting
- Professional styling with headers
- Currency formatting for value columns
- Percentage formatting for supply percentages
- Summary statistics at bottom
- Timestamp in filename: `airdrop_plan_YYYYMMDD_HHMMSS.xlsx`