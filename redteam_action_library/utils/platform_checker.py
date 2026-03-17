"""
Platform checking utilities
"""

import sys
import os
import ctypes
import platform
from typing import Dict, Any, List


def is_windows() -> bool:
    """Check if running on Windows"""
    return sys.platform == "win32"


def is_linux() -> bool:
    """Check if running on Linux"""
    return sys.platform == "linux"


def is_macos() -> bool:
    """Check if running on macOS"""
    return sys.platform == "darwin"


def is_elevated() -> bool:
    """Check if running with elevated privileges (admin/root)"""
    if is_windows():
        try:
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False
    else:
        # Unix-like: check if effective user ID is 0 (root)
        return os.geteuid() == 0


def get_platform_name() -> str:
    """Get normalized platform name"""
    if is_windows():
        return "windows"
    elif is_linux():
        return "linux"
    elif is_macos():
        return "macos"
    else:
        return "unknown"


def get_platform_details() -> Dict[str, Any]:
    """Get detailed platform information"""
    return {
        "platform": sys.platform,
        "platform_name": get_platform_name(),
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "elevated": is_elevated(),
    }


def check_platform_compatibility(required_platforms: List[str]) -> bool:
    """Check if current platform is in list of required platforms"""
    current = get_platform_name()
    return current in [p.lower() for p in required_platforms]