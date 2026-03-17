"""
Dependency class representing a prerequisite for an atomic test
"""

from typing import Optional
from dataclasses import dataclass
import subprocess
import sys


@dataclass
class Dependency:
    """Represents a dependency or prerequisite for an atomic test"""

    description: str
    prereq_command: Optional[str] = None
    get_prereq_command: Optional[str] = None

    def __post_init__(self):
        """Validate the dependency after initialization"""
        if not self.description:
            raise ValueError("Dependency must have a description")

    def check(self) -> bool:
        """Check if the dependency is satisfied"""
        if not self.prereq_command:
            # No check command, assume satisfied
            return True

        try:
            # Execute the prerequisite check command
            # Note: This is a simplified implementation
            # In production, should handle different executors (powershell, cmd, etc.)
            result = subprocess.run(
                self.prereq_command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, subprocess.SubprocessError):
            return False

    def get(self) -> bool:
        """Attempt to get the missing dependency"""
        if not self.get_prereq_command:
            return False

        try:
            result = subprocess.run(
                self.get_prereq_command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=120
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, subprocess.SubprocessError):
            return False

    def to_dict(self) -> dict:
        """Convert dependency to dictionary representation"""
        return {
            "description": self.description,
            "prereq_command": self.prereq_command,
            "get_prereq_command": self.get_prereq_command,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Dependency":
        """Create a Dependency from YAML dictionary"""
        description = data.get("description", "")
        prereq_command = data.get("prereq_command")
        get_prereq_command = data.get("get_prereq_command")

        # Clean up commands (remove leading/trailing whitespace)
        if prereq_command:
            prereq_command = prereq_command.strip()
        if get_prereq_command:
            get_prereq_command = get_prereq_command.strip()

        return cls(
            description=description,
            prereq_command=prereq_command,
            get_prereq_command=get_prereq_command,
        )