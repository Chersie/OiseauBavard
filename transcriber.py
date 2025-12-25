"""
Speech-to-Text Module
Handles transcription using OpenAI Whisper.
"""

import whisper
import logging
import tempfile
import os
from typing import Optional, Dict, Any, Union
import numpy as np

logger = logging.getLogger(__name__)

class Transcriber:
    """Handles speech-to-text transcription using Whisper."""

    def __init__(self, model_size: str = "base", language: Optional[str] = None, force_language: bool = False):
        self.model_size = model_size
        self.language = language
        self.force_language = force_language or (language is not None)  # Force language if specified
        self.model = None

        # Validate model size
        valid_models = ["tiny", "base", "small", "medium", "large"]
        if model_size not in valid_models:
            logger.warning(f"Invalid model size '{model_size}'. Using 'base' instead.")
            self.model_size = "base"

    def load_model(self) -> bool:
        """Load the Whisper model."""
        if self.model is None:
            try:
                logger.info(f"Loading Whisper model: {self.model_size} (this may take a few minutes on first run)")
                self.model = whisper.load_model(self.model_size)
                logger.info("Whisper model loaded successfully")
                return True
            except Exception as e:
                logger.error(f"Failed to load Whisper model: {e}")
                return False
        return True

    def transcribe_audio(self, audio_data: Union[np.ndarray, str]) -> Dict[str, Any]:
        """Transcribe audio data to text.

        Args:
            audio_data: Numpy array of audio samples or path to audio file

        Returns:
            Dictionary containing transcription results:
            {
                "text": transcribed text,
                "language": detected language,
                "confidence": confidence score (0-1),
                "segments": list of segments with timestamps (if available)
            }
        """
        if not self.load_model():
            return {
                "text": "",
                "language": self.language,
                "confidence": 0.0,
                "error": "Failed to load model"
            }

        try:
            # Prepare audio for Whisper
            if isinstance(audio_data, np.ndarray):
                # Convert numpy array to the format Whisper expects
                # Whisper expects audio as numpy array with sample rate 16000
                audio = audio_data.astype(np.float32)
            elif isinstance(audio_data, str) and os.path.isfile(audio_data):
                # Load audio file
                audio = whisper.load_audio(audio_data)
            else:
                logger.error("Invalid audio input: must be numpy array or valid file path")
                return {
                    "text": "",
                    "language": self.language,
                    "confidence": 0.0,
                    "error": "Invalid audio input"
                }

            # Set up transcription options
            transcribe_options = {
                "fp16": False,  # Disable half-precision for CPU compatibility
                "language": self.language if self.language else None,  # Force language or None for auto-detection
                "verbose": False
            }

            # If forcing language, add additional parameters to prevent auto-detection
            if self.force_language and self.language:
                logger.info(f"Forcing language to: {self.language}")
                transcribe_options.update({
                    "task": "transcribe",  # Explicitly set task
                    "no_speech_threshold": 0.6,  # Higher threshold for better language sticking
                })

            logger.info("Starting transcription...")
            start_time = __import__('time').time()

            # Perform transcription
            result = self.model.transcribe(audio, **transcribe_options)

            transcription_time = __import__('time').time() - start_time
            logger.info(".2f")

            # Extract results
            transcribed_text = result.get("text", "").strip()

            # Determine the language to use
            detected_language = result.get("language")
            if self.force_language and self.language:
                final_language = self.language
                logger.debug(f"Forced language: {final_language} (detected: {detected_language})")
            else:
                final_language = detected_language

            if not transcribed_text:
                logger.warning("No speech detected in audio")
                return {
                    "text": "",
                    "language": final_language,
                    "confidence": 0.0,
                    "error": "No speech detected"
                }

            # Calculate confidence (using average segment confidence if available)
            confidence = 0.0
            segments = result.get("segments", [])
            if segments:
                confidences = [seg.get("confidence", 0.0) for seg in segments if "confidence" in seg]
                if confidences:
                    confidence = sum(confidences) / len(confidences)
                else:
                    # Fallback: estimate confidence based on text length and other factors
                    confidence = min(0.9, len(transcribed_text.split()) / 50.0)  # Rough heuristic

            # Sanitize Unicode characters for logging
            safe_text = transcribed_text.encode('utf-8').decode('utf-8', errors='replace')
            language_info = f"Forced language: {final_language}" if self.force_language and self.language else f"Detected language: {detected_language}"
            logger.info(f"Transcription completed: '{safe_text[:100]}{'...' if len(safe_text) > 100 else ''}'")
            logger.info(f"{language_info}, Confidence: {confidence:.2f}")

            return {
                "text": transcribed_text,
                "language": final_language,
                "confidence": confidence,
                "segments": segments,
                "processing_time": transcription_time,
                "detected_language": detected_language  # Keep original detection for reference
            }

        except Exception as e:
            logger.error(f"Error during transcription: {e}")
            return {
                "text": "",
                "language": self.language,
                "confidence": 0.0,
                "error": str(e)
            }

    def get_available_languages(self) -> list:
        """Get list of languages supported by Whisper."""
        return [
            "en", "zh", "de", "es", "ru", "ko", "fr", "ja", "pt", "tr", "pl", "ca", "nl",
            "ar", "sv", "it", "id", "hi", "fi", "vi", "he", "uk", "el", "ms", "cs", "ro",
            "da", "hu", "ta", "no", "th", "ur", "hr", "bg", "lt", "la", "mi", "ml", "cy",
            "sk", "te", "fa", "lv", "bn", "sr", "az", "sl", "kn", "et", "mk", "br", "eu",
            "is", "hy", "ne", "mn", "bs", "kk", "sq", "sw", "gl", "mr", "pa", "si", "km",
            "sn", "yo", "so", "af", "oc", "ka", "be", "tg", "sd", "gu", "am", "yi", "lo",
            "uz", "fo", "ht", "ps", "tk", "nn", "mt", "sa", "lb", "my", "bo", "tl", "mg",
            "as", "tt", "haw", "ln", "ha", "ba", "jw", "su"
        ]
