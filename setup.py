"""
Setup script for Speech Agent
"""

from setuptools import setup, find_packages
import os

# Read requirements from file
def read_requirements(filename):
    with open(filename, 'r') as f:
        return [line.strip() for line in f if line.strip() and not line.startswith('#')]

# Read README
def read_readme():
    with open('README.md', 'r', encoding='utf-8') as f:
        return f.read()

setup(
    name="speech-agent",
    version="1.0.0",
    author="Speech Agent Project",
    author_email="",  # Add your email
    description="Microphone transcription and text-to-speech agent using Whisper and pyttsx3",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="",  # Add repository URL
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",  # Change as needed
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Multimedia :: Sound/Audio :: Speech",
    ],
    python_requires=">=3.8",
    install_requires=read_requirements('requirements.txt'),
    entry_points={
        'console_scripts': [
            'speech-agent=main:main',
        ],
    },
    include_package_data=True,
    zip_safe=False,
    keywords="speech recognition transcription text-to-speech whisper audio microphone",
    project_urls={
        "Bug Reports": "",  # Add issue tracker URL
        "Source": "",       # Add source URL
    },
)
