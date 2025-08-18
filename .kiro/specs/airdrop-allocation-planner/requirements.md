# Requirements Document

## Introduction

This feature involves creating a Python command-line program that generates strategic airdrop token allocation plans for ERC20 tokens. The program will segment users into configurable tiers (4-10 tiers) and distribute a fixed allocation of 5,000,000 ABC tokens across these tiers based on user value, with tier 1 being the most valuable users. The token price is set at $1.00 for FDV calculation. The program outputs detailed allocation plans as Excel files with timestamps.

## Requirements

### Requirement 1

**User Story:** As a token project manager, I want to configure the number of user tiers for airdrop allocation, so that I can segment users based on their value to the project.

#### Acceptance Criteria

1. WHEN the program is executed THEN it SHALL accept a tier parameter between 4 and 10 (inclusive)
2. IF the tier parameter is less than 4 or greater than 10 THEN the program SHALL report an error and exit
3. WHEN tiers are configured THEN tier 1 SHALL always contain exactly 2000 users regardless of total tier count
4. WHEN more tiers are configured THEN the average airdrop amounts between adjacent tiers SHALL be closer in value

### Requirement 2

**User Story:** As a token project manager, I want to control the total number of eligible users within a specified range, so that I can manage the scope of the airdrop campaign.

#### Acceptance Criteria

1. WHEN the program is executed THEN it SHALL accept minimum and maximum user count parameters
2. WHEN user counts are specified THEN the program SHALL distribute users across all tiers within the min-max range
3. IF the program cannot create a valid allocation plan within the user count constraints THEN it SHALL report an error
4. WHEN users are distributed THEN the total user count SHALL fall within the specified min-max range

### Requirement 3

**User Story:** As a token project manager, I want to ensure lower-tier users receive a minimum token amount, so that all participants get meaningful value from the airdrop.

#### Acceptance Criteria

1. WHEN the program is executed THEN it SHALL accept a minimum airdrop amount parameter
2. WHEN allocation is calculated THEN the lowest tier users SHALL receive tokens no less than the specified minimum amount
3. IF the minimum amount constraint cannot be satisfied with the given parameters THEN the program SHALL report an error
4. WHEN minimum amounts are enforced THEN the total allocation SHALL still approximate 5,000,000 tokens

### Requirement 4

**User Story:** As a token project manager, I want the program to distribute the 5,000,000 token allocation strategically across tiers with dramatic differences, so that higher tiers receive significantly more tokens per user but have much fewer users.

#### Acceptance Criteria

1. WHEN allocation is calculated THEN the total distributed tokens SHALL be close to 5,000,000 ABC tokens
2. WHEN tiers are assigned tokens THEN tier 1 SHALL receive a distinct allocation for its 2000 users
3. WHEN remaining tiers (2-N) are assigned tokens THEN higher tier numbers SHALL have dramatically fewer users but significantly more tokens per user
4. WHEN token amounts are calculated THEN they SHALL use thousand-based numbers (1000, 2000, 5000, 10000, 20000, etc.) and be rounded to 1 decimal place for precision
5. WHEN users are distributed THEN there SHALL be obvious and substantial differences between each tier, with each higher tier having approximately 50% fewer users than the previous tier
6. WHEN tokens per user are calculated THEN each higher tier SHALL receive at least 2x more tokens per user than the previous tier

### Requirement 5

**User Story:** As a token project manager, I want the program to generate comprehensive timestamped Excel reports, so that I can track and compare different allocation scenarios over time.

#### Acceptance Criteria

1. WHEN the program completes successfully THEN it SHALL generate an Excel file in an output folder
2. WHEN the Excel file is created THEN the filename SHALL include the current timestamp
3. WHEN the Excel file is generated THEN it SHALL contain columns: Tier, User Category, Recipients, Tokens per User, Total Tokens, % of Supply, Est. Value per User, Selection Criteria
4. WHEN Est. Value per User is calculated THEN it SHALL use $1.00 as the token price
5. WHEN % of Supply is calculated THEN it SHALL be based on the 1,000,000,000 total token supply

### Requirement 6

**User Story:** As a token project manager, I want the program to run via command line with configurable parameters, so that I can easily test different allocation scenarios.

#### Acceptance Criteria

1. WHEN the program is executed THEN it SHALL accept command-line parameters for tier count, min/max users, and minimum airdrop amount
2. WHEN invalid parameters are provided THEN the program SHALL display helpful error messages
3. WHEN the program runs THEN it SHALL validate all input parameters before processing
4. WHEN the program completes THEN it SHALL display a summary of the generated allocation plan
### Requirement 7

**User Story:** As a token project manager, I want the program to use consistent token pricing for valuation calculations, so that I can assess the monetary value of allocations.

#### Acceptance Criteria

1. WHEN value calculations are performed THEN the program SHALL use $1.00 as the token price
2. WHEN FDV is referenced THEN it SHALL be calculated as $1,000,000,000 (1B tokens × $1.00)
3. WHEN Est. Value per User is calculated THEN it SHALL be tokens per user × $1.00
4. WHEN percentage of supply is calculated THEN it SHALL use 1,000,000,000 as the total supply denominator

### Requirement 8

**User Story:** As a token project manager, I want tier allocations to use thousand-based numbers with dramatic differences, so that the tier structure is clear and meaningful for different user segments.

#### Acceptance Criteria

1. WHEN tokens per user are calculated THEN they SHALL use round thousand-based numbers (1000, 2000, 5000, 10000, 20000, 23000, etc.)
2. WHEN tier structure is created THEN each higher tier SHALL have dramatically more tokens per user (minimum 2x increase)
3. WHEN tier structure is created THEN each higher tier SHALL have significantly fewer users (approximately 50% reduction)
4. WHEN allocation is distributed THEN the differences between tiers SHALL be obvious and substantial
5. WHEN user counts are calculated THEN they SHALL also prefer thousand-based numbers where possible (1000, 2000, 3000, 5000, etc.)