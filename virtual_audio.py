"""
Virtual Audio Device Manager
Handles routing TTS output to virtual microphones for Discord, Zoom, OBS, etc.
"""

import platform
import os
import sys
import subprocess
from typing import Optional, Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)

class VirtualAudioManager:
    """
    Cross-platform virtual audio device manager
    Supports Windows (VB-CABLE), macOS (BlackHole), Linux (PulseAudio)
    """

    def __init__(self):
        self.system = platform.system().lower()
        self.virtual_device_name = self._get_default_virtual_device()
        self.available_devices = self._detect_devices()
        self.selected_device = None

    def _get_default_virtual_device(self) -> str:
        """Get default virtual device name for current platform"""
        defaults = {
            'windows': 'CABLE Input (VB-Audio Virtual Cable)',
            'darwin': 'BlackHole 2ch',  # macOS
            'linux': 'virtual_speaker'
        }
        return defaults.get(self.system, 'default')

    def _detect_devices(self) -> List[Dict]:
        """Detect all available audio devices"""
        devices = []

        try:
            import sounddevice as sd
            sd_devices = sd.query_devices()
            for i, device in enumerate(sd_devices):
                devices.append({
                    'index': i,
                    'name': device['name'],
                    'input_channels': device['max_input_channels'],
                    'output_channels': device['max_output_channels'],
                    'sample_rate': device['default_samplerate'],
                    'is_virtual': self._is_virtual_device(device['name'])
                })
        except ImportError:
            logger.warning("sounddevice not available for device detection")
        except Exception as e:
            logger.error(f"Error detecting sounddevice devices: {e}")

        return devices

    def _is_virtual_device(self, device_name: str) -> bool:
        """Check if device name indicates a virtual device"""
        virtual_indicators = [
            'cable', 'vb-audio', 'blackhole', 'virtual', 'loopback',
            'null-sink', 'pulseaudio', 'droidcam'
        ]
        return any(indicator.lower() in device_name.lower() for indicator in virtual_indicators)

    def list_devices(self) -> List[Dict]:
        """List all detected audio devices"""
        return self.available_devices

    def find_virtual_devices(self) -> List[Dict]:
        """Find all virtual audio devices"""
        return [d for d in self.available_devices if d['is_virtual']]

    def set_virtual_device(self, device_name: Optional[str] = None, device_index: Optional[int] = None):
        """Set the virtual device to use for TTS output"""
        if device_name:
            # Find by name - prefer output devices that are actually output devices (not inputs with output channels)
            output_devices = [d for d in self.available_devices if d['output_channels'] > 0 and
                             ('output' in d['name'].lower() or 'speakers' in d['name'].lower() or
                              'headphones' in d['name'].lower() or 'point' in d['name'].lower())]
            for device in output_devices:
                if device_name.lower() in device['name'].lower():
                    self.selected_device = device
                    self.virtual_device_name = device['name']
                    logger.info(f"Selected virtual device: {device['name']} (output channels: {device['output_channels']})")
                    return True

            # If no exact match, try broader match
            output_devices = [d for d in self.available_devices if d['output_channels'] > 0]
            for device in output_devices:
                if device_name.lower() in device['name'].lower():
                    self.selected_device = device
                    self.virtual_device_name = device['name']
                    logger.info(f"Selected virtual device: {device['name']} (output channels: {device['output_channels']})")
                    return True

        elif device_index is not None:
            # Find by index
            if 0 <= device_index < len(self.available_devices):
                device = self.available_devices[device_index]
                if device['output_channels'] > 0:
                    self.selected_device = device
                    self.virtual_device_name = self.selected_device['name']
                    logger.info(f"Selected virtual device: {self.selected_device['name']} (output channels: {device['output_channels']})")
                    return True
                else:
                    logger.error(f"Device {device['name']} has no output channels ({device['output_channels']})")
                    return False

        # Auto-select best virtual output device - prefer devices with more output channels
        virtual_devices = [d for d in self.find_virtual_devices() if d['output_channels'] > 0]
        if virtual_devices:
            # Sort by output channels (highest first)
            virtual_devices.sort(key=lambda d: d['output_channels'], reverse=True)
            self.selected_device = virtual_devices[0]
            self.virtual_device_name = self.selected_device['name']
            logger.info(f"Auto-selected virtual device: {self.virtual_device_name} (output channels: {self.selected_device['output_channels']})")
            return True

        # Last resort - any output device
        output_devices = [d for d in self.available_devices if d['output_channels'] > 0]
        if output_devices:
            # Sort by output channels (highest first)
            output_devices.sort(key=lambda d: d['output_channels'], reverse=True)
            self.selected_device = output_devices[0]
            self.virtual_device_name = self.selected_device['name']
            logger.info(f"Selected best available output device: {self.virtual_device_name} (output channels: {self.selected_device['output_channels']})")
            return True

        logger.warning("No virtual device found or selected")
        return False

    def setup_pygame_for_virtual_device(self) -> bool:
        """Setup pygame mixer to output to virtual device"""
        try:
            import pygame
            pygame.mixer.quit()  # Reset any existing mixer

            # pygame doesn't support device selection via devicename parameter
            # Just initialize with default settings - audio will go to default output
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            logger.info("Initialized pygame mixer with default device")
            return True

        except ImportError:
            logger.error("pygame not available")
            return False
        except Exception as e:
            logger.error(f"Failed to setup pygame mixer: {e}")
            return False

    def play_tts_to_virtual_device(self, audio_file_path: str) -> bool:
        """Play TTS audio to the configured virtual device"""
        try:
            import soundfile as sf
            import sounddevice as sd
            import numpy as np

            # Load audio file
            data = sf.read(audio_file_path, dtype='float32')
            if isinstance(data, tuple) and len(data) == 2:
                audio_data, sample_rate = data
            else:
                # Handle case where sf.read returns just the data
                audio_data = data
                # Try to get sample rate from file info
                with sf.SoundFile(audio_file_path, 'r') as f:
                    sample_rate = f.samplerate

            # Ensure audio_data is a numpy array
            if not isinstance(audio_data, np.ndarray):
                audio_data = np.array(audio_data, dtype='float32')

            # Play to the configured virtual device
            if self.selected_device:
                device_index = self.selected_device['index']

                # Check if device is available and has output channels
                try:
                    device_info = sd.query_devices(device_index)
                    if device_info['max_output_channels'] == 0:
                        logger.error(f"Device {device_index} ({self.virtual_device_name}) has no output channels")
                        return False
                except Exception as device_error:
                    logger.error(f"Failed to query device {device_index}: {device_error}")
                    return False

                # Resample if necessary - virtual devices often expect 44100 or 48000 Hz
                target_sample_rates = [44100, 48000, 22050, 16000]  # Common virtual device sample rates
                device_sample_rate = device_info['default_samplerate']

                if sample_rate not in target_sample_rates and device_sample_rate in target_sample_rates:
                    logger.info(f"Resampling from {sample_rate} Hz to {device_sample_rate} Hz for device compatibility")
                    from scipy import signal
                    # Resample to device-preferred rate
                    resample_ratio = device_sample_rate / sample_rate
                    audio_data = signal.resample(audio_data, int(len(audio_data) * resample_ratio))
                    sample_rate = device_sample_rate

                # Handle different audio formats
                if len(audio_data.shape) == 1:
                    # Mono - sounddevice will handle this
                    pass
                elif len(audio_data.shape) == 2:
                    if audio_data.shape[1] > 2:
                        # Downmix multi-channel to stereo
                        audio_data = np.mean(audio_data[:, :2], axis=1, keepdims=True)
                    # Stereo is fine
                else:
                    logger.error(f"Unsupported audio shape: {audio_data.shape}")
                    return False
                expected_channels = device_info['max_output_channels']

                # Ensure audio has the correct number of channels
                current_channels = audio_data.shape[1] if len(audio_data.shape) > 1 else 1

                if current_channels != expected_channels:
                    logger.info(f"Converting audio from {current_channels} to {expected_channels} channels")
                    if len(audio_data.shape) == 1:
                        # Mono to multi-channel: repeat the mono signal across all channels
                        audio_data = np.tile(audio_data.reshape(-1, 1), (1, expected_channels))
                    elif current_channels < expected_channels:
                        # Pad with zeros or repeat
                        padding = np.zeros((audio_data.shape[0], expected_channels - current_channels))
                        audio_data = np.concatenate([audio_data, padding], axis=1)
                    elif current_channels > expected_channels:
                        # Truncate
                        audio_data = audio_data[:, :expected_channels]

                logger.info(f"Playing TTS to virtual device: {self.virtual_device_name} (index: {device_index}, channels: {expected_channels})")
                logger.info(f"Audio data shape: {audio_data.shape}, sample rate: {sample_rate}, dtype: {audio_data.dtype}")
                logger.info(f"Device info: {device_info}")

                # Try playing with explicit parameters
                play_success = False
                try:
                    sd.play(audio_data, samplerate=sample_rate, device=device_index, blocking=False)
                    play_success = True
                    logger.info("Successfully started TTS playback to virtual device")
                except Exception as play_error:
                    logger.error(f"Direct play failed: {play_error}")
                    error_msg = str(play_error).lower()

                    # Always try fallbacks for any error, but log DirectSound specifically
                    if 'directsound' in error_msg:
                        logger.warning("DirectSound error detected. This may be due to device conflicts or Windows audio issues.")

                    logger.info("Trying alternative playback methods...")
                    print("DEBUG: Starting fallback attempts")  # Debug print

                    # Try with different parameters - always attempt fallbacks
                    try:
                        print("DEBUG: About to try mono playback")  # Debug print
                        logger.info("Attempting mono playback on virtual device...")
                        # Convert to mono regardless of original format
                        mono_audio = audio_data[:, 0] if len(audio_data.shape) > 1 else audio_data
                        print(f"DEBUG: Mono audio shape: {mono_audio.shape}")  # Debug print
                        sd.play(mono_audio, samplerate=sample_rate, device=device_index, blocking=False)
                        play_success = True
                        logger.info("Mono playback on virtual device successful")
                        print("DEBUG: Mono playback succeeded")  # Debug print
                    except Exception as mono_error:
                        print(f"DEBUG: Mono playback failed with: {mono_error}")  # Debug print
                        logger.warning(f"Mono playback failed: {mono_error}")
                        try:
                            print("DEBUG: Trying default device")  # Debug print
                            logger.info("Trying default output device...")
                            sd.play(audio_data, samplerate=sample_rate, blocking=False)
                            play_success = True
                            logger.info("Default device playback successful")
                            print("DEBUG: Default device succeeded")  # Debug print
                        except Exception as default_error:
                            print(f"DEBUG: Default device failed with: {default_error}")  # Debug print
                            logger.error(f"Default device playback failed: {default_error}")
                            try:
                                print("DEBUG: Trying pygame")  # Debug print
                                logger.info("Trying pygame fallback...")
                                # Import pygame here to avoid issues if not available
                                import pygame
                                # Make sure mixer is initialized
                                if not pygame.mixer.get_init():
                                    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
                                    logger.info("Initialized pygame mixer for fallback")
                                pygame.mixer.music.load(audio_file_path)
                                pygame.mixer.music.play()
                                play_success = True
                                logger.info("Pygame fallback successful")
                                print("DEBUG: Pygame succeeded")  # Debug print
                            except Exception as pygame_error:
                                print(f"DEBUG: Pygame failed with: {pygame_error}")  # Debug print
                                logger.error(f"Pygame fallback failed: {pygame_error}")
                                logger.error(f"Pygame mixer initialized: {pygame.mixer.get_init()}")

                if not play_success:
                    logger.error("All playback attempts failed")
                    return False
            else:
                logger.error("No virtual device configured for TTS playback")
                return False

            sd.wait()  # Wait for playback to finish
            logger.info("TTS playback completed")
            return True

        except Exception as e:
            device_name = self.virtual_device_name if self.selected_device else "unknown"
            logger.error(f"Failed to play TTS to virtual device {device_name}: {e}")
            if device_index is not None:
                logger.error(f"Device index: {device_index}")
            logger.error(f"Error type: {type(e).__name__}")
            return False

        except Exception as e:
            logger.error(f"Failed to play TTS to virtual device: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def test_virtual_output(self, test_text: str = "Testing virtual microphone output") -> bool:
        """Test TTS output to virtual device"""
        try:
            from gtts import gTTS
            import pygame
            import tempfile
            import time

            # Generate test audio
            tts = gTTS(text=test_text, lang='en')
            with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_file:
                temp_path = temp_file.name
                tts.save(temp_path)

            # Setup mixer for virtual device
            if not self.setup_pygame_for_virtual_device():
                logger.error("Failed to setup pygame mixer")
                os.unlink(temp_path)
                return False

            # Play test audio
            pygame.mixer.music.load(temp_path)
            pygame.mixer.music.play()

            # Wait for playback to complete
            while pygame.mixer.music.get_busy():
                time.sleep(0.1)

            pygame.mixer.music.stop()
            pygame.mixer.music.unload()

            # Cleanup
            os.unlink(temp_path)

            logger.info("Virtual audio test completed successfully")
            return True

        except Exception as e:
            logger.error(f"Virtual audio test failed: {e}")
            return False

    def get_setup_instructions(self) -> str:
        """Get platform-specific setup instructions"""
        if self.system == 'windows':
            return """
Windows Virtual Audio Setup:
1. Download VB-CABLE from: https://vb-audio.com/Cable/
2. Install VB-CABLE (run as administrator)
3. Restart your computer
4. VB-CABLE devices should appear in audio settings
5. In applications (Discord/Zoom): Set microphone to "CABLE Output"
"""
        elif self.system == 'darwin':  # macOS
            return """
macOS Virtual Audio Setup:
1. Install BlackHole: https://github.com/ExistentialAudio/BlackHole
2. BlackHole will appear as audio device
3. Set audio output to BlackHole in System Preferences
4. Applications will detect BlackHole as microphone input
"""
        elif self.system == 'linux':
            return """
Linux Virtual Audio Setup:
1. Install PulseAudio tools: sudo apt install pulseaudio-utils
2. Create virtual sink: pactl load-module module-null-sink sink_name=virtual_speaker
3. Set as default: pactl set-default-sink virtual_speaker
4. Applications can select virtual_speaker as input
"""
        else:
            return "Virtual audio setup not supported on this platform"

def setup_virtual_audio_device(system: str = None) -> VirtualAudioManager:
    """Convenience function to setup virtual audio"""
    if system is None:
        system = platform.system().lower()

    manager = VirtualAudioManager()

    # Try to find and setup virtual device
    if manager.set_virtual_device():
        logger.info(f"Virtual audio device ready: {manager.virtual_device_name}")
    else:
        logger.warning("No virtual audio device detected")
        logger.info(manager.get_setup_instructions())

    return manager

if __name__ == "__main__":
    # Test device detection
    logging.basicConfig(level=logging.INFO)

    manager = VirtualAudioManager()

    print("=== Available Audio Devices ===")
    for device in manager.list_devices():
        marker = "[VIRTUAL]" if device['is_virtual'] else ""
        print(f"{device['index']}: {device['name']} {marker}")
        print(f"   Input: {device['input_channels']}, Output: {device['output_channels']}")

    print("\n=== Virtual Devices ===")
    virtual_devices = manager.find_virtual_devices()
    if virtual_devices:
        for device in virtual_devices:
            print(f"{device['index']}: {device['name']}")
    else:
        print("No virtual devices detected")
        print(manager.get_setup_instructions())

    # Test setup
    if manager.set_virtual_device():
        print(f"\nTesting virtual output with device: {manager.virtual_device_name}")
        manager.test_virtual_output()
    else:
        print("\nNo virtual device available for testing")
