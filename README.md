# Airdrop Allocation Planner

A Python command-line tool that generates strategic airdrop token allocation plans for ERC20 tokens. The program segments users into configurable tiers (4-10 tiers) and distributes a fixed allocation of 5,000,000 ABC tokens across these tiers based on user value, with tier 1 being the most valuable users.

## Features

- **Configurable Tier System**: Support for 4-10 user tiers with tier 1 always containing exactly 2000 users
- **Strategic Token Distribution**: 5,000,000 ABC token allocation with tier 1 priority and equal distribution for remaining tiers
- **Flexible User Constraints**: Configurable minimum and maximum user counts with constraint validation
- **Minimum Allocation Guarantee**: Ensures lowest tier users receive meaningful token amounts
- **Professional Excel Reports**: Timestamped Excel files with comprehensive allocation data
- **Token Valuation**: Built-in $1.00 token pricing for FDV calculations (1B total supply)

## Installation

### Option 1: Install as Package (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd airdrop-allocation-planner

# Install the package
pip install -e .

# Run using the installed command
airdrop-planner --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100
```

### Option 2: Run as Python Module

```bash
# Clone the repository
git clone <repository-url>
cd airdrop-allocation-planner

# Install dependencies
pip install -r requirements.txt

# Run as module
python -m airdrop_planner --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100
```

## Usage

### Command Line Parameters

- `--tiers`: Number of user tiers (4-10, required)
- `--min-users`: Minimum total number of users (required)
- `--max-users`: Maximum total number of users (required)
- `--min-allocation`: Minimum token allocation for lowest tier users (required)

### Basic Usage Examples

#### Example 1: Medium-scale airdrop with 6 tiers
```bash
airdrop-planner --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100
```

#### Example 2: Small-scale airdrop with minimum tiers
```bash
airdrop-planner --tiers 4 --min-users 30000 --max-users 50000 --min-allocation 50
```

#### Example 3: Large-scale airdrop with maximum tiers
```bash
airdrop-planner --tiers 10 --min-users 80000 --max-users 120000 --min-allocation 25
```

#### Example 4: High-value airdrop with generous minimum allocation
```bash
airdrop-planner --tiers 5 --min-users 40000 --max-users 60000 --min-allocation 200
```

### Running as Python Module

If you prefer to run without installing:

```bash
python -m airdrop_planner --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100
```

## Output

The program generates timestamped Excel files in the `output/` directory with the following structure:

### Excel Report Columns

- **Tier**: User tier number (1 = highest value users)
- **User Category**: Descriptive category name for the tier
- **Recipients**: Number of users in this tier
- **Tokens per User**: Individual token allocation (rounded to 1 decimal place)
- **Total Tokens**: Total tokens allocated to this tier
- **% of Supply**: Percentage of the 1B total token supply
- **Est. Value per User**: Estimated USD value per user (@ $1.00/token)
- **Selection Criteria**: Suggested criteria for user selection

### Sample Output Structure

```
Tier 1: Premium Users        - 2,000 users   - 1,500.0 tokens/user
Tier 2: High-Value Users     - 8,500 users   - 294.1 tokens/user  
Tier 3: Active Users         - 12,750 users  - 196.1 tokens/user
Tier 4: Regular Users        - 17,000 users  - 147.1 tokens/user
Tier 5: Basic Users          - 21,250 users  - 117.6 tokens/user
Tier 6: New Users            - 25,500 users  - 98.0 tokens/user

Total: 87,000 users, 5,000,000 ABC tokens
```

## Token Economics

- **Total Supply**: 1,000,000,000 ABC tokens
- **Airdrop Allocation**: 5,000,000 ABC tokens (0.5% of supply)
- **Token Price**: $1.00 (for valuation calculations)
- **Fully Diluted Valuation**: $1,000,000,000

## Allocation Strategy

### Tier 1 (Premium Users)
- Fixed 2,000 users regardless of total tier count
- Receives priority allocation with higher tokens per user
- Typically 25-40% of total airdrop allocation

### Tiers 2-N (Remaining Tiers)
- Equal total token allocation per tier
- User count varies inversely with tier value
- Maintains descending tokens-per-user progression
- User distribution optimized within min/max constraints

## Validation Rules

The program validates all parameters before processing:

- **Tier Count**: Must be between 4 and 10 (inclusive)
- **User Range**: min-users must be less than max-users
- **Minimum Allocation**: Must be achievable within the 5M token budget
- **Constraint Satisfaction**: All parameters must be mathematically compatible

## Error Handling

Common error scenarios and solutions:

### "Parameter validation failed: Tier count must be between 4 and 10"
- Adjust `--tiers` parameter to be within the valid range

### "Minimum allocation constraint cannot be satisfied"
- Reduce `--min-allocation` value
- Increase `--max-users` to allow more users
- Reduce `--tiers` to have fewer tiers competing for tokens

### "Cannot create valid allocation within user count constraints"
- Widen the user range (increase max-users or decrease min-users)
- Adjust minimum allocation requirements
- Try different tier configurations

## Development

### Running Tests

```bash
# Install development dependencies
pip install -e .

# Run all tests
python -m pytest

# Run specific test categories
python -m pytest test_cli.py                    # CLI tests
python -m pytest test_allocation_engine.py      # Core algorithm tests
python -m pytest test_excel_generator.py        # Excel generation tests
python -m pytest test_validator.py              # Validation tests
python -m pytest test_integration.py            # End-to-end tests
```

### Project Structure

```
airdrop_planner/
├── __init__.py              # Package initialization
├── __main__.py              # Module entry point
├── cli.py                   # Command-line interface
├── allocation_engine.py     # Core allocation algorithms
├── excel_generator.py       # Excel report generation
├── validator.py             # Parameter validation
└── models.py               # Data models and configurations

tests/
├── test_cli.py             # CLI testing
├── test_allocation_engine.py # Algorithm testing
├── test_excel_generator.py  # Excel generation testing
├── test_validator.py        # Validation testing
├── test_integration.py      # End-to-end testing
└── test_*.py               # Additional test suites

output/                     # Generated Excel reports
requirements.txt            # Python dependencies
setup.py                   # Package configuration
README.md                  # This file
```

## Requirements Traceability

This implementation satisfies the following requirements:

- **Requirement 6.1**: Command-line parameters for tier count, min/max users, and minimum airdrop amount
- **Requirement 6.4**: Summary display of generated allocation plan and helpful error messages

## License

[Add your license information here]

## Contributing

[Add contribution guidelines here]

## Support

For issues and questions:
1. Check the error handling section above
2. Review the validation rules
3. Try adjusting parameters based on error messages
4. [Add contact information or issue tracker]