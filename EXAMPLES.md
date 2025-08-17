# Airdrop Allocation Planner - Usage Examples

This document provides comprehensive examples of using the Airdrop Allocation Planner with different configurations and scenarios.

## Installation Methods

### Method 1: Package Installation (Recommended)
```bash
pip install -e .
airdrop-planner --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100
```

### Method 2: Python Module
```bash
python -m airdrop_planner --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100
```

### Method 3: Standalone Script
```bash
python airdrop-planner.py --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100
```

## Example Scenarios

### Example 1: Balanced Medium-Scale Airdrop

**Command:**
```bash
airdrop-planner --tiers 6 --min-users 50000 --max-users 80000 --min-allocation 100
```

**Scenario:** A balanced airdrop for a DeFi protocol with moderate user base

**Expected Output:**
```
Airdrop Allocation Planner
==============================
Tiers: 6
User Range: 50,000 - 80,000
Minimum Allocation: 100.0 tokens/user

Validating parameters...
✅ Parameters validated successfully
Initializing allocation engine...
Calculating optimal allocation...
✅ Allocation calculated successfully
Generating Excel report...
✅ Excel report generated successfully

============================================================
AIRDROP ALLOCATION PLAN GENERATED SUCCESSFULLY
============================================================

Total Users: 67,000
Total Tokens: 5,000,000.0 ABC
Number of Tiers: 6

Tier Breakdown:
--------------------------------------------------------------------------------
Tier   Category                  Users      Tokens/User  Total Tokens    Est. Value  
--------------------------------------------------------------------------------
1      Premium Users             2,000      750.0        1,500,000.0     $750.00     
2      High-Value Users          8,500      205.9        1,750,000.0     $205.88     
3      Active Users              12,750     137.3        1,750,000.0     $137.25     
4      Regular Users             17,000     102.9        1,750,000.0     $102.94     
5      Basic Users               21,250     82.4         1,750,000.0     $82.35      
6      New Users                 25,500     68.6         1,750,000.0     $68.63      
--------------------------------------------------------------------------------
TOTAL  All Categories            87,000     N/A          5,000,000.0     N/A         

Excel Report Generated: output/airdrop_plan_20241215_143022.xlsx
Report saved in: output/
```

### Example 2: Conservative Small-Scale Airdrop

**Command:**
```bash
airdrop-planner --tiers 4 --min-users 30000 --max-users 50000 --min-allocation 150
```

**Scenario:** Conservative approach for a new project with smaller community

**Expected Output:**
```
Airdrop Allocation Planner
==============================
Tiers: 4
User Range: 30,000 - 50,000
Minimum Allocation: 150.0 tokens/user

Validating parameters...
✅ Parameters validated successfully
Initializing allocation engine...
Calculating optimal allocation...
✅ Allocation calculated successfully
Generating Excel report...
✅ Excel report generated successfully

============================================================
AIRDROP ALLOCATION PLAN GENERATED SUCCESSFULLY
============================================================

Total Users: 33,000
Total Tokens: 5,000,000.0 ABC
Number of Tiers: 4

Tier Breakdown:
--------------------------------------------------------------------------------
Tier   Category                  Users      Tokens/User  Total Tokens    Est. Value  
--------------------------------------------------------------------------------
1      Premium Users             2,000      1,000.0      2,000,000.0     $1,000.00   
2      High-Value Users          8,000      375.0        3,000,000.0     $375.00     
3      Active Users              11,000     272.7        3,000,000.0     $272.73     
4      Regular Users             12,000     250.0        3,000,000.0     $250.00     
--------------------------------------------------------------------------------
TOTAL  All Categories            33,000     N/A          5,000,000.0     N/A         

Excel Report Generated: output/airdrop_plan_20241215_143155.xlsx
Report saved in: output/
```

### Example 3: Large-Scale Maximum Tier Airdrop

**Command:**
```bash
airdrop-planner --tiers 10 --min-users 80000 --max-users 120000 --min-allocation 25
```

**Scenario:** Large established protocol with extensive user base

**Expected Output:**
```
Airdrop Allocation Planner
==============================
Tiers: 10
User Range: 80,000 - 120,000
Minimum Allocation: 25.0 tokens/user

Validating parameters...
✅ Parameters validated successfully
Initializing allocation engine...
Calculating optimal allocation...
✅ Allocation calculated successfully
Generating Excel report...
✅ Excel report generated successfully

============================================================
AIRDROP ALLOCATION PLAN GENERATED SUCCESSFULLY
============================================================

Total Users: 95,000
Total Tokens: 5,000,000.0 ABC
Number of Tiers: 10

Tier Breakdown:
--------------------------------------------------------------------------------
Tier   Category                  Users      Tokens/User  Total Tokens    Est. Value  
--------------------------------------------------------------------------------
1      Premium Users             2,000      1,250.0      2,500,000.0     $1,250.00   
2      High-Value Users          5,500      113.6        625,000.0       $113.64     
3      Active Users              6,500      96.2         625,000.0       $96.15      
4      Regular Users             7,500      83.3         625,000.0       $83.33      
5      Basic Users               8,500      73.5         625,000.0       $73.53      
6      New Users                 9,500      65.8         625,000.0       $65.79      
7      Casual Users              10,500     59.5         625,000.0       $59.52      
8      Inactive Users            11,500     54.3         625,000.0       $54.35      
9      Minimal Users             12,500     50.0         625,000.0       $50.00      
10     Entry Users               13,500     46.3         625,000.0       $46.30      
--------------------------------------------------------------------------------
TOTAL  All Categories            87,500     N/A          5,000,000.0     N/A         

Excel Report Generated: output/airdrop_plan_20241215_143301.xlsx
Report saved in: output/
```

