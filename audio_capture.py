"""
Audio Capture Module
Handles microphone input and audio processing.
"""

import numpy as np
import time
import logging
import wave
import os
from typing import Optional, Tuple
from pathlib import Path
import config

# Try to import PyAudio, fall back to sounddevice if not available
try:
    import pyaudio
    AUDIO_BACKEND = "pyaudio"
except ImportError:
    try:
        import sounddevice as sd
        AUDIO_BACKEND = "sounddevice"
        logging.warning("PyAudio not available, using sounddevice as fallback")
    except ImportError:
        AUDIO_BACKEND = None
        logging.error("Neither PyAudio nor sounddevice available. Audio capture disabled.")

# Set up logging
logger = logging.getLogger(__name__)

class AudioCapture:
    """Handles microphone audio capture and processing."""

    def __init__(self, sample_rate: int = 16000, channels: int = 1, chunk_size: int = 2048):
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.audio = None
        self.stream = None
        self.temp_dir = Path("./temp_audio")
        self.temp_dir.mkdir(exist_ok=True)

        if AUDIO_BACKEND == "pyaudio":
            self.format = pyaudio.paInt16  # 16-bit audio
        elif AUDIO_BACKEND == "sounddevice":
            # sounddevice uses float32 by default
            pass
        else:
            logging.error("No audio backend available")


    def detect_voice_activity(self, audio_chunk: np.ndarray, threshold: float = None) -> bool:
        """Simple voice activity detection based on energy and spectral characteristics.

        Args:
            audio_chunk: Audio chunk to analyze
            threshold: Voice activity threshold (uses config if None)

        Returns:
            True if voice activity detected, False otherwise
        """
        if threshold is None:
            threshold = config.VOICE_ACTIVITY_THRESHOLD

        # Calculate RMS energy
        rms = np.sqrt(np.mean(audio_chunk**2))

        # Basic voice activity detection: check if energy is above threshold
        # and has some frequency content (not pure DC)
        if rms > threshold:
            # Check for frequency content (simple spectral centroid approximation)
            # This helps distinguish between noise and actual speech
            if len(audio_chunk) > 10:
                # Calculate zero-crossing rate (rough approximation of frequency content)
                zero_crossings = np.sum(np.abs(np.diff(np.sign(audio_chunk))))
                zcr_rate = zero_crossings / len(audio_chunk)

                # Voice typically has moderate ZCR (not too low like DC, not too high like white noise)
                if 0.1 < zcr_rate < 0.5:
                    return True

        return False

    def initialize_audio(self) -> bool:
        """Initialize audio backend and check for microphone availability."""
        try:
            if AUDIO_BACKEND == "pyaudio":
                return self._init_pyaudio()
            elif AUDIO_BACKEND == "sounddevice":
                return self._init_sounddevice()
            else:
                logger.error("No audio backend available")
                return False

        except Exception as e:
            logger.error(f"Failed to initialize audio: {e}")
            return False

    def _init_pyaudio(self) -> bool:
        """Initialize PyAudio backend."""
        try:
            self.audio = pyaudio.PyAudio()

            # Check if microphone is available
            device_count = self.audio.get_device_count()
            input_devices = []

            for i in range(device_count):
                device_info = self.audio.get_device_info_by_index(i)
                if device_info.get('maxInputChannels') > 0:
                    input_devices.append((i, device_info.get('name', f'Device {i}')))

            if not input_devices:
                logger.error("No input devices (microphones) found")
                return False

            logger.info(f"Found {len(input_devices)} input device(s) with PyAudio:")
            for idx, name in input_devices:
                logger.info(f"  {idx}: {name}")

            return True

        except Exception as e:
            logger.error(f"Failed to initialize PyAudio: {e}")
            return False

    def _init_sounddevice(self) -> bool:
        """Initialize sounddevice backend."""
        try:
            # sounddevice automatically handles device detection
            devices = sd.query_devices()
            input_devices = [i for i, dev in enumerate(devices) if dev.get('max_input_channels', 0) > 0]

            if not input_devices:
                logger.error("No input devices (microphones) found")
                return False

            logger.info(f"Found {len(input_devices)} input device(s) with sounddevice:")
            for idx in input_devices:
                dev = devices[idx]
                logger.info(f"  {idx}: {dev.get('name', f'Device {idx}')}")

            return True

        except Exception as e:
            logger.error(f"Failed to initialize sounddevice: {e}")
            return False

    def record_audio(self, duration: int = 10, silence_threshold: float = None,
                    save_debug: bool = False) -> Optional[np.ndarray]:
        """Record audio from microphone for specified duration or until silence.

        Args:
            duration: Maximum recording duration in seconds
            silence_threshold: Threshold for silence detection (RMS). Uses config value if None
            save_debug: Whether to save audio to WAV file for debugging

        Returns:
            Numpy array of audio data or None if failed
        """
        if not self.initialize_audio():
            return None

        # Use config threshold if not specified
        if silence_threshold is None:
            silence_threshold = config.SILENCE_THRESHOLD

        try:
            if AUDIO_BACKEND == "pyaudio":
                return self._record_pyaudio(duration, silence_threshold, save_debug)
            elif AUDIO_BACKEND == "sounddevice":
                return self._record_sounddevice(duration, silence_threshold, save_debug)
            else:
                logger.error("No audio backend available for recording")
                return None

        except Exception as e:
            logger.error(f"Error during recording: {e}")
            return None

    def _record_pyaudio(self, duration: int, silence_threshold: float, save_debug: bool) -> Optional[np.ndarray]:
        """Record audio using PyAudio backend."""
        try:
            # Open audio stream
            self.stream = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk_size
            )

            chunk_duration = self.chunk_size / self.sample_rate
            max_silence_chunks = int(config.MAX_SILENCE_DURATION / chunk_duration)

            logger.info(f"Recording audio for up to {duration} seconds (silence threshold: {silence_threshold}, max silence: {config.MAX_SILENCE_DURATION}s)...")
            logger.debug(f"Chunk duration: {chunk_duration:.3f}s, Max silence chunks: {max_silence_chunks}")

            frames = []
            start_time = time.time()
            silence_counter = 0

            while time.time() - start_time < duration:
                try:
                    # Read audio chunk
                    data = self.stream.read(self.chunk_size, exception_on_overflow=False)
                    audio_chunk = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0

                    # Check for silence using VAD
                    is_voice_active = self.detect_voice_activity(audio_chunk, silence_threshold)
                    rms = np.sqrt(np.mean(audio_chunk**2))
                    logger.debug(f"RMS: {rms:.6f}, Voice active: {is_voice_active}")

                    if not is_voice_active:
                        silence_counter += 1
                        logger.debug(f"Silence detected ({silence_counter}/{max_silence_chunks})")
                        if silence_counter >= max_silence_chunks:
                            logger.info("Silence detected, stopping recording")
                            break
                    else:
                        silence_counter = 0
                        logger.debug("Voice activity detected, resetting silence counter")

                    frames.append(audio_chunk)

                except Exception as e:
                    logger.warning(f"Error reading audio chunk: {e}")
                    continue

            # Close stream
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None

            if not frames:
                logger.warning("No audio data captured")
                return None

            # Combine all frames
            audio_data = np.concatenate(frames)

            # Check minimum speech duration
            actual_duration = len(audio_data) / self.sample_rate
            if actual_duration < config.MIN_SPEECH_DURATION:
                logger.warning(f"Recording too short ({actual_duration:.1f}s < {config.MIN_SPEECH_DURATION}s), discarding")
                return None

            # Normalize audio
            if len(audio_data) > 0:
                max_val = np.max(np.abs(audio_data))
                if max_val > 0:
                    audio_data = audio_data / max_val

            logger.info(f"Recording completed. Captured {len(audio_data)} samples "
                       f"({actual_duration:.1f} seconds)")

            # Save debug file if requested
            if save_debug:
                self._save_debug_audio(audio_data)

            return audio_data

        except Exception as e:
            logger.error(f"Error during PyAudio recording: {e}")
            return None

    def _record_sounddevice(self, duration: int, silence_threshold: float, save_debug: bool) -> Optional[np.ndarray]:
        """Record audio using sounddevice backend with proper real-time silence detection."""
        try:
            logger.info(f"Recording audio for up to {duration} seconds (silence threshold: {silence_threshold})")

            # Use callback-based recording for real-time processing
            audio_data = []
            silence_counter = 0
            max_silence_chunks = int(config.MAX_SILENCE_DURATION / (self.chunk_size / self.sample_rate))
            start_time = time.time()
            recording_active = True

            def audio_callback(indata, frames, time_info, status):
                nonlocal silence_counter, recording_active

                if status:
                    logger.warning(f"Audio callback status: {status}")

                if not recording_active:
                    raise sd.CallbackStop()

                # Process audio chunk
                chunk = indata.flatten().astype(np.float32)
                audio_data.append(chunk)

                # Check for silence using VAD
                is_voice_active = self.detect_voice_activity(chunk, silence_threshold)
                rms = np.sqrt(np.mean(chunk**2))

                # Debug logging for RMS values
                logger.debug(f"RMS: {rms:.6f}, Voice active: {is_voice_active}")

                if not is_voice_active:
                    silence_counter += 1
                    logger.debug(f"Silence detected ({silence_counter}/{max_silence_chunks})")
                    if silence_counter >= max_silence_chunks:
                        logger.info("Silence detected, stopping recording")
                        recording_active = False
                        raise sd.CallbackStop()
                else:
                    silence_counter = 0
                    logger.debug("Voice activity detected, resetting silence counter")

            # Start recording with callback
            with sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=np.float32,
                blocksize=self.chunk_size,
                callback=audio_callback
            ):
                # Wait for either duration timeout or silence detection
                while recording_active and (time.time() - start_time) < duration:
                    time.sleep(0.01)  # Small sleep to prevent busy waiting

            # Concatenate all chunks
            if not audio_data:
                logger.warning("No audio data captured")
                return None

            audio_data = np.concatenate(audio_data)

            # Normalize audio
            max_val = np.max(np.abs(audio_data))
            if max_val > 0:
                audio_data = audio_data / max_val

            actual_duration = len(audio_data) / self.sample_rate
            logger.info(f"Recording completed. Captured {len(audio_data)} samples "
                       f"({actual_duration:.1f} seconds)")

            # Save debug file if requested
            if save_debug:
                self._save_debug_audio(audio_data)

            return audio_data

        except Exception as e:
            logger.error(f"Error during sounddevice recording: {e}")
            return None

    def _save_debug_audio(self, audio_data: np.ndarray):
        """Save audio data to WAV file for debugging."""
        try:
            timestamp = int(time.time())
            filename = self.temp_dir / f"debug_recording_{timestamp}.wav"

            # Convert back to int16 for WAV file
            wav_data = (audio_data * 32767).astype(np.int16)

            with wave.open(str(filename), 'wb') as wav_file:
                wav_file.setnchannels(self.channels)
                wav_file.setsampwidth(2)  # 16-bit = 2 bytes
                wav_file.setframerate(self.sample_rate)
                wav_file.writeframes(wav_data.tobytes())

            logger.info(f"Debug audio saved to: {filename}")

        except Exception as e:
            logger.error(f"Failed to save debug audio: {e}")

    def close(self):
        """Clean up audio resources."""
        try:
            if self.stream:
                self.stream.stop_stream()
                self.stream.close()
                self.stream = None

            if self.audio:
                self.audio.terminate()
                self.audio = None

            logger.info("Audio resources cleaned up")

        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
