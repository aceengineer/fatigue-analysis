# ABOUTME: Package setup configuration for fatigue analysis library.
# ABOUTME: Defines package metadata, dependencies, and installation options.

"""
Setup script for fatigue-analysis package.

Install in development mode:
    pip install -e .

Install with optional dependencies:
    pip install -e ".[dev]"
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="fatigue-analysis",
    version="0.1.0",
    author="AceEngineer",
    author_email="info@aceengineer.com",
    description="Structural fatigue analysis following API, DNV, and BS standards",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/aceengineer/fatigue-analysis",
    packages=find_packages(exclude=["tests*", "examples*"]),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Science/Research",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering",
        "Topic :: Scientific/Engineering :: Physics",
    ],
    python_requires=">=3.9",
    install_requires=[
        # No required dependencies - pure Python implementation
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
        ],
        "numpy": [
            "numpy>=1.20.0",
        ],
        "plotting": [
            "matplotlib>=3.5.0",
        ],
        "all": [
            "numpy>=1.20.0",
            "matplotlib>=3.5.0",
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            # Future CLI tools can be added here
        ],
    },
    keywords=[
        "fatigue",
        "structural analysis",
        "S-N curve",
        "rainflow",
        "Miner's rule",
        "offshore",
        "DNV",
        "API",
        "BS 7608",
    ],
    project_urls={
        "Bug Reports": "https://github.com/aceengineer/fatigue-analysis/issues",
        "Source": "https://github.com/aceengineer/fatigue-analysis",
        "Documentation": "https://github.com/aceengineer/fatigue-analysis#readme",
    },
)
