# OiseauBavard - Decoupled Speech Agent Architecture

A **3-program decoupled system** for continuous microphone-to-speech processing with minimal CPU usage and robust error handling.

## 🎯 System Overview

This system consists of **3 independent programs** that communicate through timestamped files:

```
┌─────────────────────────┐
│  Program 1: RECORDER    │  Records microphone → saves to raw_audio/
│  (Microphone Listener)  │
└────────────┬────────────┘
             │ timestamped .wav files
             ↓
┌────────────┴────────────┐
│ Program 2: TRANSCRIBER  │  Watches raw_audio/ → transcribes → saves to transcriptions/
│ (Speech-to-Text)        │
└────────────┬────────────┘
             │ timestamped .txt files
             ↓
┌────────────┴────────────┐
│  Program 3: RESPONDER   │  Watches transcriptions/ → speaks to virtual device
│  (TTS & Voice Output)   │
└─────────────────────────┘
```

## ✨ Key Features

- ✅ **Decoupled Architecture** - Programs run independently, no direct communication
- ✅ **Event-Based Processing** - Watchdog monitors file changes (minimal CPU when idle)
- ✅ **State Tracking** - Never processes the same file twice
- ✅ **Timestamped Files** - Sortable, unique filenames with microsecond precision
- ✅ **Virtual Audio Output** - Routes TTS to Discord/Zoom/OBS via VB-CABLE
- ✅ **Automatic Compression** - Archives old files to save disk space
- ✅ **Cross-Platform** - Windows/macOS/Linux support
- ✅ **Graceful Restarts** - Programs resume from where they left off

## 📁 Directory Structure

```
oiseau_bavard/
├── config.py                    # Shared configuration
├── file_namer.py                # Timestamp filename utilities
├── state_tracker.py             # Track processed files
├── compression.py               # Archive old files
│
├── 1_recorder/
│   ├── recorder.py              # Audio capture program
│   └── requirements.txt
│
├── 2_transcriber/
│   ├── transcriber.py           # Speech-to-text program
│   └── requirements.txt
│
├── 3_responder/
│   ├── responder.py             # TTS response program
│   └── requirements.txt
│
├── data/
│   ├── raw_audio/               # Audio files from recorder
│   ├── transcriptions/          # Text files from transcriber
│   ├── archives/                # Compressed old files
│   └── state/                   # Processing state files
│
└── logs/                        # Program logs
```

## 🚀 Quick Start

### 1. Install Dependencies

#### Option A: Windows (Recommended for Audio)
```bash
# Install all requirements
pip install -r requirements.txt
pip install -r 1_recorder/requirements.txt
pip install -r 2_transcriber/requirements.txt
pip install -r 3_responder/requirements.txt
```

#### Option B: WSL/Linux (Better for Whisper)
```bash
# Run the automated installation script
./install_wsl.sh

# Or install manually:
sudo apt update
sudo apt install -y python3-pip ffmpeg
pip3 install -r requirements.txt
pip3 install -r 1_recorder/requirements.txt
pip3 install -r 2_transcriber/requirements.txt
pip3 install -r 3_responder/requirements.txt
```

### 2. Setup Virtual Audio Device

