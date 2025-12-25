# 3_responder/responder.py

import pyttsx3
from pathlib import Path
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from state_tracker import StateTracker
from virtual_audio import VirtualAudioManager
from config import (TRANSCRIPTION_DIR, USE_VIRTUAL_DEVICE, TTS_SPEED, TTS_VOLUME, TTS_ENGINE,
                   VIRTUAL_DEVICE_NAME, VIRTUAL_DEVICE_INDEX, AUTO_SELECT_VIRTUAL)

# Removed watchdog import - using simple polling instead

class Responder:
    def __init__(
        self,
        transcription_dir: str = TRANSCRIPTION_DIR,
        state_file: str = "./data/state/responder_state.json",
        use_virtual_device: bool = USE_VIRTUAL_DEVICE
    ):
        # Use absolute paths directly
        project_root = Path(__file__).parent.parent

        self.transcription_dir = project_root / "data" / "transcriptions"
        self.state_file = project_root / "data" / "state" / "responder_state.json"

        self.state = StateTracker(str(self.state_file))

        # Initialize TTS
        self.tts_engine = TTS_ENGINE
        self.use_virtual_device = use_virtual_device

        # Initialize virtual audio manager
        self.virtual_audio_manager = None
        if self.use_virtual_device:
            self.virtual_audio_manager = VirtualAudioManager()
            if VIRTUAL_DEVICE_NAME:
                self.virtual_audio_manager.set_virtual_device(device_name=VIRTUAL_DEVICE_NAME)
            elif VIRTUAL_DEVICE_INDEX is not None:
                self.virtual_audio_manager.set_virtual_device(device_index=VIRTUAL_DEVICE_INDEX)
            elif AUTO_SELECT_VIRTUAL:
                self.virtual_audio_manager.set_virtual_device()

        # Initialize TTS engine
        if self.tts_engine == "pyttsx3":
            try:
                self.engine = pyttsx3.init()
                self.engine.setProperty('rate', TTS_SPEED)  # Speech speed
                self.engine.setProperty('volume', TTS_VOLUME)  # Volume 0-1
                print(f"[TTS] pyttsx3 engine initialized (speed: {TTS_SPEED} wpm)")
            except Exception as e:
                print(f"[ERROR] Failed to initialize pyttsx3: {e}")
                self.engine = None
                self.tts_engine = "gtts"  # Fallback to gTTS
                print("[TTS] Falling back to gTTS")

        # Initialize pygame for gTTS audio playback
        if self.tts_engine == "gtts":
            try:
                import pygame
                import os

                # Try different pygame initialization approaches
                success = False

                # First try: default initialization
                try:
                    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
                    success = True
                    print("[TTS] pygame mixer initialized with default settings")
                except Exception as e1:
                    print(f"[TTS] Default pygame init failed: {e1}")
                    try:
                        # Second try: use directsound driver
                        os.environ['SDL_AUDIODRIVER'] = 'directsound'
                        pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=1024)
                        success = True
                        print("[TTS] pygame mixer initialized with directsound driver")
                    except Exception as e2:
                        print(f"[TTS] Directsound pygame init failed: {e2}")
                        try:
                            # Third try: use waveout driver
                            os.environ['SDL_AUDIODRIVER'] = 'waveout'
                            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=2048)
                            success = True
                            print("[TTS] pygame mixer initialized with waveout driver")
                        except Exception as e3:
                            print(f"[TTS] Waveout pygame init failed: {e3}")

                if success:
                    # Stop any existing playback
                    pygame.mixer.music.stop()
                    pygame.mixer.music.unload()
                    print("[TTS] pygame mixer ready for gTTS")
                else:
                    print("[ERROR] All pygame initialization attempts failed")
                    self.tts_engine = None

            except Exception as e:
                print(f"[ERROR] pygame import/setup failed: {e}")
                self.tts_engine = None

        # Setup virtual device
        if self.use_virtual_device and self.virtual_audio_manager:
            self._setup_virtual_device()

    def _setup_virtual_device(self):
        """Configure virtual audio device using VirtualAudioManager"""
        if not self.virtual_audio_manager:
            print("[WARNING] Virtual audio manager not initialized")
            self.use_virtual_device = False
            return

        try:
            # Setup pygame mixer for virtual device
            if self.virtual_audio_manager.setup_pygame_for_virtual_device():
                device_name = self.virtual_audio_manager.virtual_device_name
                print(f"[VIRTUAL AUDIO] Configured for device: {device_name}")

                # List available output devices for reference
                output_devices = [d for d in self.virtual_audio_manager.available_devices if d['output_channels'] > 0]
                if output_devices:
                    print("[VIRTUAL AUDIO] Available output devices:")
                    for device in output_devices:
                        print(f"  - {device['name']} (index: {device['index']}, outputs: {device['output_channels']})")
                virtual_devices = self.virtual_audio_manager.find_virtual_devices()
                if virtual_devices:
                    print("[VIRTUAL AUDIO] Available virtual devices:")
                    for device in virtual_devices:
                        print(f"  - {device['name']} (index: {device['index']}, outputs: {device['output_channels']})")
            else:
                print("[WARNING] Failed to setup pygame for virtual device")
                self.use_virtual_device = False

        except Exception as e:
            print(f"[WARNING] Virtual audio setup failed: {e}")
            self.use_virtual_device = False

            # Show setup instructions
            print("[VIRTUAL AUDIO] Setup instructions:")
            print(self.virtual_audio_manager.get_setup_instructions())


    def _speak_gtts(self, text: str, output_filename: str):
        """Speak using Google TTS (saves to file then plays)"""
        try:
            from gtts import gTTS
            import pygame
            import os

            # Generate audio file with speed control
            # TTS_SPEED < 150 = slow speech, TTS_SPEED >= 150 = normal speed
            slow_speech = TTS_SPEED < 150
            print(f"[TTS] Speed setting: {TTS_SPEED} wpm -> {'slow' if slow_speech else 'normal'} speech")
            tts = gTTS(text=text, lang='ru', slow=slow_speech)
            audio_file = str(self.transcription_dir / f"{output_filename}_spoken.mp3")
            tts.save(audio_file)

            print(f"[TTS] Generated audio file: {audio_file}")

            # Play the file
            try:
                if self.use_virtual_device and self.virtual_audio_manager and self.virtual_audio_manager.selected_device:
                    # Try virtual device routing first
                    print(f"[TTS] Attempting virtual device routing: {self.virtual_audio_manager.virtual_device_name}")
                    success = self.virtual_audio_manager.play_tts_to_virtual_device(audio_file)
                    if success:
                        print(f"[TTS] Audio routed to virtual device")
                    else:
                        # Fallback to pygame for physical devices
                        print("[TTS] Virtual device failed, using pygame playback")
                        self._play_with_pygame(audio_file)
                else:
                    print("[ERROR] Virtual device not configured - TTS will be silent")

                # Additional delay to prevent gTTS rate limiting
                time.sleep(0.3)

                # Clean up the audio file
                try:
                    os.remove(audio_file)
                    print("[TTS] Cleaned up audio file")
                except:
                    pass

            except Exception as e:
                print(f"[ERROR] Audio playback failed: {e}")
                # Reset TTS system on playback failure
                self._reset_tts_system()
                # Clean up on failure too
                try:
                    if os.path.exists(audio_file):
                        os.remove(audio_file)
                except:
                    pass

            print("[SUCCESS] Spoken via gTTS")

        except Exception as e:
            print(f"[ERROR] gTTS failed: {e}")
            import traceback
            print(f"[TTS] gTTS traceback: {traceback.format_exc()}")

    def _play_with_pygame(self, audio_file: str):
        """Play audio file using pygame (fallback method)"""
        import pygame

        # Stop any currently playing audio
        pygame.mixer.music.stop()
        pygame.mixer.music.unload()

        # Small delay to ensure cleanup
        time.sleep(0.1)

        pygame.mixer.music.load(audio_file)
        # Set volume for gTTS (0.0 to 1.0)
        pygame.mixer.music.set_volume(TTS_VOLUME)
        print(f"[TTS] Volume setting: {TTS_VOLUME}")
        pygame.mixer.music.play()

        # Wait for completion with timeout
        max_wait = 30  # Max 30 seconds
        waited = 0
        while pygame.mixer.music.get_busy() and waited < max_wait:
            time.sleep(0.1)
            waited += 0.1

        if waited >= max_wait:
            print("[WARNING] Audio playback timed out")
            pygame.mixer.music.stop()
        else:
            print(f"[TTS] Audio completed in {waited:.1f}s")

        # Ensure music is stopped before unloading
        pygame.mixer.music.stop()
        pygame.mixer.music.unload()

    def _speak_immediately(self, text: str):
        """Speak text immediately using configured engine"""
        if self.tts_engine == "gtts":
            try:
                print(f"[TTS] Speaking via gTTS: '{text[:50]}...'")
                self._speak_gtts(text, "immediate_output")
            except Exception as e:
                print(f"[ERROR] gTTS speak failed: {e}")
                # Fallback to pyttsx3 if available
                if self.engine:
                    print("[TTS] Trying fallback to pyttsx3...")
                    try:
                        self.engine.say(text)
                        self.engine.runAndWait()
                        print("[SUCCESS] Spoken via pyttsx3 (fallback)")
                    except Exception as e2:
                        print(f"[ERROR] pyttsx3 fallback also failed: {e2}")

        elif self.tts_engine == "pyttsx3" and self.engine:
            try:
                print(f"[TTS] Speaking via pyttsx3: '{text[:50]}...'")
                self.engine.say(text)
                self.engine.runAndWait()
                print("[SUCCESS] Spoken via pyttsx3")
            except Exception as e:
                print(f"[ERROR] pyttsx3 speak failed: {e}")
        else:
            print(f"[ERROR] No TTS engine available (engine: {self.tts_engine})")

    def _reset_tts_system(self):
        """Reset TTS system if it gets into a bad state"""
        try:
            if self.tts_engine == "gtts":
                import pygame
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
                # Reinitialize mixer
                pygame.mixer.quit()
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
                print("[TTS] System reset completed")
        except Exception as e:
            print(f"[WARNING] TTS reset failed: {e}")

    def _cleanup(self):
        """Cleanup resources"""
        try:
            if self.tts_engine == "gtts":
                import pygame
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
                pygame.mixer.quit()
        except:
            pass
        print("[CLEANUP] Responder shutdown complete")

    def read_transcription(self, filepath: str) -> str:
        """Read transcription text from file with proper UTF-8 encoding"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return f.read().strip()
        except UnicodeDecodeError:
            # Fallback to latin-1 if UTF-8 fails
            try:
                with open(filepath, 'r', encoding='latin-1') as f:
                    return f.read().strip()
            except Exception as e:
                print(f"[ERROR] Reading transcription (fallback failed): {e}")
                return None
        except Exception as e:
            print(f"[ERROR] Reading transcription: {e}")
            return None

    def speak_text(self, text: str, output_filename: str):
        """
        Speak text immediately with proper throttling
        """
        try:
            if not text or not text.strip():
                print("[SKIP] Empty text, not speaking")
                return False

            print(f"[SPEAK] Speaking {len(text)} characters: '{text[:50]}...'")

            # Add small delay between TTS operations to prevent lag accumulation
            if hasattr(self, '_last_tts_time'):
                time_since_last = time.time() - self._last_tts_time
                if time_since_last < 0.3:  # Minimum 2 seconds between TTS
                    delay = 0.3 - time_since_last
                    print(f"[TTS] Throttling: waiting {delay:.1f}s")
                    time.sleep(delay)

            # Speak immediately
            self._speak_immediately(text)

            # Track timing for throttling
            self._last_tts_time = time.time()

            return True

        except Exception as e:
            print(f"[ERROR] TTS failed: {e}")
            import traceback
            print(f"[TTS] Traceback: {traceback.format_exc()}")
            return False

    def process_new_transcriptions(self):
        """Process new transcription files"""
        unprocessed = self.state.get_unprocessed_files(str(self.transcription_dir), '_transcribed.txt')

        if not unprocessed:
            print("[NO NEW] Waiting for transcriptions...")
            return

        print(f"[FOUND] {len(unprocessed)} new transcription(s)")

        for filename in unprocessed:
            filepath = self.transcription_dir / filename

            # Read text
            text = self.read_transcription(str(filepath))

            if text:
                self.speak_text(text, filename)
                self.state.mark_processed(filename)
            else:
                print(f"[SKIP] Skipping {filename}")

    def watch_and_respond(self):
        """
        Poll for new transcription files and respond
        Same logic as transcriber - simple and reliable
        """
        print(f"[WATCH] Starting simple polling for: {self.transcription_dir}")
        print("[WATCH] Press Ctrl+C to stop")

        # Process any existing unprocessed transcriptions on startup
        print("[INIT] Checking for existing unprocessed transcriptions...")
        self.process_new_transcriptions()

        try:
            reset_counter = 0
            while True:
                # Poll for new files every 0.5 seconds (much faster)
                time.sleep(0.125)
                reset_counter += 1

                # Get list of all transcription files (same as transcriber logic)
                all_files = []
                if self.transcription_dir.exists():
                    all_files = [f.name for f in self.transcription_dir.iterdir()
                               if f.is_file() and f.name.endswith('_transcribed.txt')]

                # Find unprocessed files (exact same logic as transcriber)
                unprocessed = self.state.get_unprocessed_files(str(self.transcription_dir), '_transcribed.txt')
                new_files = [f for f in all_files if f in unprocessed]

                if new_files:
                    print(f"[FOUND] {len(new_files)} new transcription(s)")
                    for filename in new_files:
                        self._process_single_transcription(filename)

                # Periodically reset TTS system to prevent lag accumulation
                if reset_counter >= 60:  # Every 60 seconds
                    print("[TTS] Periodic system reset")
                    self._reset_tts_system()
                    reset_counter = 0

        except KeyboardInterrupt:
            print("\n[STOP] Responder stopping...")
        except Exception as e:
            print(f"[ERROR] Polling failed: {e}")
            import traceback
            print(f"[DEBUG] Traceback: {traceback.format_exc()}")
        finally:
            # Cleanup
            self._cleanup()
            print("[STOP] Responder stopped")

    def _process_single_transcription(self, filename):
        """Process a single transcription file"""
        try:
            filepath = str(self.transcription_dir / filename)
            print(f"[PROCESS] {filename}")

            # Verify file exists and is ready
            if not os.path.exists(filepath):
                print(f"[SKIP] File not found: {filepath}")
                return

            # Read the transcription
            text = self.read_transcription(filepath)
            if not text:
                print(f"[SKIP] Could not read {filename}")
                return

            # Speak the text
            output_filename = filename.replace('_transcribed.txt', '_transcribed')
            success = self.speak_text(text, output_filename)

            if success:
                self.state.mark_processed(filename)
                print(f"[SUCCESS] Spoken {filename}")
            else:
                print(f"[FAILED] Could not speak {filename}")

        except Exception as e:
            print(f"[ERROR] Processing {filename}: {e}")

if __name__ == "__main__":
    responder = Responder(use_virtual_device=USE_VIRTUAL_DEVICE)
    responder.watch_and_respond()
