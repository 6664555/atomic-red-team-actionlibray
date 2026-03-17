"""
InputArgument class representing an input argument for an atomic test
"""

from typing import Any, Optional
from dataclasses import dataclass
from enum import Enum


class ArgumentType(Enum):
    STRING = "string"
    PATH = "path"
    URL = "url"
    INTEGER = "integer"
    BOOLEAN = "boolean"


@dataclass
class InputArgument:
    """Represents an input argument for an atomic test"""

    name: str
    description: str
    type: ArgumentType
    default: Optional[Any] = None

    def __post_init__(self):
        """Validate the argument after initialization"""
        if not self.name:
            raise ValueError("Input argument must have a name")
        if not isinstance(self.type, ArgumentType):
            # Try to convert string to enum
            try:
                self.type = ArgumentType(self.type.lower())
            except ValueError:
                raise ValueError(f"Invalid argument type: {self.type}")

    def validate(self, value: Any) -> Any:
        """Validate a value against the argument type"""
        if value is None:
            if self.default is not None:
                return self.default
            raise ValueError(f"Argument '{self.name}' cannot be None")

        if self.type == ArgumentType.STRING:
            return str(value)
        elif self.type == ArgumentType.PATH:
            # Path validation - ensure it's a string
            path = str(value)
            # Basic path validation
            if ".." in path and ".." not in self.default:
                # Warning but not error
                pass
            return path
        elif self.type == ArgumentType.URL:
            url = str(value)
            # Basic URL validation
            if not (url.startswith("http://") or url.startswith("https://")):
                # Not a strict validation, just a warning
                pass
            return url
        elif self.type == ArgumentType.INTEGER:
            try:
                return int(value)
            except (ValueError, TypeError):
                raise ValueError(f"Argument '{self.name}' must be an integer")
        elif self.type == ArgumentType.BOOLEAN:
            if isinstance(value, bool):
                return value
            if isinstance(value, str):
                lower_val = value.lower()
                if lower_val in ("true", "yes", "1", "on"):
                    return True
                elif lower_val in ("false", "no", "0", "off"):
                    return False
            raise ValueError(f"Argument '{self.name}' must be a boolean")
        else:
            # Unknown type, just return as-is
            return value

    def to_dict(self) -> dict:
        """Convert argument to dictionary representation"""
        return {
            "name": self.name,
            "description": self.description,
            "type": self.type.value,
            "default": self.default,
        }

    @classmethod
    def from_dict(cls, name: str, data: dict) -> "InputArgument":
        """Create an InputArgument from YAML dictionary"""
        description = data.get("description", "")
        type_str = data.get("type", "string")
        default = data.get("default")

        # Convert type string to enum
        try:
            arg_type = ArgumentType(type_str.lower())
        except ValueError:
            # Fall back to string for unknown types
            arg_type = ArgumentType.STRING

        return cls(
            name=name,
            description=description,
            type=arg_type,
            default=default,
        )