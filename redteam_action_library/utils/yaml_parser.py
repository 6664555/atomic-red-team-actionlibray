"""
YAML parsing utilities for Atomic Red Team files
"""

import yaml
import os
from typing import Dict, Any, List, Optional
import glob


def parse_yaml_file(file_path: str) -> Dict[str, Any]:
    """Parse a YAML file"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def find_yaml_files(atomics_path: str) -> List[str]:
    """Find all YAML files in the atomics directory"""
    pattern = os.path.join(atomics_path, "**", "*.yaml")
    all_files = glob.glob(pattern, recursive=True)

    # Filter out files in Indexes and src directories
    filtered_files = []
    for file_path in all_files:
        # Normalize path
        normalized = os.path.normpath(file_path)
        parts = normalized.split(os.sep)

        # Skip if in Indexes directory
        if "Indexes" in parts:
            continue

        # Skip if in src directory (subtechnique source files)
        if "src" in parts:
            continue

        # Skip if in bin directory
        if "bin" in parts:
            continue

        filtered_files.append(file_path)

    return filtered_files


def load_technique_yaml(file_path: str) -> Dict[str, Any]:
    """Load a technique YAML file and return parsed data"""
    data = parse_yaml_file(file_path)

    # Check if this looks like a technique YAML
    if "attack_technique" not in data:
        raise ValueError(f"Not a technique YAML (missing attack_technique): {file_path}")

    # Extract technique ID from filename or data
    technique_id = data.get("attack_technique")
    if not technique_id:
        # Try to extract from filename
        filename = os.path.basename(file_path)
        technique_id = os.path.splitext(filename)[0]

    # Check for atomic_tests
    if "atomic_tests" not in data:
        raise ValueError(f"Not a technique YAML (missing atomic_tests): {file_path}")

    return {
        "technique_id": technique_id,
        "display_name": data.get("display_name", ""),
        "atomic_tests": data.get("atomic_tests", []),
        "file_path": file_path,
    }


def load_windows_index(index_path: str) -> Dict[str, Any]:
    """Load the windows-index.yaml file"""
    return parse_yaml_file(index_path)


def get_tactic_from_technique(technique_id: str, index_data: Dict[str, Any]) -> Optional[str]:
    """Get the tactic for a given technique ID from index data"""
    for tactic, techniques in index_data.items():
        if technique_id in techniques:
            return tactic
    return None