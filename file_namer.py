from datetime import datetime

class FileNamer:
    """Generate and parse standardized timestamped filenames"""

    @staticmethod
    def generate(operation: str, extension: str) -> str:
        """
        Generate new timestamped filename

        Args:
            operation: "raw", "transcribed", "processed", etc.
            extension: "wav", "txt", "json", etc.

        Returns:
            Formatted filename: 2025-12-24_19-30-45-1234567_raw.wav
        """
        now = datetime.now()
        timestamp = now.strftime("%Y-%m-%d_%H-%M-%S")
        microseconds = f"{now.microsecond:07d}"
        return f"{timestamp}-{microseconds}_{operation}.{extension}"

    @staticmethod
    def get_timestamp(filename: str) -> datetime:
        """Extract datetime from filename"""
        parts = filename.split("_")
        date_part = parts[0]  # YYYY-MM-DD
        time_part = parts[1]  # HH-MM-SS-NNNNNNN

        time_only = time_part.split("-")[0:3]  # HH, MM, SS
        datetime_str = f"{date_part} {':'.join(time_only)}"
        return datetime.strptime(datetime_str, "%Y-%m-%d %H:%M:%S")

    @staticmethod
    def get_operation(filename: str) -> str:
        """Extract operation type from filename"""
        operation_with_ext = filename.split("_")[-1]
        return operation_with_ext.split(".")[0]
