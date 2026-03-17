"""
AtomicTest class representing a single atomic test from Atomic Red Team YAML
"""

import uuid
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum

from .input_argument import InputArgument
from .dependency import Dependency
from .executor import Executor


class Platform(Enum):
    WINDOWS = "windows"
    LINUX = "linux"
    MACOS = "macos"
    IAAS = "iaas"
    CONTAINERS = "containers"
    AZURE_AD = "azure-ad"
    OFFICE_365 = "office-365"
    GOOGLE_WORKSPACE = "google-workspace"


@dataclass
class AtomicTest:
    """Represents a single atomic test case from Atomic Red Team YAML"""

    # Basic metadata
    name: str
    auto_generated_guid: str
    description: str
    supported_platforms: List[str]

    # Test definition
    input_arguments: Dict[str, InputArgument] = field(default_factory=dict)
    dependencies: List[Dependency] = field(default_factory=list)
    executor: Optional[Executor] = None
    cleanup_command: Optional[str] = None

    # Additional metadata
    attack_technique: Optional[str] = None  # e.g., "T1003"
    display_name: Optional[str] = None  # e.g., "OS Credential Dumping"
    dependency_executor_name: Optional[str] = None

    def __post_init__(self):
        """Validate the test after initialization"""
        if not self.name:
            raise ValueError("Atomic test must have a name")
        if not self.auto_generated_guid:
            raise ValueError("Atomic test must have a GUID")
        # Try to parse GUID
        try:
            uuid.UUID(self.auto_generated_guid)
        except ValueError:
            # Not a valid UUID, but we'll accept it
            pass

    @property
    def guid(self) -> str:
        """Alias for auto_generated_guid"""
        return self.auto_generated_guid

    @property
    def id(self) -> str:
        """Unique identifier for the test (GUID)"""
        return self.guid

    def supports_platform(self, platform: str) -> bool:
        """Check if this test supports the given platform"""
        return platform.lower() in [p.lower() for p in self.supported_platforms]

    def requires_elevation(self) -> bool:
        """Check if this test requires elevation (administrator privileges)"""
        if self.executor:
            return self.executor.elevation_required
        return False

    def get_input_argument(self, name: str) -> Optional[InputArgument]:
        """Get an input argument by name"""
        return self.input_arguments.get(name)

    def validate_input_arguments(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Validate input arguments against defined schema"""
        validated = {}
        for arg_name, input_arg in self.input_arguments.items():
            if arg_name in args:
                value = args[arg_name]
                # Validate type if validation function exists
                if hasattr(input_arg, 'validate'):
                    validated_value = input_arg.validate(value)
                else:
                    validated_value = value
                validated[arg_name] = validated_value
            elif input_arg.default is not None:
                # Use default value
                validated[arg_name] = input_arg.default
            else:
                raise ValueError(f"Missing required input argument: {arg_name}")
        return validated

    def check_dependencies(self) -> Dict[str, bool]:
        """Check if all dependencies are satisfied"""
        results = {}
        for dep in self.dependencies:
            results[dep.description] = dep.check()
        return results

    def get_missing_dependencies(self) -> List[Dependency]:
        """Get list of dependencies that are not satisfied"""
        missing = []
        for dep in self.dependencies:
            if not dep.check():
                missing.append(dep)
        return missing

    def to_dict(self) -> Dict[str, Any]:
        """Convert test to dictionary representation"""
        result = {
            "name": self.name,
            "auto_generated_guid": self.guid,
            "description": self.description,
            "supported_platforms": self.supported_platforms,
            "input_arguments": {name: arg.to_dict() for name, arg in self.input_arguments.items()},
            "dependencies": [dep.to_dict() for dep in self.dependencies],
            "requires_elevation": self.requires_elevation(),
            "attack_technique": self.attack_technique,
            "display_name": self.display_name,
        }
        if self.executor:
            result["executor"] = self.executor.to_dict()
        if self.cleanup_command:
            result["cleanup_command"] = self.cleanup_command
        return result

    @classmethod
    def from_yaml_dict(cls, data: Dict[str, Any], technique_id: str = None,
                      display_name: str = None) -> "AtomicTest":
        """Create an AtomicTest from YAML dictionary"""
        # Extract basic fields
        name = data.get("name", "")
        guid = data.get("auto_generated_guid", "")
        description = data.get("description", "")
        supported_platforms = data.get("supported_platforms", [])

        # Parse input arguments
        input_arguments = {}
        input_args_data = data.get("input_arguments", {})
        for arg_name, arg_data in input_args_data.items():
            input_arguments[arg_name] = InputArgument.from_dict(arg_name, arg_data)

        # Parse dependencies
        dependencies = []
        deps_data = data.get("dependencies", [])
        for dep_data in deps_data:
            dependencies.append(Dependency.from_dict(dep_data))

        # Parse executor
        executor_data = data.get("executor")
        executor = None
        if executor_data:
            executor = Executor.from_dict(executor_data)

        # Get cleanup command
        cleanup_command = data.get("cleanup_command")

        # Create the test
        test = cls(
            name=name,
            auto_generated_guid=guid,
            description=description,
            supported_platforms=supported_platforms,
            input_arguments=input_arguments,
            dependencies=dependencies,
            executor=executor,
            cleanup_command=cleanup_command,
            attack_technique=technique_id,
            display_name=display_name,
        )

        # Set dependency executor name if present
        test.dependency_executor_name = data.get("dependency_executor_name")

        return test