For Windows:
- Install [VB-CABLE](https://vb-audio.com/Cable/)
- Set "CABLE Input" as output device in Discord/Zoom/OBS

For macOS:
- Install [BlackHole](https://github.com/ExistentialAudio/BlackHole)
- Configure audio routing

### 3. Run All Three Programs

#### Windows Commands:
**Terminal 1 - Recorder:**
```bash
cd 1_recorder
python recorder.py
```

**Terminal 2 - Transcriber:**
```bash
cd 2_transcriber
python transcriber.py
```

**Terminal 3 - Responder:**
```bash
cd 3_responder
python responder.py
```

#### WSL Commands:
**Terminal 1 - Recorder:**
```bash
cd 1_recorder
python3 recorder.py
```

**Terminal 2 - Transcriber:**
```bash
cd 2_transcriber
python3 transcriber.py
```

**Terminal 3 - Responder:**
```bash
cd 3_responder
python3 responder.py
```

### 4. Test the System

Speak into your microphone. The system will:
1. Record 5-second audio chunks every 30 seconds
2. Transcribe speech to text using Whisper
3. Speak the transcription through virtual audio device

## ⚙️ Configuration

Edit `config.py` to customize:

```python
# Audio settings
RECORDING_DURATION = 5          # Record 5 seconds per chunk
SAMPLE_RATE = 16000             # 16kHz (Whisper standard)
RECORDING_INTERVAL = 30         # Record every 30 seconds

# Model settings
STT_MODEL = "base"              # Whisper model: tiny/base/small/medium/large
TTS_SPEED = 150                 # Words per minute
TTS_VOLUME = 0.9                # Volume 0.0-1.0

# Virtual audio
USE_VIRTUAL_DEVICE = True       # Route to VB-CABLE/BlackHole

# Compression
ARCHIVE_AFTER_DAYS = 30         # Archive files older than 30 days
DELETE_AFTER_ARCHIVING = False  # Keep/delete originals
```

## 📊 File Naming Convention

All files use ISO timestamps for sorting and tracking:

```
Format: YYYY-MM-DD_HH-MM-SS-NNNNNNN_<operation>.<ext>

Examples:
├── 2025-12-24_19-30-45-1234567_raw.wav           # Audio from recorder
├── 2025-12-24_19-30-45-1234567_transcribed.txt   # Text from transcriber
├── 2025-12-24_19-30-45-1234567_transcribed.json  # Metadata
└── 2025-12-24_19-30-45-1234567_spoken.wav        # TTS output
```

## 🔧 Manual Testing

### Test Recorder Only
```bash
cd 1_recorder
python recorder.py
# Check data/raw_audio/ for .wav files
```

### Test Transcriber Only
```bash
# Create a test audio file first
cd 2_transcriber
python transcriber.py
# Add .wav file to data/raw_audio/, watch for transcription
```

### Test Responder Only
```bash
# Create a test transcription first
cd 3_responder
python responder.py
# Add .txt file to data/transcriptions/, listen for speech
```

## 📈 Performance & Resource Usage

| Program | Idle Memory | Idle CPU | Active CPU | When Active |
|---------|-------------|----------|------------|-------------|
| **Recorder** | 15 MB | <1% | 5-10% | During recording (5s/30s) |
| **Transcriber** | 1.2 GB | <1% | 60-80% | During transcription (1-3s) |
| **Responder** | 300 MB | <1% | 10-20% | During TTS playback (1-3s) |

**Total Idle**: ~1.5 GB RAM, <1% CPU (mostly Whisper model cached)
**Total Active**: 70-100% CPU (only when processing files)

## 🗜️ Compression & Cleanup

Run compression to archive old files:

```bash
python compression.py
```

This creates monthly archives:
```
data/archives/
├── raw_audio_archive_2025-11.tar.gz
├── transcriptions_archive_2025-11.tar.gz
└── [manifest files with file lists]
```

## 🐛 Troubleshooting

### Common Issues

**"No audio device found"**
- Check microphone permissions
- Verify audio device is working in system settings

**"Virtual device not found"**
- Install VB-CABLE (Windows) or BlackHole (macOS)
- Update `USE_VIRTUAL_DEVICE = False` in config.py for testing

**"Whisper model download failed"**
- Check internet connection
- Try smaller model: `STT_MODEL = "tiny"` in config.py

**Programs not responding to files**
- Check file permissions on data/ directories
- Verify Watchdog is installed: `pip install watchdog`

**High CPU usage**
- Check if multiple programs are polling (should use Watchdog)
- Verify sleep intervals in recorder

### Logs

Check program logs in `logs/` directory:
- `recorder.log`
- `transcriber.log`
- `responder.log`

### State Files

Check processing state in `data/state/`:
- `recorder_state.json` - Last recording timestamp
- `transcriber_state.json` - Last processed audio file
- `responder_state.json` - Last spoken transcription

## 🛠️ Development

### Adding New Programs

1. Create new directory: `4_myprogram/`
2. Add requirements.txt
3. Implement your program following the pattern:
   - Watch input directory with Watchdog
   - Process new files
   - Save output with FileNamer.generate()
   - Track state with StateTracker
   - Handle errors gracefully

### Modifying File Formats

Update `file_namer.py` to change naming conventions, but maintain:
- Sortable timestamps
- Unique identifiers
- Operation indicators

## 📚 Architecture Benefits

### Why This Design?

1. **Reliability**: One program crashing doesn't affect others
2. **Scalability**: Add more programs easily (speech analysis, translation, etc.)
3. **Debugging**: File-based communication is easy to inspect
4. **Resource Efficiency**: Event-based watching (not polling)
5. **Persistence**: Files survive program restarts
6. **Testing**: Test each program independently

### Alternative Approaches Considered

- **Direct Function Calls**: Tight coupling, single point of failure
- **Message Queues**: Added complexity, still requires coordination
- **Database**: Overkill for file-based workflow
- **Polling**: High CPU usage, poor responsiveness

## 🤝 Contributing

1. Follow the decoupled architecture pattern
2. Add comprehensive error handling
3. Include logging for debugging
4. Test programs independently
5. Update documentation

## 📄 License

This project is open source. See individual files for license details.

---

**Happy coding! 🎙️→📝→🔊**