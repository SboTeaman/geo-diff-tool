"""Minimal setup.py for editable installs via 'pip install -e .'"""

from setuptools import find_packages, setup

setup(
    name="geo-diff-tool",
    version="0.1.0",
    packages=find_packages(where=".", include=["src", "src.*"]),
    python_requires=">=3.11",
    entry_points={
        "console_scripts": [
            "geo-diff=src.cli:geo_diff",
        ],
    },
)
