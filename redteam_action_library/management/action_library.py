"""
ActionLibrary class for managing and querying atomic tests
"""

import os
from typing import Dict, List, Optional, Any, Set
from pathlib import Path

from .atomic_technique import AtomicTechnique
from ..utils.yaml_parser import (
    load_windows_index,
    load_technique_yaml,
    find_yaml_files,
    get_tactic_from_technique,
)


class ActionLibrary:
    """Main class for managing the action library"""

    # Post-exploitation tactics (based on analysis)
    POST_EXPLOITATION_TACTICS = {
        "privilege-escalation",
        "defense-evasion",
        "credential-access",
        "discovery",
        "lateral-movement",
        "collection",
        "command-and-control",
        "exfiltration",
        "impact",
        # Optional: persistence and execution might also be considered
        "persistence",
        "execution",
    }

    # Tactics to exclude (non-post-exploitation)
    EXCLUDED_TACTICS = {
        "initial-access",
        "reconnaissance",
        "resource-development",
    }

    # Technique patterns to exclude (e.g., phishing)
    EXCLUDED_TECHNIQUE_PATTERNS = [
        r"^T15[0-9]{2}",  # T15xx series (reconnaissance/resource development)
        r"^T1566",  # Phishing
        r"^T1133",  # External Remote Services
    ]

    def __init__(self, atomics_path: Optional[str] = None):
        self.atomics_path = atomics_path
        self.techniques: Dict[str, AtomicTechnique] = {}  # technique_id -> AtomicTechnique
        self.tactic_to_techniques: Dict[str, List[str]] = {}  # tactic -> list of technique_ids
        self.index_data: Optional[Dict[str, Any]] = None
        self.loaded = False

    def load_atomics_folder(self, atomics_path: Optional[str] = None) -> None:
        """Load all atomic tests from the atomics folder"""
        if atomics_path:
            self.atomics_path = atomics_path

        if not self.atomics_path or not os.path.exists(self.atomics_path):
            raise ValueError(f"Atomics path does not exist: {self.atomics_path}")

        print(f"Loading atomics from: {self.atomics_path}")

        # Load windows index
        index_path = os.path.join(self.atomics_path, "Indexes", "windows-index.yaml")
        if os.path.exists(index_path):
            self.index_data = load_windows_index(index_path)
            print(f"Loaded windows index with {len(self.index_data)} tactics")
        else:
            print("Warning: windows-index.yaml not found")
            self.index_data = {}

        # Find all YAML files
        yaml_files = find_yaml_files(self.atomics_path)
        print(f"Found {len(yaml_files)} YAML files")

        # Load each YAML file
        for yaml_file in yaml_files:
            try:
                self._load_technique_yaml(yaml_file)
            except Exception as e:
                print(f"Error loading {yaml_file}: {e}")

        self.loaded = True
        print(f"Loaded {len(self.techniques)} techniques with {self.get_total_tests()} tests")

    def _load_technique_yaml(self, yaml_file: str) -> None:
        """Load a single technique YAML file"""
        data = load_technique_yaml(yaml_file)
        technique_id = data["technique_id"]

        # Get tactic from index
        tactic = None
        if self.index_data:
            tactic = get_tactic_from_technique(technique_id, self.index_data)

        # Create the technique
        technique = AtomicTechnique.from_yaml_data(data, tactic=tactic, platform="windows")

        # Store the technique
        self.techniques[technique_id] = technique

        # Update tactic mapping
        if tactic:
            if tactic not in self.tactic_to_techniques:
                self.tactic_to_techniques[tactic] = []
            if technique_id not in self.tactic_to_techniques[tactic]:
                self.tactic_to_techniques[tactic].append(technique_id)

    def filter_by_platform(self, platform: str) -> "ActionLibrary":
        """Filter techniques by platform (returns new filtered library)"""
        filtered = ActionLibrary(self.atomics_path)
        filtered.index_data = self.index_data

        for tech_id, technique in self.techniques.items():
            # Check if any test supports the platform
            supported_tests = technique.get_tests_for_platform(platform)
            if supported_tests:
                # Create a new technique with only supported tests
                filtered_tech = AtomicTechnique(
                    attack_technique=technique.attack_technique,
                    display_name=technique.display_name,
                    tactic=technique.tactic,
                    platform=platform,
                )
                for test in supported_tests:
                    filtered_tech.add_test(test)
                filtered.techniques[tech_id] = filtered_tech

                # Update tactic mapping
                if technique.tactic:
                    if technique.tactic not in filtered.tactic_to_techniques:
                        filtered.tactic_to_techniques[technique.tactic] = []
                    filtered.tactic_to_techniques[technique.tactic].append(tech_id)

        filtered.loaded = True
        return filtered

    def filter_post_exploitation(self) -> "ActionLibrary":
        """Filter to only include post-exploitation tactics"""
        filtered = ActionLibrary(self.atomics_path)
        filtered.index_data = self.index_data

        for tech_id, technique in self.techniques.items():
            tactic = technique.tactic
            if tactic in self.POST_EXPLOITATION_TACTICS:
                filtered.techniques[tech_id] = technique

                # Update tactic mapping
                if tactic:
                    if tactic not in filtered.tactic_to_techniques:
                        filtered.tactic_to_techniques[tactic] = []
                    filtered.tactic_to_techniques[tactic].append(tech_id)

        filtered.loaded = True
        return filtered

    def filter_excluded_tactics(self) -> "ActionLibrary":
        """Filter out excluded tactics (non-post-exploitation)"""
        filtered = ActionLibrary(self.atomics_path)
        filtered.index_data = self.index_data

        for tech_id, technique in self.techniques.items():
            tactic = technique.tactic
            if tactic not in self.EXCLUDED_TACTICS:
                filtered.techniques[tech_id] = technique

                # Update tactic mapping
                if tactic:
                    if tactic not in filtered.tactic_to_techniques:
                        filtered.tactic_to_techniques[tactic] = []
                    filtered.tactic_to_techniques[tactic].append(tech_id)

        filtered.loaded = True
        return filtered

    def get_technique(self, technique_id: str) -> Optional[AtomicTechnique]:
        """Get a technique by ID"""
        return self.techniques.get(technique_id)

    def get_tests_for_technique(self, technique_id: str) -> List[Any]:
        """Get all tests for a technique"""
        technique = self.get_technique(technique_id)
        if technique:
            return technique.tests
        return []

    def get_tactics(self) -> List[str]:
        """Get all tactics present in the library"""
        return sorted(list(self.tactic_to_techniques.keys()))

    def get_techniques_for_tactic(self, tactic: str) -> List[AtomicTechnique]:
        """Get all techniques for a given tactic"""
        technique_ids = self.tactic_to_techniques.get(tactic, [])
        return [self.techniques[tech_id] for tech_id in technique_ids if tech_id in self.techniques]

    def get_total_tests(self) -> int:
        """Get total number of atomic tests in the library"""
        total = 0
        for technique in self.techniques.values():
            total += len(technique.tests)
        return total

    def search_tests(self, keyword: str, search_fields: List[str] = None) -> List[Any]:
        """Search tests by keyword in specified fields"""
        if search_fields is None:
            search_fields = ["name", "description"]

        results = []
        for technique in self.techniques.values():
            for test in technique.tests:
                for field in search_fields:
                    if hasattr(test, field):
                        value = getattr(test, field, "")
                        if keyword.lower() in str(value).lower():
                            results.append(test)
                            break  # Don't add same test multiple times
        return results

    def get_all_tests(self) -> List[Any]:
        """Get all atomic tests in the library"""
        tests = []
        for technique in self.techniques.values():
            tests.extend(technique.tests)
        return tests

    def to_dict(self) -> Dict[str, Any]:
        """Convert library to dictionary representation"""
        return {
            "loaded": self.loaded,
            "atomics_path": self.atomics_path,
            "technique_count": len(self.techniques),
            "test_count": self.get_total_tests(),
            "tactics": self.get_tactics(),
            "techniques": {
                tech_id: tech.to_dict()
                for tech_id, tech in self.techniques.items()
            },
            "tactic_mapping": self.tactic_to_techniques,
        }