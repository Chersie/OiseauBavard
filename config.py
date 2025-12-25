"""
Shared configuration for all three programs
"""

# Audio Settings
RECORDING_DURATION = 7          # Record 7 seconds per chunk
SAMPLE_RATE = 44100             # 44.1kHz (Voicemeeter device default)
CHANNELS = 8                    # 8 channels (Voicemeeter Point 6 max)

# Whisper Settings
STT_MODEL = "small"              # tiny, base, small, medium, large
STT_LANGUAGE = "ru"             # or None for auto-detect

# TTS Settings
TTS_SPEED = 300                 # Words per minute
TTS_VOLUME = 0.5                # 0.0 to 1.0
TTS_ENGINE = "gtts"             # or "pyttsx3"
USE_VIRTUAL_DEVICE = True       # Enable TTS playback to local speakers

# Recording Device Settings
RECORDING_DEVICE_NAME = None  # Device to record from (VoiceMeeter output)
RECORDING_DEVICE_INDEX = 90    # Device index (Out Point 6)

# Virtual Audio Device Settings
VIRTUAL_DEVICE_NAME = "CABLE Output (VB-Audio Virtual Cable)"  # Play TTS to virtual cable Output
VIRTUAL_DEVICE_INDEX = None     # Device index (alternative to name)
AUTO_SELECT_VIRTUAL = False     # Use specified device name instead of auto-select

# Paths
RAW_AUDIO_DIR = "./data/raw_audio"
TRANSCRIPTION_DIR = "./data/transcriptions"
ARCHIVE_DIR = "./data/archives"
STATE_DIR = "./data/state"
LOG_DIR = "./logs"

# Recorder Loop
RECORDING_INTERVAL = 0       # Record every 10 seconds (after 7s recording)

# Compression
ARCHIVE_AFTER_DAYS = 1         # Archive files older than 30 days
DELETE_AFTER_ARCHIVING = False  # Keep or delete originals

# Logging
LOG_LEVEL = "INFO"
LOG_FORMAT = "[%(asctime)s] %(levelname)-8s %(name)-15s %(message)s"