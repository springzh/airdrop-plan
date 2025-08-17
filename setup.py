"""
Setup configuration for the Airdrop Allocation Planner.
"""

from setuptools import setup, find_packages

with open("requirements.txt", "r") as f:
    requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]

setup(
    name="airdrop-planner",
    version="1.0.0",
    description="Strategic airdrop token allocation planner",
    packages=find_packages(),
    install_requires=requirements,
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "airdrop-planner=airdrop_planner.cli:main",
        ],
    },
)