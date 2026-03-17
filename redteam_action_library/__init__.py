"""
Red Team Action Library for Windows Post-Exploitation

A Python library for managing and executing Atomic Red Team tests,
specifically designed for integration with LLM+MCTS red team algorithms.
"""

__version__ = "0.1.0"
__all__ = [
    "RedTeamActionLibrary",
    "AtomicTest",
    "AtomicTechnique",
    "ExecutionResult",
    "ActionLibrary",
    "ExecutionResultStore",
]

from .api.redteam_library import RedTeamActionLibrary
from .core.atomic_test import AtomicTest
from .core.execution_result import ExecutionResult
from .management.action_library import ActionLibrary
from .management.atomic_technique import AtomicTechnique
from .management.result_store import ExecutionResultStore