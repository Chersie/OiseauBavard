#!/usr/bin/env python3
"""
Speech Agent - Main Entry Point
Listens to microphone, transcribes speech to text, and speaks the transcription aloud.

Usage:
    python main.py [--duration SECONDS] [--model MODEL_SIZE] [--language LANG]
                   [--tts-engine ENGINE] [--verbose] [--once]

Options:
    --duration SECONDS    Recording duration in seconds (default: 10)
    --model MODEL_SIZE    Whisper model size: tiny, base, small, medium, large
    --language LANG       Language code (e.g., 'en', 'es') or 'auto'
    --tts-engine ENGINE   TTS engine: pyttsx3 or gtts
    --verbose            Enable verbose logging
    --once               Run once and exit instead of continuous loop
"""

import argparse
import logging
import sys
import signal
import time
import threading
import queue
from pathlib import Path

# Import our modules
from audio_capture import AudioCapture
from transcriber import Transcriber
from text_to_speech import TextToSpeech
import config

class SpeechAgent:
    """Main speech agent application."""

    def __init__(self, args):
        self.args = args
        self.audio_capture = None
        self.transcriber = None
        self.tts = None
        self.running = True

        # TTS parallel processing
        self.tts_queue = queue.Queue()
        self.tts_thread = None
        self.tts_thread_running = False

        # Set up signal handler for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        # Create necessary directories
        Path(config.TEMP_AUDIO_DIR).mkdir(exist_ok=True)
        Path(config.OUTPUT_DIR).mkdir(exist_ok=True)
        Path("./logs").mkdir(exist_ok=True)

    def start_tts_thread(self):
        """Start the background TTS processing thread."""
        if self.tts_thread is not None:
            return

        self.tts_thread_running = True
        self.tts_thread = threading.Thread(target=self._tts_worker, daemon=True)
        self.tts_thread.start()
        logging.info("TTS background thread started")

    def stop_tts_thread(self):
        """Stop the background TTS processing thread."""
        if self.tts_thread is None:
            return

        self.tts_thread_running = False
        # Add a sentinel value to wake up the thread
        try:
            self.tts_queue.put(None, timeout=1)
        except:
            pass

        if self.tts_thread.is_alive():
            self.tts_thread.join(timeout=2)
        logging.info("TTS background thread stopped")

    def _tts_worker(self):
        """Background worker thread for TTS processing."""
        logging.debug("TTS worker thread started")
        while self.tts_thread_running:
            try:
                # Get next TTS request from queue (blocks until available)
                text = self.tts_queue.get(timeout=1)

                if text is None:  # Sentinel value to stop thread
                    break

                if self.tts and text.strip():
                    logging.info(f"Speaking: '{text[:50]}{'...' if len(text) > 50 else ''}'")
                    success = self.tts.synthesize_speech(text)
                    if not success:
                        logging.error("TTS synthesis failed")

                self.tts_queue.task_done()

            except queue.Empty:
                continue
            except Exception as e:
                logging.error(f"Error in TTS worker thread: {e}")
                break

        logging.debug("TTS worker thread stopped")

    def speak_text(self, text: str):
        """Queue text for TTS processing (non-blocking)."""
        if not text.strip():
            return

        try:
            self.tts_queue.put(text, timeout=1)
            logging.debug(f"Queued text for TTS: '{text[:30]}{'...' if len(text) > 30 else ''}'")
        except queue.Full:
            logging.warning("TTS queue is full, skipping speech request")

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        print("\nReceived shutdown signal. Cleaning up...")
        self.running = False

    def setup_logging(self):
        """Set up logging configuration."""
        log_level = logging.DEBUG if self.args.verbose else logging.INFO
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

        # Create logger
        logger = logging.getLogger()
        logger.setLevel(log_level)

        # Remove any existing handlers
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)

        # Console handler with Unicode support
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_formatter = logging.Formatter(log_format)
        console_handler.setFormatter(console_formatter)

        # Ensure console can handle Unicode by setting encoding
        try:
            # Try to set UTF-8 encoding for console output
            import io
            if hasattr(sys.stdout, 'reconfigure'):
                sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass  # Fall back to default if reconfigure not available

        logger.addHandler(console_handler)

        # File handler
        file_handler = logging.FileHandler(config.LOG_FILE)
        file_handler.setLevel(logging.DEBUG)  # Always log debug to file
        file_formatter = logging.Formatter(log_format)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

        logging.info("Speech Agent logging initialized")

    def initialize_modules(self) -> bool:
        """Initialize all speech processing modules."""
        try:
            logging.info("Initializing speech processing modules...")

            # Initialize audio capture
            self.audio_capture = AudioCapture(
                sample_rate=config.SAMPLE_RATE,
                channels=config.CHANNELS,
                chunk_size=config.CHUNK_SIZE
            )

            # Initialize transcriber
            model_size = self.args.model or config.STT_MODEL

            # Use command line language argument, or config language if forcing, or None for auto-detection
            if self.args.language and self.args.language != 'auto':
                language = self.args.language
            elif config.FORCE_LANGUAGE and config.LANGUAGE:
                language = config.LANGUAGE
            else:
                language = None

            self.transcriber = Transcriber(
                model_size=model_size,
                language=language,
                force_language=config.FORCE_LANGUAGE or (language is not None)
            )

            # Initialize TTS
            tts_engine = self.args.tts_engine or config.TTS_ENGINE
            self.tts = TextToSpeech(
                engine=tts_engine,
                voice_id=config.TTS_VOICE,
                rate=config.TTS_RATE,
                volume=config.TTS_VOLUME
            )

            logging.info("All modules initialized successfully")
            return True

        except Exception as e:
            logging.error(f"Failed to initialize modules: {e}")
            return False

    def run_once(self) -> bool:
        """Run a single speech recognition cycle."""
        try:
            # Record audio
            logging.info("Starting audio recording...")
            duration = self.args.duration or config.RECORDING_DURATION

            audio_data = self.audio_capture.record_audio(
                duration=duration,
                silence_threshold=config.SILENCE_THRESHOLD,
                save_debug=config.SAVE_DEBUG_AUDIO
            )

            if audio_data is None:
                logging.error("Failed to record audio")
                return False

            # Transcribe audio
            logging.info("Transcribing audio...")
            transcription_result = self.transcriber.transcribe_audio(audio_data)

            if not transcription_result.get("text"):
                error_msg = transcription_result.get("error", "Unknown transcription error")
                logging.warning(f"No transcription result: {error_msg}")
                return False

            transcribed_text = transcription_result["text"]
            confidence = transcription_result.get("confidence", 0.0)
            language = transcription_result.get("language", "unknown")

            # Log transcription details (sanitize Unicode for console output)
            safe_text = transcribed_text.encode('utf-8').decode('utf-8', errors='replace')
            logging.info(f"Transcription: '{safe_text}'")
            logging.info(f"Confidence: {confidence:.2f}, Language: {language}")

            # Queue the transcribed text for TTS (non-blocking)
            self.speak_text(transcribed_text)
            return True

        except Exception as e:
            logging.error(f"Error in speech processing cycle: {e}")
            return False

    def run_continuous(self):
        """Run continuous speech recognition loop with parallel TTS processing."""
        logging.info("Starting continuous speech recognition mode with parallel TTS")
        logging.info("Press Ctrl+C to stop")

        # Start the TTS background thread
        self.start_tts_thread()

        cycle_count = 0

        try:
            while self.running:
                cycle_count += 1
                logging.info(f"=== Cycle {cycle_count} ===")

                success = self.run_once()

                if not success:
                    logging.warning("Cycle failed, continuing...")

                # Small delay between cycles (TTS runs in parallel now)
                time.sleep(0.5)

        finally:
            # Ensure TTS thread is stopped on exit
            self.stop_tts_thread()

        logging.info("Continuous mode stopped")

    def cleanup(self):
        """Clean up resources."""
        logging.info("Cleaning up resources...")

        try:
            # Stop TTS thread first
            self.stop_tts_thread()

            if self.audio_capture:
                self.audio_capture.close()

            if self.tts:
                self.tts.cleanup()

            logging.info("Cleanup completed")

        except Exception as e:
            logging.error(f"Error during cleanup: {e}")

    def run(self):
        """Main application loop."""
        try:
            # Setup
            self.setup_logging()

            print("=" * 50)
            print("Speech Agent - Microphone Transcription & TTS")
            print("=" * 50)
            print(f"Model: {self.args.model or config.STT_MODEL}")
            print(f"Language: {self.args.language or config.LANGUAGE or 'auto'}")
            print(f"TTS Engine: {self.args.tts_engine or config.TTS_ENGINE}")
            print(f"Recording Duration: {self.args.duration or config.RECORDING_DURATION}s")
            print("=" * 50)

            if not self.initialize_modules():
                logging.error("Failed to initialize modules. Exiting.")
                return 1

            # Run mode
            if self.args.once:
                logging.info("Running in single-shot mode")
                # Start TTS thread for single-shot mode too
                self.start_tts_thread()
                try:
                    success = self.run_once()
                    # Wait for TTS to complete in single-shot mode
                    if success and self.tts_thread:
                        logging.info("Waiting for TTS to complete...")
                        self.tts_queue.join()  # Wait for all queued TTS to complete
                    return 0 if success else 1
                finally:
                    self.stop_tts_thread()
            else:
                self.run_continuous()
                return 0

        except KeyboardInterrupt:
            logging.info("Application interrupted by user")
            return 0
        except Exception as e:
            logging.error(f"Unexpected error: {e}")
            return 1
        finally:
            self.cleanup()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Speech Agent - Microphone Transcription & TTS",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        "--duration", "-d",
        type=int,
        help=f"Recording duration in seconds (default: {config.RECORDING_DURATION})"
    )

    parser.add_argument(
        "--model", "-m",
        choices=["tiny", "base", "small", "medium", "large"],
        help=f"Whisper model size (default: {config.STT_MODEL})"
    )

    parser.add_argument(
        "--language", "-l",
        help="Language code (e.g., 'en', 'es') or 'auto' for auto-detection (default: ru)"
    )

    parser.add_argument(
        "--tts-engine", "-t",
        choices=["pyttsx3", "gtts"],
        help=f"TTS engine (default: {config.TTS_ENGINE})"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging"
    )

    parser.add_argument(
        "--once", "-o",
        action="store_true",
        help="Run once and exit instead of continuous loop"
    )

    args = parser.parse_args()

    # Create and run agent
    agent = SpeechAgent(args)
    exit_code = agent.run()

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
