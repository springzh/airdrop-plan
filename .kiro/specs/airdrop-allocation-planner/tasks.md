# Implementation Plan

- [x] 1. Set up project structure and core data models
  - Create directory structure with main modules (cli.py, allocation_engine.py, excel_generator.py, validator.py)
  - Implement TokenConfig and AllocationResult dataclasses with proper type hints
  - Create __init__.py files and basic project setup
  - _Requirements: 6.1, 6.3_

- [x] 2. Implement core validation module
  - Create Validator class with methods for tier count, user range, and constraint validation
  - Write unit tests for all validation scenarios including edge cases
  - Implement clear error message generation for different validation failures
  - _Requirements: 1.2, 2.3, 3.3, 6.2_

- [x] 3. Build allocation engine with tier distribution logic
  - Implement TierAllocation dataclass with all required fields
  - Create AllocationEngine class with calculate_allocation method
  - Code the algorithm for Tier 1 fixed allocation (2000 users) and equal distribution for remaining tiers
  - Write unit tests for allocation calculations with various tier configurations
  - _Requirements: 1.1, 1.4, 4.1, 4.2, 4.3, 4.5_

- [x] 4. Implement constraint satisfaction and optimization
  - Add validate_constraints method to ensure minimum allocation requirements
  - Implement optimize_distribution method to adjust allocations within user count ranges
  - Create error handling for impossible constraint scenarios
  - Write unit tests for constraint validation and optimization logic
  - _Requirements: 2.2, 3.1, 3.2, 3.3, 4.4_

- [x] 5. Create Excel report generation functionality
  - Implement ExcelGenerator class with generate_report method
  - Code Excel formatting with proper columns: Tier, User Category, Recipients, Tokens per User, Total Tokens, % of Supply, Est. Value per User, Selection Criteria
  - Add timestamp generation for filenames and output directory creation
  - Write unit tests for Excel generation and file creation
  - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 7.3_

- [x] 6. Build command-line interface with argument parsing
  - Create CLI module with argparse for --tiers, --min-users, --max-users, --min-allocation parameters
  - Implement parameter validation and help text generation
  - Add main() function to orchestrate the complete workflow
  - Write unit tests for CLI argument parsing and validation
  - _Requirements: 6.1, 6.2, 6.3, 6.4_

- [x] 7. Integrate all components and add comprehensive error handling
  - Connect CLI, validation, allocation engine, and Excel generator components
  - Implement end-to-end workflow with proper error propagation
  - Add logging and user-friendly error messages for all failure scenarios
  - Create integration tests for complete workflow scenarios
  - _Requirements: 2.3, 3.3, 6.2, 6.4_

- [x] 8. Add calculation accuracy and token pricing features
  - Implement 1 decimal place rounding for token amounts throughout the system
  - Add $1.00 token price calculations for Est. Value per User column
  - Implement percentage of supply calculations using 1B total supply
  - Write unit tests for all monetary and percentage calculations
  - _Requirements: 4.4, 5.4, 5.5, 7.1, 7.2, 7.3, 7.4_

- [x] 9. Create comprehensive test suite and edge case handling
  - Write integration tests for minimum (4 tiers) and maximum (10 tiers) configurations
  - Add tests for boundary conditions and edge cases (tight constraints, large user counts)
  - Implement performance tests for large datasets and complex tier configurations
  - Create test data sets covering all requirement scenarios
  - _Requirements: 1.2, 2.2, 2.3, 3.2, 3.3_

- [x] 10. Finalize project with documentation and executable setup
  - Create requirements.txt with all dependencies (pandas, openpyxl, argparse)
  - Add README.md with usage instructions and examples
  - Create main entry point script for command-line execution
  - Add example command-line usage and sample output files
  - _Requirements: 6.1, 6.4_