"""
Setup script for Red Team Action Library
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="redteam-action-library",
    version="0.1.0",
    author="ZeroAPT Project",
    description="Python library for managing and executing Atomic Red Team tests for red team operations",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/redteam-action-library",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Security Professionals",
        "License :: OSI Approved :: MIT License",
        "Operating System :: Microsoft :: Windows",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Security",
        "Topic :: Security :: Penetration Testing",
    ],
    python_requires=">=3.8",
    install_requires=[
        "PyYAML>=6.0",
        "psutil>=5.9.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
        ],
        "cli": [
            "colorama>=0.4.6",
            "rich>=13.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "rtal=redteam_action_library.cli.main:main",
        ],
    },
    package_data={
        "redteam_action_library": ["py.typed"],
    },
)