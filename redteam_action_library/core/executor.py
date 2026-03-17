"""
Executor classes for executing atomic test commands
"""

from typing import Optional, Dict, Any
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
import subprocess
import sys
import os


from .execution_result import ExecutionResult


class Executor(ABC):
    """Base class for command executors"""

    def __init__(self, name: str, command: str,
                 elevation_required: bool = False,
                 cleanup_command: Optional[str] = None):
        self.name = name
        self.command = command
        self.elevation_required = elevation_required
        self.cleanup_command = cleanup_command

    @abstractmethod
    def execute(self, command: str, arguments: Dict[str, Any] = None,
                timeout: int = 120) -> ExecutionResult:
        """Execute a command with optional arguments"""
        pass

    def cleanup(self) -> ExecutionResult:
        """Execute the cleanup command if available"""
        if not self.cleanup_command:
            return ExecutionResult(
                success=True,
                output="No cleanup command",
                error="",
                exit_code=0,
                duration=0.0
            )
        return self.execute(self.cleanup_command)

    def to_dict(self) -> dict:
        """Convert executor to dictionary representation"""
        return {
            "name": self.name,
            "command": self.command,
            "elevation_required": self.elevation_required,
            "cleanup_command": self.cleanup_command,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Executor":
        """Create an Executor from YAML dictionary"""
        name = data.get("name", "")
        command = data.get("command", "")
        elevation_required = data.get("elevation_required", False)
        cleanup_command = data.get("cleanup_command")

        # Create appropriate executor based on name
        executor_name = name.lower()
        if executor_name == "powershell":
            return PowerShellExecutor(
                command=command,
                elevation_required=elevation_required,
                cleanup_command=cleanup_command
            )
        elif executor_name in ["command_prompt", "cmd", "command prompt"]:
            return CmdExecutor(
                command=command,
                elevation_required=elevation_required,
                cleanup_command=cleanup_command
            )
        elif executor_name == "sh":
            return ShExecutor(
                command=command,
                elevation_required=elevation_required,
                cleanup_command=cleanup_command
            )
        elif executor_name == "bash":
            return BashExecutor(
                command=command,
                elevation_required=elevation_required,
                cleanup_command=cleanup_command
            )
        else:
            # Default to generic executor
            return GenericExecutor(
                name=name,
                command=command,
                elevation_required=elevation_required,
                cleanup_command=cleanup_command
            )


class PowerShellExecutor(Executor):
    """Executor for PowerShell commands"""

    def __init__(self, command: str, elevation_required: bool = False,
                 cleanup_command: Optional[str] = None):
        super().__init__("powershell", command, elevation_required, cleanup_command)

    def execute(self, command: str, arguments: Dict[str, Any] = None,
                timeout: int = 120) -> ExecutionResult:
        """Execute a PowerShell command"""
        import time
        start_time = time.time()

        try:
            # Build the full command
            full_command = self._build_command(command, arguments)

            # Execute
            result = subprocess.run(
                ["powershell.exe", "-Command", full_command],
                capture_output=True,
                text=True,
                timeout=timeout,
                shell=True
            )

            duration = time.time() - start_time

            return ExecutionResult(
                success=result.returncode == 0,
                output=result.stdout,
                error=result.stderr,
                exit_code=result.returncode,
                duration=duration
            )
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            return ExecutionResult(
                success=False,
                output="",
                error=f"Command timed out after {timeout} seconds",
                exit_code=-1,
                duration=duration
            )
        except Exception as e:
            duration = time.time() - start_time
            return ExecutionResult(
                success=False,
                output="",
                error=str(e),
                exit_code=-1,
                duration=duration
            )

    def _build_command(self, command: str, arguments: Dict[str, Any] = None) -> str:
        """Build the full command with arguments replaced"""
        if not arguments:
            return command

        # Simple argument replacement
        result = command
        for key, value in arguments.items():
            placeholder = f"#{{{key}}}"
            result = result.replace(placeholder, str(value))
        return result


class CmdExecutor(Executor):
    """Executor for command prompt commands"""

    def __init__(self, command: str, elevation_required: bool = False,
                 cleanup_command: Optional[str] = None):
        super().__init__("command_prompt", command, elevation_required, cleanup_command)

    def execute(self, command: str, arguments: Dict[str, Any] = None,
                timeout: int = 120) -> ExecutionResult:
        """Execute a command prompt command"""
        import time
        start_time = time.time()

        try:
            # Build the full command
            full_command = self._build_command(command, arguments)

            # Execute
            result = subprocess.run(
                ["cmd.exe", "/c", full_command],
                capture_output=True,
                text=True,
                timeout=timeout,
                shell=True
            )

            duration = time.time() - start_time

            return ExecutionResult(
                success=result.returncode == 0,
                output=result.stdout,
                error=result.stderr,
                exit_code=result.returncode,
                duration=duration
            )
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            return ExecutionResult(
                success=False,
                output="",
                error=f"Command timed out after {timeout} seconds",
                exit_code=-1,
                duration=duration
            )
        except Exception as e:
            duration = time.time() - start_time
            return ExecutionResult(
                success=False,
                output="",
                error=str(e),
                exit_code=-1,
                duration=duration
            )

    def _build_command(self, command: str, arguments: Dict[str, Any] = None) -> str:
        """Build the full command with arguments replaced"""
        if not arguments:
            return command

        # Simple argument replacement
        result = command
        for key, value in arguments.items():
            placeholder = f"#{{{key}}}"
            result = result.replace(placeholder, str(value))
        return result


class ShExecutor(Executor):
    """Executor for shell (sh) commands"""

    def __init__(self, command: str, elevation_required: bool = False,
                 cleanup_command: Optional[str] = None):
        super().__init__("sh", command, elevation_required, cleanup_command)

    def execute(self, command: str, arguments: Dict[str, Any] = None,
                timeout: int = 120) -> ExecutionResult:
        """Execute a shell command"""
        import time
        start_time = time.time()

        try:
            # Build the full command
            full_command = self._build_command(command, arguments)

            # Execute
            result = subprocess.run(
                ["sh", "-c", full_command],
                capture_output=True,
                text=True,
                timeout=timeout,
                shell=False
            )

            duration = time.time() - start_time

            return ExecutionResult(
                success=result.returncode == 0,
                output=result.stdout,
                error=result.stderr,
                exit_code=result.returncode,
                duration=duration
            )
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            return ExecutionResult(
                success=False,
                output="",
                error=f"Command timed out after {timeout} seconds",
                exit_code=-1,
                duration=duration
            )
        except Exception as e:
            duration = time.time() - start_time
            return ExecutionResult(
                success=False,
                output="",
                error=str(e),
                exit_code=-1,
                duration=duration
            )

    def _build_command(self, command: str, arguments: Dict[str, Any] = None) -> str:
        """Build the full command with arguments replaced"""
        if not arguments:
            return command

        # Simple argument replacement
        result = command
        for key, value in arguments.items():
            placeholder = f"#{{{key}}}"
            result = result.replace(placeholder, str(value))
        return result


class BashExecutor(Executor):
    """Executor for bash commands"""

    def __init__(self, command: str, elevation_required: bool = False,
                 cleanup_command: Optional[str] = None):
        super().__init__("bash", command, elevation_required, cleanup_command)

    def execute(self, command: str, arguments: Dict[str, Any] = None,
                timeout: int = 120) -> ExecutionResult:
        """Execute a bash command"""
        import time
        start_time = time.time()

        try:
            # Build the full command
            full_command = self._build_command(command, arguments)

            # Execute
            result = subprocess.run(
                ["bash", "-c", full_command],
                capture_output=True,
                text=True,
                timeout=timeout,
                shell=False
            )

            duration = time.time() - start_time

            return ExecutionResult(
                success=result.returncode == 0,
                output=result.stdout,
                error=result.stderr,
                exit_code=result.returncode,
                duration=duration
            )
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            return ExecutionResult(
                success=False,
                output="",
                error=f"Command timed out after {timeout} seconds",
                exit_code=-1,
                duration=duration
            )
        except Exception as e:
            duration = time.time() - start_time
            return ExecutionResult(
                success=False,
                output="",
                error=str(e),
                exit_code=-1,
                duration=duration
            )

    def _build_command(self, command: str, arguments: Dict[str, Any] = None) -> str:
        """Build the full command with arguments replaced"""
        if not arguments:
            return command

        # Simple argument replacement
        result = command
        for key, value in arguments.items():
            placeholder = f"#{{{key}}}"
            result = result.replace(placeholder, str(value))
        return result


class GenericExecutor(Executor):
    """Generic executor for unknown command types"""

    def __init__(self, name: str, command: str, elevation_required: bool = False,
                 cleanup_command: Optional[str] = None):
        super().__init__(name, command, elevation_required, cleanup_command)

    def execute(self, command: str, arguments: Dict[str, Any] = None,
                timeout: int = 120) -> ExecutionResult:
        """Execute a generic command"""
        import time
        start_time = time.time()

        try:
            # Build the full command
            full_command = self._build_command(command, arguments)

            # Execute based on platform
            if sys.platform == "win32":
                result = subprocess.run(
                    full_command,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    shell=True
                )
            else:
                result = subprocess.run(
                    full_command,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    shell=True
                )

            duration = time.time() - start_time

            return ExecutionResult(
                success=result.returncode == 0,
                output=result.stdout,
                error=result.stderr,
                exit_code=result.returncode,
                duration=duration
            )
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            return ExecutionResult(
                success=False,
                output="",
                error=f"Command timed out after {timeout} seconds",
                exit_code=-1,
                duration=duration
            )
        except Exception as e:
            duration = time.time() - start_time
            return ExecutionResult(
                success=False,
                output="",
                error=str(e),
                exit_code=-1,
                duration=duration
            )

    def _build_command(self, command: str, arguments: Dict[str, Any] = None) -> str:
        """Build the full command with arguments replaced"""
        if not arguments:
            return command

        # Simple argument replacement
        result = command
        for key, value in arguments.items():
            placeholder = f"#{{{key}}}"
            result = result.replace(placeholder, str(value))
        return result