"""
ExecutionResultStore class for storing and querying execution results
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from ..core.execution_result import ExecutionResult


class ExecutionResultStore:
    """Store for execution results and extracted data"""

    def __init__(self):
        self.results: List[ExecutionResult] = []  # Chronological order
        self.extracted_data: Dict[str, List[Dict[str, Any]]] = {
            "credentials": [],
            "file_paths": [],
            "network_info": [],
            "tokens": [],
            "keys": [],
        }

    def store(self, action_id: str, result: ExecutionResult,
              extracted_data: Dict[str, Any] = None) -> None:
        """Store an execution result and extracted data"""
        # Set action ID on result if not already set
        if not result.action_id:
            result.action_id = action_id

        self.results.append(result)

        # Store extracted data
        if extracted_data:
            for data_type, data_value in extracted_data.items():
                if data_type in self.extracted_data:
                    self.extracted_data[data_type].append({
                        "value": data_value,
                        "action_id": action_id,
                        "timestamp": result.timestamp,
                        "source": f"action:{action_id}",
                    })
                else:
                    # Create new category
                    self.extracted_data[data_type] = [{
                        "value": data_value,
                        "action_id": action_id,
                        "timestamp": result.timestamp,
                        "source": f"action:{action_id}",
                    }]

        # Also auto-extract data from output
        self._auto_extract_from_output(action_id, result)

    def _auto_extract_from_output(self, action_id: str, result: ExecutionResult) -> None:
        """Automatically extract data from execution output"""
        if not result.output:
            return

        # Extract credentials (basic patterns)
        credentials = self._extract_credentials(result.output)
        for cred in credentials:
            self.extracted_data["credentials"].append({
                "value": cred,
                "action_id": action_id,
                "timestamp": result.timestamp,
                "source": f"auto_extract:{action_id}",
            })

        # Extract file paths
        file_paths = self._extract_file_paths(result.output)
        for path in file_paths:
            self.extracted_data["file_paths"].append({
                "value": path,
                "action_id": action_id,
                "timestamp": result.timestamp,
                "source": f"auto_extract:{action_id}",
            })

    def _extract_credentials(self, text: str) -> List[Dict[str, str]]:
        """Extract credential-like patterns from text"""
        credentials = []

        # NTLM hash pattern (32 hex chars)
        ntlm_pattern = r'([A-Fa-f0-9]{32})'
        for match in re.finditer(ntlm_pattern, text):
            credentials.append({
                "type": "ntlm_hash",
                "value": match.group(1),
                "format": "hash",
            })

        # Username patterns (simple)
        # This is very basic and may have false positives
        user_pattern = r'([A-Za-z0-9\._-]+\\[A-Za-z0-9\._-]+)'
        for match in re.finditer(user_pattern, text):
            credentials.append({
                "type": "username",
                "value": match.group(1),
                "format": "domain\\user",
            })

        return credentials

    def _extract_file_paths(self, text: str) -> List[str]:
        """Extract file paths from text"""
        paths = []

        # Windows paths
        win_path_pattern = r'([A-Za-z]:[\\/][^\\/\n\r"]+\.\w{2,4})'
        for match in re.finditer(win_path_pattern, text):
            paths.append(match.group(1))

        # UNC paths
        unc_pattern = r'(\\\\[^\\/\n\r"]+\\[^\\/\n\r"]+)'
        for match in re.finditer(unc_pattern, text):
            paths.append(match.group(1))

        return paths

    def query(self, action_id: Optional[str] = None,
              data_type: Optional[str] = None,
              time_range: Optional[Tuple[datetime, datetime]] = None) -> List[Dict[str, Any]]:
        """Query execution results"""
        filtered = []

        for result in self.results:
            # Filter by action ID
            if action_id and result.action_id != action_id:
                continue

            # Filter by time range
            if time_range:
                start, end = time_range
                if not (start <= result.timestamp <= end):
                    continue

            # Convert to dict
            result_dict = result.to_dict()

            # Add extracted data if requested
            if data_type:
                result_dict["extracted_data"] = self.get_extracted_data_for_result(
                    result.action_id, data_type
                )

            filtered.append(result_dict)

        return filtered

    def get_extracted_data_for_result(self, action_id: str,
                                     data_type: str) -> List[Dict[str, Any]]:
        """Get extracted data for a specific action and data type"""
        data_list = self.extracted_data.get(data_type, [])
        return [item for item in data_list if item.get("action_id") == action_id]

    def find_reusable_data(self, data_type: str,
                          min_age_hours: int = 0) -> List[Dict[str, Any]]:
        """Find reusable data of a specific type"""
        if data_type not in self.extracted_data:
            return []

        data_list = self.extracted_data[data_type]

        # Filter by age if requested
        if min_age_hours > 0:
            cutoff = datetime.now() - timedelta(hours=min_age_hours)
            data_list = [
                item for item in data_list
                if item.get("timestamp", datetime.now()) >= cutoff
            ]

        return data_list

    def get_credentials(self) -> List[Dict[str, Any]]:
        """Get all extracted credentials"""
        return self.find_reusable_data("credentials")

    def get_file_paths(self) -> List[Dict[str, Any]]:
        """Get all extracted file paths"""
        return self.find_reusable_data("file_paths")

    def get_network_info(self) -> List[Dict[str, Any]]:
        """Get all extracted network information"""
        return self.find_reusable_data("network_info")

    def clear(self) -> None:
        """Clear all stored results and data"""
        self.results.clear()
        for key in self.extracted_data:
            self.extracted_data[key].clear()

    def to_dict(self) -> Dict[str, Any]:
        """Convert store to dictionary representation"""
        return {
            "result_count": len(self.results),
            "extracted_data_counts": {
                data_type: len(data_list)
                for data_type, data_list in self.extracted_data.items()
            },
            "recent_results": [
                result.to_dict()
                for result in self.results[-10:]  # Last 10 results
            ],
        }