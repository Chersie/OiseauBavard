# 2_transcriber/transcriber.py

import whisper
from pathlib import Path
import os
import sys
import json
import time

# Add ffmpeg to PATH for Whisper
ffmpeg_path = r"C:\Users\babba\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\bin"
if ffmpeg_path not in os.environ.get('PATH', ''):
    os.environ['PATH'] = ffmpeg_path + os.pathsep + os.environ.get('PATH', '')

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from file_namer import FileNamer
from state_tracker import StateTracker
from config import RAW_AUDIO_DIR, TRANSCRIPTION_DIR, STT_MODEL, STT_LANGUAGE

# Removed watchdog import - using simple polling instead

class Transcriber:
    def __init__(
        self,
        audio_dir: str = RAW_AUDIO_DIR,
        output_dir: str = TRANSCRIPTION_DIR,
        state_file: str = "./data/state/transcriber_state.json"
    ):
        # Use absolute paths directly
        project_root = Path(__file__).parent.parent

        self.audio_dir = project_root / "data" / "raw_audio"
        self.output_dir = project_root / "data" / "transcriptions"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = project_root / "data" / "state" / "transcriber_state.json"

        self.state = StateTracker(str(self.state_file))

        # Load Whisper model once (large, so cache it)
        print("[INIT] Loading Whisper model (base)...")
        self.model = whisper.load_model(STT_MODEL)
        print("[INIT] Model loaded")

    def transcribe_file(self, audio_path: str) -> dict:
        """
        Transcribe single audio file

        Returns:
            {
                "text": "Transcribed text",
                "language": "en",
                "confidence": 0.95
            }
        """
        try:
            print(f"[TRANSCRIBE] Processing: {os.path.basename(audio_path)}")
            print(f"[DEBUG] Full audio path: {audio_path}")
            print(f"[DEBUG] File exists at transcribe time: {os.path.exists(audio_path)}")

            # Verify file is accessible and not still being written
            if not os.path.exists(audio_path):
                print(f"[ERROR] File no longer exists: {audio_path}")
                return None

            # Try to open the file to verify it's not locked
            try:
                with open(audio_path, 'rb') as f:
                    # Read first few bytes to verify accessibility
                    f.read(44)  # WAV header size
                print(f"[DEBUG] File is accessible")
            except Exception as e:
                print(f"[ERROR] File not accessible: {e}")
                return None

            # Transcribe
            result = self.model.transcribe(
                audio_path,
                language=STT_LANGUAGE if STT_LANGUAGE != "auto" else None,
                fp16=False
            )

            text = result['text'].strip()
            language = result.get('language', 'en')

            print(f"[SUCCESS] {len(text)} characters")

            return {
                "text": text,
                "language": language,
                "source_file": os.path.basename(audio_path)
            }

        except Exception as e:
            print(f"[ERROR] Transcription failed: {e}")
            import traceback
            print(f"[DEBUG] Traceback: {traceback.format_exc()}")
            return None

    def save_transcription(self, audio_filename: str, transcription: dict):
        """Save transcription to file"""
        # Replace extension: 2025-12-24_..._raw.wav → 2025-12-24_..._transcribed.txt
        base_name = audio_filename.replace("_raw.wav", "")
        output_filename = f"{base_name}_transcribed.txt"
        output_path = self.output_dir / output_filename

        # Save as plain text
        with open(output_path, 'w') as f:
            f.write(transcription['text'])

        # Also save metadata as JSON
        json_filename = f"{base_name}_transcribed.json"
        json_path = self.output_dir / json_filename
        with open(json_path, 'w') as f:
            json.dump(transcription, f, indent=2)

        print(f"[SAVED] {output_filename}")
        return output_filename

    def process_new_files(self):
        """
        Find and transcribe new audio files
        Only processes files we haven't seen before
        """
        unprocessed = self.state.get_unprocessed_files(str(self.audio_dir))

        if not unprocessed:
            print("[NO NEW FILES] Waiting...")
            return

        print(f"[FOUND] {len(unprocessed)} new audio file(s)")

        for filename in unprocessed:
            audio_path = self.audio_dir / filename

            # Transcribe
            transcription = self.transcribe_file(str(audio_path))

            if transcription:
                self.save_transcription(filename, transcription)
                self.state.mark_processed(filename)
            else:
                print(f"[SKIP] Skipping {filename}")

    def watch_and_process(self):
        """
        Poll for new files and process them
        Much simpler and more reliable than observers
        """
        print(f"[WATCH] Starting simple polling for: {self.audio_dir}")
        print("[WATCH] Press Ctrl+C to stop")

        # Process any existing unprocessed files on startup
        print("[INIT] Checking for existing unprocessed audio files...")
        self.process_new_files()

        try:
            while True:
                # Poll for new files every 0.5 seconds (much faster)
                time.sleep(0.5)

                # Get list of all .wav files
                all_files = []
                if self.audio_dir.exists():
                    all_files = [f.name for f in self.audio_dir.iterdir()
                               if f.is_file() and f.name.endswith('.wav')]

                # Find unprocessed files
                unprocessed = self.state.get_unprocessed_files(str(self.audio_dir), '.wav')
                new_files = [f for f in all_files if f in unprocessed]

                if new_files:
                    print(f"[FOUND] {len(new_files)} new audio file(s)")
                    for filename in new_files:
                        self._process_single_file(filename)
                else:
                    # Only print waiting message occasionally to reduce spam
                    pass

        except KeyboardInterrupt:
            print("\n[STOP] Transcriber stopped")
        except Exception as e:
            print(f"[ERROR] Polling failed: {e}")
            import traceback
            print(f"[DEBUG] Traceback: {traceback.format_exc()}")

    def _process_single_file(self, filename):
        """Process a single audio file"""
        try:
            audio_path = str(self.audio_dir / filename)
            print(f"[PROCESS] {filename}")

            # Verify file exists and is ready
            if not os.path.exists(audio_path):
                print(f"[SKIP] File not found: {audio_path}")
                return

            # Get file size to ensure it's fully written
            initial_size = os.path.getsize(audio_path)
            time.sleep(1)  # Wait a bit
            final_size = os.path.getsize(audio_path)

            if initial_size != final_size:
                print(f"[WAIT] File still being written: {filename}")
                return

            # Process the file
            transcription = self.transcribe_file(audio_path)
            if transcription:
                self.save_transcription(filename, transcription)
                self.state.mark_processed(filename)
                print(f"[SUCCESS] Transcribed {filename}")
            else:
                print(f"[FAILED] Could not transcribe {filename}")

        except Exception as e:
            print(f"[ERROR] Processing {filename}: {e}")

if __name__ == "__main__":
    transcriber = Transcriber()
    transcriber.watch_and_process()
