# compression.py

import tarfile
import os
import shutil
from pathlib import Path
from datetime import datetime, timedelta
import json

from config import RAW_AUDIO_DIR, TRANSCRIPTION_DIR, ARCHIVE_DIR, ARCHIVE_AFTER_DAYS, DELETE_AFTER_ARCHIVING

class Compressor:
    def __init__(
        self,
        data_dir: str = "./data",
        archive_dir: str = ARCHIVE_DIR
    ):
        self.data_dir = Path(data_dir)
        self.archive_dir = Path(archive_dir)
        self.archive_dir.mkdir(parents=True, exist_ok=True)

    def get_file_date(self, filename: str) -> datetime:
        """Extract date from filename: 2025-12-24_..."""
        date_str = filename.split("_")[0]  # YYYY-MM-DD
        return datetime.strptime(date_str, "%Y-%m-%d")

    def compress_old_files(
        self,
        folder_type: str = "raw_audio",  # or "transcriptions"
        days_old: int = ARCHIVE_AFTER_DAYS,
        delete_originals: bool = DELETE_AFTER_ARCHIVING
    ):
        """
        Compress files older than specified days

        Args:
            folder_type: "raw_audio" or "transcriptions"
            days_old: Only compress files older than this many days
            delete_originals: Delete originals after archiving?
        """
        source_dir = self.data_dir / folder_type
        cutoff_date = datetime.now() - timedelta(days=days_old)

        if not source_dir.exists():
            print(f"[ERROR] Directory not found: {source_dir}")
            return

        # Group files by year-month
        files_by_month = {}

        for filename in os.listdir(source_dir):
            filepath = source_dir / filename
            if not os.path.isfile(filepath):
                continue

            try:
                file_date = self.get_file_date(filename)

                # Skip recent files
                if file_date > cutoff_date:
                    continue

                # Group by month
                month_key = file_date.strftime("%Y-%m")
                if month_key not in files_by_month:
                    files_by_month[month_key] = []

                files_by_month[month_key].append(filename)

            except:
                continue  # Skip files with invalid names

        if not files_by_month:
            print(f"[INFO] No files older than {days_old} days to compress")
            return

        # Create archives by month
        for month_key, files in files_by_month.items():
            archive_name = f"{folder_type}_archive_{month_key}.tar.gz"
            archive_path = self.archive_dir / archive_name

            print(f"\n[COMPRESS] Creating: {archive_name}")
            print(f"[COMPRESS] Files: {len(files)}")

            # Create tar.gz archive
            with tarfile.open(archive_path, "w:gz") as tar:
                for filename in files:
                    filepath = source_dir / filename
                    tar.add(filepath, arcname=filename)
                    print(f"  ├─ {filename}")

            print(f"[SAVED] {archive_path}")

            # Delete originals if requested
            if delete_originals:
                for filename in files:
                    filepath = source_dir / filename
                    os.remove(filepath)
                    print(f"  [DELETE] {filename}")

            # Save compression manifest
            manifest = {
                "archive": archive_name,
                "month": month_key,
                "file_count": len(files),
                "created": datetime.now().isoformat(),
                "files": files
            }

            manifest_path = self.archive_dir / f"{archive_name}.manifest.json"
            with open(manifest_path, 'w') as f:
                json.dump(manifest, f, indent=2)

        print(f"\n[SUCCESS] Compression complete")

if __name__ == "__main__":
    compressor = Compressor()

    # Compress audio files older than 30 days, keep originals
    compressor.compress_old_files(
        folder_type="raw_audio",
        days_old=ARCHIVE_AFTER_DAYS,
        delete_originals=DELETE_AFTER_ARCHIVING
    )

    # Compress transcriptions older than 30 days
    compressor.compress_old_files(
        folder_type="transcriptions",
        days_old=ARCHIVE_AFTER_DAYS,
        delete_originals=DELETE_AFTER_ARCHIVING
    )
