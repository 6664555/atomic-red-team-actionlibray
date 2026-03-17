"""
ExecutionResult class representing the result of executing an atomic test
"""

from typing import Optional, Dict, Any
from dataclasses import dataclass
import time
from datetime import datetime


@dataclass
class ExecutionResult:
    """Result of executing an atomic test"""

    success: bool
    output: str
    error: str
    exit_code: int
    duration: float  # in seconds

    # Additional metadata
    timestamp: datetime = None
    action_id: Optional[str] = None  # test GUID or identifier
    technique_id: Optional[str] = None  # ATT&CK technique ID
    parameters: Optional[Dict[str, Any]] = None  # Input parameters used
    extracted_data: Optional[Dict[str, Any]] = None  # Extracted data (credentials, file paths)

    def __post_init__(self):
        """Set timestamp if not provided"""
        if self.timestamp is None:
            self.timestamp = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary representation"""
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "exit_code": self.exit_code,
            "duration": self.duration,
            "timestamp": self.timestamp.isoformat(),
            "action_id": self.action_id,
            "technique_id": self.technique_id,
            "parameters": self.parameters,
            "extracted_data": self.extracted_data,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExecutionResult":
        """Create an ExecutionResult from dictionary"""
        # Parse timestamp
        timestamp_str = data.get("timestamp")
        if timestamp_str:
            timestamp = datetime.fromisoformat(timestamp_str)
        else:
            timestamp = datetime.now()

        return cls(
            success=data.get("success", False),
            output=data.get("output", ""),
            error=data.get("error", ""),
            exit_code=data.get("exit_code", -1),
            duration=data.get("duration", 0.0),
            timestamp=timestamp,
            action_id=data.get("action_id"),
            technique_id=data.get("technique_id"),
            parameters=data.get("parameters"),
            extracted_data=data.get("extracted_data"),
        )