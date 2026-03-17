"""
Argument replacement utilities for Atomic Red Team tests
"""

import os
import re
from typing import Dict, Any, Optional, List


class ArgumentReplacer:
    """Replace arguments in command strings with actual values"""

    # Special variables that should be replaced
    SPECIAL_VARIABLES = {
        'PathToAtomicsFolder': None,  # Set during initialization
        'PathToPayloads': None,
    }

    def __init__(self, atomics_path: str):
        """Initialize with path to atomics folder"""
        self.atomics_path = os.path.abspath(atomics_path)
        self.SPECIAL_VARIABLES['PathToAtomicsFolder'] = self.atomics_path
        self.SPECIAL_VARIABLES['PathToPayloads'] = os.path.join(
            self.atomics_path, '..', 'ExternalPayloads'
        )

    def replace_arguments(self, command: str, arguments: Dict[str, Any] = None,
                         special_vars: Dict[str, str] = None) -> str:
        """
        Replace #{argument} placeholders with actual values.

        Also replaces special variables like #{PathToAtomicsFolder}.
        """
        if arguments is None:
            arguments = {}

        if special_vars is None:
            special_vars = {}

        # Start with the command
        result = command

        # Replace special variables first
        all_special = {**self.SPECIAL_VARIABLES, **special_vars}
        for var_name, var_value in all_special.items():
            if var_value is not None:
                placeholder = f'#{{{var_name}}}'
                result = result.replace(placeholder, var_value)

        # Replace regular arguments
        for arg_name, arg_value in arguments.items():
            placeholder = f'#{{{arg_name}}}'
            # Convert value to string
            str_value = str(arg_value)
            result = result.replace(placeholder, str_value)

        # Replace environment variables (optional)
        # Format: #{env:VAR_NAME}
        env_pattern = r'#\{env:([^}]+)\}'
        for match in re.finditer(env_pattern, result):
            env_var = match.group(1)
            env_value = os.environ.get(env_var, '')
            result = result.replace(match.group(0), env_value)

        return result

    def extract_arguments(self, command: str) -> List[str]:
        """Extract argument names from a command string"""
        pattern = r'#\{([^}]+)\}'
        matches = re.findall(pattern, command)

        # Filter out special variables
        args = []
        for match in matches:
            if match not in self.SPECIAL_VARIABLES and not match.startswith('env:'):
                args.append(match)

        return args

    def validate_command_arguments(self, command: str,
                                  provided_args: Dict[str, Any]) -> Dict[str, str]:
        """
        Validate that all required arguments are provided.

        Returns a dictionary of missing arguments.
        """
        required_args = set(self.extract_arguments(command))
        provided_arg_names = set(provided_args.keys())

        missing = required_args - provided_arg_names

        # Check if missing args are special variables
        missing_non_special = []
        for arg in missing:
            if arg not in self.SPECIAL_VARIABLES:
                missing_non_special.append(arg)

        return {
            'missing': missing_non_special,
            'extra': provided_arg_names - required_args,
            'required': list(required_args),
        }


def replace_arguments(command: str, arguments: Dict[str, Any] = None,
                     atomics_path: str = None) -> str:
    """Convenience function for simple argument replacement"""
    if atomics_path:
        replacer = ArgumentReplacer(atomics_path)
        return replacer.replace_arguments(command, arguments)
    else:
        # Simple replacement without special variables
        if arguments is None:
            arguments = {}

        result = command
        for arg_name, arg_value in arguments.items():
            placeholder = f'#{{{arg_name}}}'
            result = result.replace(placeholder, str(arg_value))
        return result