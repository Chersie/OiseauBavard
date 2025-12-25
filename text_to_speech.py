"""
Text-to-Speech Module
Handles text-to-speech synthesis and audio playback.
"""

import pyttsx3
import logging
import tempfile
import os
import time
from typing import Optional, Dict, Any
from pathlib import Path

logger = logging.getLogger(__name__)

class TextToSpeech:
    """Handles text-to-speech synthesis using pyttsx3 or gTTS."""

    def __init__(self, engine: str = "pyttsx3", voice_id: int = 0,
                 rate: float = 200, volume: float = 0.9):
        self.engine_type = engine.lower()
        self.voice_id = voice_id
        self.rate = rate
        self.volume = volume
        self.engine = None
        self.gtts_available = False
        self.is_speaking = False  # Flag to prevent overlapping TTS calls

        # Output directory for saved audio
        self.output_dir = Path("./output")
        self.output_dir.mkdir(exist_ok=True)

        # Check for gTTS availability
        if self.engine_type == "gtts":
            try:
                import gtts
                self.gtts_available = True
                logger.info("gTTS is available for online TTS")
            except ImportError:
                logger.warning("gTTS not available, falling back to pyttsx3")
                self.engine_type = "pyttsx3"

    def initialize_engine(self) -> bool:
        """Initialize the TTS engine."""
        try:
            if self.engine_type == "pyttsx3":
                return self._init_pyttsx3()
            elif self.engine_type == "gtts":
                return self._init_gtts()
            else:
                logger.error(f"Unsupported TTS engine: {self.engine_type}")
                return False
        except Exception as e:
            logger.error(f"Failed to initialize TTS engine: {e}")
            return False

    def _init_pyttsx3(self) -> bool:
        """Initialize pyttsx3 engine."""
        try:
            # Always create a fresh engine instance
            if self.engine is not None:
                try:
                    self.engine.stop()
                except:
                    pass

            self.engine = pyttsx3.init()

            # Configure voice properties
            self.engine.setProperty('rate', int(self.rate))
            self.engine.setProperty('volume', self.volume)

            # Set voice
            voices = self.engine.getProperty('voices')
            if voices and len(voices) > self.voice_id:
                self.engine.setProperty('voice', voices[self.voice_id].id)
                logger.info(f"Using voice: {voices[self.voice_id].name}")
            else:
                logger.warning(f"Voice ID {self.voice_id} not available, using default")

            logger.info("pyttsx3 engine initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize pyttsx3: {e}")
            return False

    def _init_gtts(self) -> bool:
        """Initialize gTTS (Google Text-to-Speech)."""
        if not self.gtts_available:
            return False

        try:
            import gtts
            self.engine = gtts
            logger.info("gTTS engine initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize gTTS: {e}")
            return False

    def synthesize_speech(self, text: str, save_to_file: bool = False,
                         filename: Optional[str] = None) -> bool:
        """Convert text to speech and play it.

        Args:
            text: Text to convert to speech
            save_to_file: Whether to save audio to file
            filename: Optional custom filename

        Returns:
            True if successful, False otherwise
        """
        if not text.strip():
            logger.warning("Empty text provided to TTS")
            return False

        # Prevent overlapping TTS calls
        if self.is_speaking:
            logger.warning("TTS already in progress, skipping this request")
            return False

        if not self.initialize_engine():
            return False

        try:
            self.is_speaking = True
            if self.engine_type == "pyttsx3":
                result = self._synthesize_pyttsx3(text, save_to_file, filename)
            elif self.engine_type == "gtts":
                result = self._synthesize_gtts(text, save_to_file, filename)
            else:
                logger.error(f"Unsupported engine type: {self.engine_type}")
                result = False
            return result

        except Exception as e:
            logger.error(f"Error during speech synthesis: {e}")
            return False
        finally:
            self.is_speaking = False

    def _synthesize_pyttsx3(self, text: str, save_to_file: bool, filename: Optional[str]) -> bool:
        """Synthesize speech using pyttsx3."""
        try:
            start_time = time.time()

            if save_to_file:
                # Generate filename if not provided
                if not filename:
                    timestamp = int(time.time())
                    filename = f"tts_output_{timestamp}.wav"

                filepath = self.output_dir / filename

                # pyttsx3 can save to file
                self.engine.save_to_file(text, str(filepath))
                self.engine.runAndWait()

                synthesis_time = time.time() - start_time
                logger.info(f"TTS audio saved to: {filepath} ({synthesis_time:.2f}s)")
                return True

            else:
                # Speak directly
                # Clear any pending speech and stop current speech
                try:
                    self.engine.stop()
                except:
                    pass  # Ignore errors if engine doesn't support stop

                # Small delay to ensure engine is ready
                time.sleep(0.1)

                self.engine.say(text)
                self.engine.runAndWait()

                synthesis_time = time.time() - start_time
                logger.info(f"TTS playback completed ({synthesis_time:.2f}s)")
                return True

        except Exception as e:
            logger.error(f"pyttsx3 synthesis failed: {e}")
            return False

    def _synthesize_gtts(self, text: str, save_to_file: bool, filename: Optional[str]) -> bool:
        """Synthesize speech using gTTS."""
        if not self.gtts_available:
            return False

        try:
            import gtts
            start_time = time.time()

            # Create gTTS object
            tts = gtts.gTTS(text=text, lang='en', slow=False)

            if save_to_file:
                # Generate filename if not provided
                if not filename:
                    timestamp = int(time.time())
                    filename = f"gtts_output_{timestamp}.mp3"

                filepath = self.output_dir / filename
                tts.save(str(filepath))

                synthesis_time = time.time() - start_time
                logger.info(f"gTTS audio saved to: {filepath} ({synthesis_time:.2f}s)")
                return True

            else:
                # Save to temporary file and play
                with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_file:
                    temp_path = temp_file.name

                try:
                    tts.save(temp_path)

                    # Play the audio file
                    self._play_audio_file(temp_path)

                    synthesis_time = time.time() - start_time
                    logger.info(f"gTTS playback completed ({synthesis_time:.2f}s)")

                finally:
                    # Clean up temp file
                    try:
                        os.unlink(temp_path)
                    except:
                        pass

                return True

        except Exception as e:
            logger.error(f"gTTS synthesis failed: {e}")
            return False

    def _play_audio_file(self, filepath: str):
        """Play an audio file using platform-appropriate method."""
        try:
            import platform
            system = platform.system().lower()

            if system == "windows":
                # Use Windows media player or similar
                os.startfile(filepath)
            elif system == "darwin":  # macOS
                os.system(f"afplay '{filepath}'")
            else:  # Linux and others
                os.system(f"xdg-open '{filepath}'")

        except Exception as e:
            logger.warning(f"Could not play audio file: {e}")

    def get_available_voices(self) -> list:
        """Get list of available voices for pyttsx3."""
        if self.engine_type != "pyttsx3" or not self.initialize_engine():
            return []

        try:
            voices = self.engine.getProperty('voices')
            return [
                {
                    'id': i,
                    'name': voice.name,
                    'languages': voice.languages,
                    'gender': getattr(voice, 'gender', None),
                    'age': getattr(voice, 'age', None)
                }
                for i, voice in enumerate(voices)
            ] if voices else []
        except Exception as e:
            logger.error(f"Failed to get voices: {e}")
            return []

    def set_voice(self, voice_id: int) -> bool:
        """Set the voice by ID."""
        if self.engine_type != "pyttsx3" or not self.initialize_engine():
            return False

        try:
            voices = self.engine.getProperty('voices')
            if voices and len(voices) > voice_id:
                self.engine.setProperty('voice', voices[voice_id].id)
                self.voice_id = voice_id
                logger.info(f"Voice changed to: {voices[voice_id].name}")
                return True
            else:
                logger.warning(f"Voice ID {voice_id} not available")
                return False
        except Exception as e:
            logger.error(f"Failed to set voice: {e}")
            return False

    def set_rate(self, rate: float) -> bool:
        """Set speech rate."""
        if self.engine_type != "pyttsx3" or not self.initialize_engine():
            return False

        try:
            self.engine.setProperty('rate', int(rate))
            self.rate = rate
            logger.info(f"Speech rate set to: {rate}")
            return True
        except Exception as e:
            logger.error(f"Failed to set rate: {e}")
            return False

    def set_volume(self, volume: float) -> bool:
        """Set speech volume (0.0 to 1.0)."""
        if self.engine_type != "pyttsx3" or not self.initialize_engine():
            return False

        try:
            volume = max(0.0, min(1.0, volume))  # Clamp to valid range
            self.engine.setProperty('volume', volume)
            self.volume = volume
            logger.info(f"Speech volume set to: {volume}")
            return True
        except Exception as e:
            logger.error(f"Failed to set volume: {e}")
            return False

    def stop_speech(self):
        """Stop current speech synthesis."""
        if self.engine and self.engine_type == "pyttsx3":
            try:
                self.engine.stop()
                logger.info("Speech synthesis stopped")
            except Exception as e:
                logger.error(f"Failed to stop speech: {e}")

    def cleanup(self):
        """Clean up TTS resources."""
        try:
            if self.engine and self.engine_type == "pyttsx3":
                self.engine.stop()
            logger.info("TTS resources cleaned up")
        except Exception as e:
            logger.error(f"Error during TTS cleanup: {e}")
