# 1_recorder/recorder.py

import sounddevice as sd
import soundfile as sf
from pathlib import Path
import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from file_namer import FileNamer
from config import (RECORDING_DURATION, SAMPLE_RATE, RECORDING_INTERVAL, RAW_AUDIO_DIR,
                   RECORDING_DEVICE_NAME, RECORDING_DEVICE_INDEX, CHANNELS)

# Also add current project root to path for imports
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

class Recorder:
    def __init__(self, output_dir: str = RAW_AUDIO_DIR):
        # Resolve paths relative to project root, not current working directory
        project_root = Path(__file__).parent.parent

        # Convert relative paths to absolute paths based on project root
        if not Path(output_dir).is_absolute():
            self.output_dir = project_root / output_dir.lstrip("./")
        else:
            self.output_dir = Path(output_dir)

        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.is_recording = False

        # Setup recording device
        self.recording_device = self._find_recording_device()
        if self.recording_device:
            print(f"[RECORDER] Using device: {self.recording_device['name']} (index: {self.recording_device['index']})")
        else:
            print(f"[RECORDER] Recording device '{RECORDING_DEVICE_NAME}' not found, using default")
            raise RuntimeError("No recording device found. Please check your Voicemeeter configuration and RECORDING_DEVICE_NAME/RECORDING_DEVICE_INDEX in config.py")

    def _find_recording_device(self):
        """Find the specified recording device"""
        try:
            devices = sd.query_devices()

            # Try to find by name first
            if RECORDING_DEVICE_NAME:
                for i, device in enumerate(devices):
                    if RECORDING_DEVICE_NAME.lower() in device['name'].lower():
                        return {'index': i, 'name': device['name']}

            # Try to find by index
            if RECORDING_DEVICE_INDEX is not None and 0 <= RECORDING_DEVICE_INDEX < len(devices):
                device = devices[RECORDING_DEVICE_INDEX]
                return {'index': RECORDING_DEVICE_INDEX, 'name': device['name']}

            print(f"[RECORDER] Recording device '{RECORDING_DEVICE_NAME}' not found, using default")
            return None

        except Exception as e:
            print(f"[RECORDER] Error finding recording device: {e}")
            return None

    def record_single(self) -> str:
        """
        Record one audio chunk

        Returns:
            Path to saved audio file
        """
        try:
            print(f"[RECORDING] Starting {RECORDING_DURATION}s recording...")

            # Record audio
            frames = int(RECORDING_DURATION * SAMPLE_RATE)
            rec_kwargs = {
                'frames': frames,
                'samplerate': SAMPLE_RATE,
                'channels': CHANNELS,
                'dtype': 'float32',
                'blocking': False  # Non-blocking to work with virtual devices
            }

            # Use the configured device
            rec_kwargs['device'] = self.recording_device['index']

            audio_data = sd.rec(**rec_kwargs)

            # For virtual devices, manually wait for the recording duration
            # since blocking=True doesn't work properly with Voicemeeter
            time.sleep(RECORDING_DURATION)

            # Ensure recording is complete
            sd.wait()

            # Generate filename
            filename = FileNamer.generate("raw", "wav")
            filepath = self.output_dir / filename

            # Save file
            sf.write(str(filepath), audio_data, SAMPLE_RATE)

            print(f"[SAVED] {filename} ({len(audio_data) / SAMPLE_RATE:.1f}s)")

            return str(filepath)

        except Exception as e:
            print(f"[ERROR] Recording failed: {e}")
            return None

    def run_continuous(self, interval_seconds: int = RECORDING_INTERVAL):
        """
        Run recording loop continuously

        Records RECORDING_DURATION seconds every interval_seconds
        """
        device_info = f" from {self.recording_device['name']}" if self.recording_device else " from default device"
        print(f"[RECORDER] Starting continuous recording (every {interval_seconds}s){device_info}")
        print(f"[RECORDER] Output: {self.output_dir}")

        while True:
            try:
                result = self.record_single()
                if result is None:
                    print(f"[ERROR] Recording failed, retrying in 2 seconds...")
                    time.sleep(2)
                    continue

                # Sleep: CPU minimal during idle time
                print(f"[IDLE] Sleeping {interval_seconds}s until next recording...")
                time.sleep(interval_seconds)

            except KeyboardInterrupt:
                print("\n[STOP] Recorder stopped")
                break
            except Exception as e:
                print(f"[ERROR] {e}")
                time.sleep(2)

if __name__ == "__main__":
    recorder = Recorder()
    recorder.run_continuous(interval_seconds=RECORDING_INTERVAL)
