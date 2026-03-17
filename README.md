# Red Team Action Library

A Python library for managing and executing Atomic Red Team tests, specifically designed for integration with LLM+MCTS red team algorithms.

## Overview

This library provides:
- **Atomic Test Management**: Load, parse, and manage Atomic Red Team YAML files
- **Windows Post-Exploitation Focus**: Filter for Windows-specific, post-exploitation phase actions
- **Red Team Algorithm Integration**: APIs for LLM layer building and MCTS action selection
- **Execution Result Storage**: Store and reuse execution results (credentials, file paths, etc.)
- **Invoke-AtomicRedTeam Compatibility**: Support for GetPrereqs and InputArgs patterns

## Installation

```bash
pip install -e .
```

## Quick Start

```python
from redteam_action_library import RedTeamActionLibrary

# Initialize with path to atomics folder
library = RedTeamActionLibrary("path/to/atomics")

# Get library summary
summary = library.get_library_summary()
print(f"Loaded {summary['total_tests']} tests across {summary['total_techniques']} techniques")

# Scan for LLM layer building
scan_result = library.scan_for_layer_building()
print(f"Available tactics: {list(scan_result['tactics'])}")

# Get available actions for MCTS
actions = library.get_available_actions({
    'tactic': 'credential-access',
    'dependency_satisfied': True
})

# Execute an action
result = library.execute_action("action-guid-here", {
    "file_name": "test.txt"
})
print(f"Success: {result.success}, Output: {result.output}")
```

## Command Line Interface

```bash
# List all tactics
rtal --atomics-path ./atomics --list-tactics

# List techniques in a tactic
rtal --atomics-path ./atomics --list-techniques --tactic credential-access

# Get action details
rtal --atomics-path ./atomics --get-action 96345bfc-8ae7-4b6a-80b7-223200f24ef9

# Execute an action
rtal --atomics-path ./atomics --execute 96345bfc-8ae7-4b6a-80b7-223200f24ef9 --parameters '{"file_name": "test.txt"}'

# Get prerequisites
rtal --atomics-path ./atomics --get-prereqs 96345bfc-8ae7-4b6a-80b7-223200f24ef9
```

## Architecture

### Core Classes
- `AtomicTest`: Represents a single atomic test from YAML
- `AtomicTechnique`: ATT&CK technique with multiple tests
- `Executor`: Base class for command execution (PowerShell, CMD, etc.)
- `ExecutionResult`: Result of test execution
- `ActionLibrary`: Main library for loading and querying tests
- `ExecutionResultStore`: Storage for execution results and extracted data
- `RedTeamActionLibrary`: Main API for red team algorithm integration

### Post-Exploitation Filtering
The library automatically filters for Windows post-exploitation tactics:
- Privilege Escalation
- Defense Evasion
- Credential Access
- Discovery
- Lateral Movement
- Collection
- Command and Control
- Exfiltration
- Impact

Excluded: Initial Access, Reconnaissance, Resource Development

## Integration with LLM+MCTS Red Team Algorithm

The library provides specialized APIs for the red team algorithm described in the research proposal:

### Layer Building (LLM)
```python
scan_result = library.scan_for_layer_building(current_context)
# Returns hierarchical structure for LLM understanding
```

### Action Selection (MCTS)
```python
actions = library.get_available_actions(filters)
graph_info = library.get_action_graph_info(action_id)
success_prob = library.estimate_success_probability(action_id, context)
```

### Execution
```python
# Standard execution
result = library.execute_action(action_id, parameters)

# Get prerequisites only
result = library.execute_action(action_id, get_prereqs=True)

# Check prerequisites
prereqs = library.check_prerequisites(action_id)
```

### Result Storage and Reuse
```python
# Store results with extracted data
library.store_execution_result(action_id, result, {
    "credentials": {"user": "admin", "hash": "abc123"},
    "file_paths": ["C:\\temp\\secret.txt"]
})

# Find reusable data
credentials = library.find_reusable_data("credentials")
file_paths = library.find_reusable_data("file_paths")
```

## Development

### Setup
```bash
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -e ".[dev,cli]"
```

### Running Tests
```bash
pytest tests/
```

### Project Structure
```
redteam_action_library/
├── core/           # Core classes (AtomicTest, Executor, etc.)
├── management/     # Library management (ActionLibrary, ResultStore)
├── api/            # Red team algorithm API
├── utils/          # Utilities (YAML parsing, argument replacement)
└── cli/            # Command-line interface
```

## License

MIT

## Acknowledgments

- [Atomic Red Team](https://github.com/redcanaryco/atomic-red-team) for the test definitions
- [MITRE ATT&CK](https://attack.mitre.org/) for the framework
- [Invoke-AtomicRedTeam](https://github.com/redcanaryco/invoke-atomicredteam) for inspiration