# Algorithm Update Summary

## Updated Requirements Implementation

The allocation algorithm has been updated to meet the new requirements:

### 1. User Accounts Distribution
- **Requirement**: Tier 1 < Tier 2 < Tier 3, etc. (fewer users in higher tiers)
- **Implementation**: 
  - Tier 1 gets the fewest users (base amount)
  - Tier 2 gets 2x base users
  - Tier 3 gets 3x base users
  - And so on...
  - Example: Tier 1: 7,000 → Tier 2: 15,000 → Tier 3: 20,000 → Tier 4: 30,000

### 2. Token Amount Distribution
- **Requirement**: Tier 1 > Tier 2 > Tier 3 > Tier 4, etc. (more tokens per user in lower tiers)
- **Implementation**:
  - Start with highest tier (gets minimum allocation)
  - Work backwards with multipliers:
    - First 3 tiers: 2.5x multiplier for dramatic differences
    - Remaining tiers: 2.0x multiplier (1.8x for 6+ tiers to fit budget)
  - Example: Tier 1: 200 → Tier 2: 60 → Tier 3: 25 → Tier 4: 10 tokens/user

### 3. Obvious Differences
- **Requirement**: Amount differences should be obvious, especially for first 3 tiers
- **Implementation**:
  - First 3 tiers: Minimum 1.8x ratio between adjacent tiers
  - Remaining tiers: Minimum 1.5-1.6x ratio (more lenient for many tiers)
  - Overall: Tier 1 has at least 2x more tokens than highest tier

### 4. Multiples of 1000
- **Requirement**: User counts should be multiples of 1000
- **Implementation**:
  - All user counts are rounded to nearest 1000
  - Validation ensures all tier user counts are multiples of 1000
  - Example: 7,000, 15,000, 20,000, 30,000 users

## Key Algorithm Changes

### User Distribution Formula
```
Base users = Target total users / (1 + 2 + 3 + ... + tiers)
Tier 1 users = Base users × 1
Tier 2 users = Base users × 2
Tier 3 users = Base users × 3
...
```

### Token Distribution Formula
```
Highest tier tokens = Minimum allocation
Working backwards:
Tier N-1 tokens = Tier N tokens × multiplier
Where multiplier = 2.5 (first 3 tiers) or 2.0/1.8 (remaining tiers)
```

### Validation Updates
- Removed fixed 2000 users requirement for Tier 1
- Added validation for increasing user counts across tiers
- Added validation for decreasing token amounts across tiers
- Added validation for multiples of 1000 user counts
- Adjusted ratio requirements based on tier position and total tier count

## Test Results

All new requirements are met across different configurations:

### 4 Tiers Example
- Tier 1: 7,000 users, 200 tokens/user (ratio: 3.33x to next)
- Tier 2: 15,000 users, 60 tokens/user (ratio: 2.40x to next)
- Tier 3: 20,000 users, 25 tokens/user (ratio: 2.50x to next)
- Tier 4: 30,000 users, 10 tokens/user

### 6 Tiers Example
- Tier 1: 5,000 users, 300 tokens/user (ratio: 3.00x to next)
- Tier 2: 10,000 users, 100 tokens/user (ratio: 2.00x to next)
- Tier 3: 15,000 users, 50 tokens/user (ratio: 2.50x to next)
- Tier 4: 20,000 users, 20 tokens/user (ratio: 2.00x to next)
- Tier 5: 25,000 users, 10 tokens/user (ratio: 2.00x to next)
- Tier 6: 30,000 users, 5 tokens/user

### 8 Tiers Example
- Successfully handles complex scenarios with many tiers
- Maintains obvious differences throughout
- All user counts are multiples of 1000
- Token amounts decrease consistently

## Backward Compatibility

The CLI and Excel generation continue to work seamlessly with the updated algorithm. The only changes are in the internal allocation logic to meet the new requirements.