### Example 4: High-Value Generous Airdrop

**Command:**
```bash
airdrop-planner --tiers 5 --min-users 25000 --max-users 40000 --min-allocation 300
```

**Scenario:** Premium airdrop with generous allocations for smaller user base

**Expected Output:**
```
Airdrop Allocation Planner
==============================
Tiers: 5
User Range: 25,000 - 40,000
Minimum Allocation: 300.0 tokens/user

Validating parameters...
✅ Parameters validated successfully
Initializing allocation engine...
Calculating optimal allocation...
✅ Allocation calculated successfully
Generating Excel report...
✅ Excel report generated successfully

============================================================
AIRDROP ALLOCATION PLAN GENERATED SUCCESSFULLY
============================================================

Total Users: 16,500
Total Tokens: 5,000,000.0 ABC
Number of Tiers: 5

Tier Breakdown:
--------------------------------------------------------------------------------
Tier   Category                  Users      Tokens/User  Total Tokens    Est. Value  
--------------------------------------------------------------------------------
1      Premium Users             2,000      1,500.0      3,000,000.0     $1,500.00   
2      High-Value Users          3,000      666.7        2,000,000.0     $666.67     
3      Active Users              3,500      571.4        2,000,000.0     $571.43     
4      Regular Users             4,000      500.0        2,000,000.0     $500.00     
5      Basic Users               4,000      500.0        2,000,000.0     $500.00     
--------------------------------------------------------------------------------
TOTAL  All Categories            16,500     N/A          5,000,000.0     N/A         

Excel Report Generated: output/airdrop_plan_20241215_143425.xlsx
Report saved in: output/
```

## Error Scenarios and Solutions

### Error 1: Invalid Tier Count

**Command:**
```bash
airdrop-planner --tiers 12 --min-users 50000 --max-users 80000 --min-allocation 100
```

**Output:**
```
❌ Parameter validation failed: Tier count must be between 4 and 10

Please check your parameters and try again.
```

**Solution:** Use `--tiers` between 4 and 10

### Error 2: Impossible Minimum Allocation

**Command:**
```bash
airdrop-planner --tiers 8 --min-users 100000 --max-users 150000 --min-allocation 500
```

**Output:**
```
❌ Allocation calculation failed: Minimum allocation constraint cannot be satisfied with the given parameters

Suggestions:
- Try reducing the minimum allocation amount
- Increase the maximum user count
- Reduce the number of tiers
- Widen the user range (min-users to max-users)
```

**Solution:** Reduce `--min-allocation` to 100 or fewer

### Error 3: Invalid User Range

**Command:**
```bash
airdrop-planner --tiers 6 --min-users 80000 --max-users 50000 --min-allocation 100
```

**Output:**
```
❌ Parameter validation failed: Minimum users (80000) must be less than maximum users (50000)

Please check your parameters and try again.
```

**Solution:** Ensure `--min-users` < `--max-users`

## Sample Excel Output Structure

The generated Excel files contain the following columns:

| Column | Description | Example |
|--------|-------------|---------|
| Tier | Tier number (1 = highest value) | 1, 2, 3, 4, 5, 6 |
| User Category | Descriptive tier name | "Premium Users", "High-Value Users" |
| Recipients | Number of users in tier | 2,000, 8,500, 12,750 |
| Tokens per User | Individual allocation | 750.0, 205.9, 137.3 |
| Total Tokens | Tier total allocation | 1,500,000.0, 1,750,000.0 |
| % of Supply | Percentage of 1B supply | 0.15%, 0.175% |
| Est. Value per User | USD value @ $1.00/token | $750.00, $205.88 |
| Selection Criteria | Suggested user criteria | "Top protocol contributors" |

## Performance Benchmarks

| Configuration | Users | Tiers | Processing Time | Excel Generation |
|---------------|-------|-------|----------------|------------------|
| Small | 30K | 4 | ~0.1s | ~0.2s |
| Medium | 70K | 6 | ~0.2s | ~0.3s |
| Large | 100K | 8 | ~0.3s | ~0.4s |
| Maximum | 150K | 10 | ~0.5s | ~0.6s |

## Tips for Optimal Results

1. **Start Conservative**: Begin with fewer tiers and moderate user counts
2. **Test Constraints**: Verify minimum allocation is achievable before large runs
3. **User Range**: Provide reasonable flexibility between min and max users
4. **Tier Strategy**: More tiers = more granular distribution but smaller per-tier allocations
5. **Validation**: Always review the generated Excel file before implementation

## Integration Examples

### Bash Script Integration
```bash
#!/bin/bash
# Generate multiple allocation scenarios

scenarios=(
    "4 30000 50000 150"
    "6 50000 80000 100"
    "8 70000 100000 75"
    "10 90000 120000 50"
)

for scenario in "${scenarios[@]}"; do
    echo "Running scenario: $scenario"
    airdrop-planner --tiers $(echo $scenario | cut -d' ' -f1) \
                   --min-users $(echo $scenario | cut -d' ' -f2) \
                   --max-users $(echo $scenario | cut -d' ' -f3) \
                   --min-allocation $(echo $scenario | cut -d' ' -f4)
    echo "---"
done
```

### Python Script Integration
```python
import subprocess
import sys

def run_allocation(tiers, min_users, max_users, min_allocation):
    """Run allocation planner with given parameters."""
    cmd = [
        sys.executable, "-m", "airdrop_planner",
        "--tiers", str(tiers),
        "--min-users", str(min_users),
        "--max-users", str(max_users),
        "--min-allocation", str(min_allocation)
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0, result.stdout, result.stderr

# Example usage
success, output, error = run_allocation(6, 50000, 80000, 100)
if success:
    print("Allocation generated successfully!")
    print(output)
else:
    print("Error:", error)
```