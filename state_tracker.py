import json
import os
from datetime import datetime
from pathlib import Path

class StateTracker:
    """Track which files have been processed"""

    def __init__(self, state_file: str):
        self.state_file = state_file
        self.state = self._load()

    def _load(self) -> dict:
        """Load state from JSON file"""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    return json.load(f)
            except:
                return self._create_empty_state()
        return self._create_empty_state()

    def _create_empty_state(self) -> dict:
        """Create fresh state"""
        return {
            "last_processed_file": None,
            "last_processed_timestamp": None,
            "total_files_processed": 0,
            "last_run": datetime.now().isoformat(),
            "next_expected_file_date": datetime.now().strftime("%Y-%m-%d")
        }

    def save(self):
        """Persist state to disk"""
        self.state['last_run'] = datetime.now().isoformat()
        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        with open(self.state_file, 'w') as f:
            json.dump(self.state, f, indent=2)

    def mark_processed(self, filename: str):
        """Record that a file was processed"""
        self.state['last_processed_file'] = filename
        self.state['last_processed_timestamp'] = datetime.now().isoformat()
        self.state['total_files_processed'] += 1
        self.save()

    def get_last_processed_file(self) -> str:
        """Get filename of last processed file"""
        return self.state.get('last_processed_file')

    def get_unprocessed_files(self, directory: str, file_extension: str = '.wav') -> list:
        """
        Get list of files not yet processed

        Args:
            directory: Directory to scan
            file_extension: File extension to look for (default: '.wav')

        Returns files in chronological order
        """
        all_files = sorted([f for f in os.listdir(directory) if f.endswith(file_extension)])
        last_file = self.get_last_processed_file()

        if not last_file:
            return all_files  # First run: process all files

        # Find index of last processed file
        try:
            last_index = all_files.index(last_file)
            return all_files[last_index + 1:]  # Files after the last one
        except ValueError:
            # Last file no longer exists, process all new files
            return [f for f in all_files if f > last_file]
