"""
AtomicTechnique class representing an ATT&CK technique with atomic tests
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from ..core.atomic_test import AtomicTest


@dataclass
class AtomicTechnique:
    """Represents an ATT&CK technique with its atomic tests"""

    attack_technique: str  # e.g., "T1003"
    display_name: str  # e.g., "OS Credential Dumping"
    tests: List[AtomicTest] = field(default_factory=list)

    # Additional metadata
    tactic: Optional[str] = None  # e.g., "credential-access"
    platform: Optional[str] = None  # e.g., "windows"

    def __post_init__(self):
        """Validate the technique after initialization"""
        if not self.attack_technique:
            raise ValueError("Atomic technique must have an attack technique ID")
        if not self.display_name:
            raise ValueError("Atomic technique must have a display name")

    @property
    def technique_id(self) -> str:
        """Alias for attack_technique"""
        return self.attack_technique

    def add_test(self, test: AtomicTest):
        """Add an atomic test to this technique"""
        # Set technique ID on test if not already set
        if not test.attack_technique:
            test.attack_technique = self.attack_technique
        if not test.display_name:
            test.display_name = self.display_name
        self.tests.append(test)

    def get_test_by_name(self, name: str) -> Optional[AtomicTest]:
        """Get a test by name"""
        for test in self.tests:
            if test.name == name:
                return test
        return None

    def get_test_by_guid(self, guid: str) -> Optional[AtomicTest]:
        """Get a test by GUID"""
        for test in self.tests:
            if test.guid == guid:
                return test
        return None

    def get_tests_for_platform(self, platform: str) -> List[AtomicTest]:
        """Get tests that support the given platform"""
        return [test for test in self.tests if test.supports_platform(platform)]

    def get_tests_requiring_elevation(self) -> List[AtomicTest]:
        """Get tests that require elevation"""
        return [test for test in self.tests if test.requires_elevation()]

    def to_dict(self) -> Dict[str, Any]:
        """Convert technique to dictionary representation"""
        return {
            "attack_technique": self.attack_technique,
            "display_name": self.display_name,
            "tactic": self.tactic,
            "platform": self.platform,
            "test_count": len(self.tests),
            "tests": [test.to_dict() for test in self.tests],
        }

    @classmethod
    def from_yaml_data(cls, data: Dict[str, Any], tactic: str = None,
                      platform: str = None) -> "AtomicTechnique":
        """Create an AtomicTechnique from YAML data"""
        attack_technique = data.get("technique_id")
        display_name = data.get("display_name", "")
        tests_data = data.get("atomic_tests", [])

        # Create the technique
        technique = cls(
            attack_technique=attack_technique,
            display_name=display_name,
            tactic=tactic,
            platform=platform,
        )

        # Add tests
        for test_data in tests_data:
            test = AtomicTest.from_yaml_dict(
                test_data,
                technique_id=attack_technique,
                display_name=display_name
            )
            technique.add_test(test)

        return technique