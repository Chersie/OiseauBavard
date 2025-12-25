# Microphone Transcription & TTS Agent Project - Checklist Plan

## Project Overview
Build a Python application that:
1. Listens to microphone input
2. Transcribes speech to text using free STT models
3. Reads the transcribed text aloud using free TTS

---

## Phase 1: Environment & Dependencies Setup

### [ ] Install Core Audio Libraries
- [ ] `pip install pyaudio` - For microphone input/output
- [ ] `pip install numpy` - For audio processing
- [ ] `pip install pydub` - For audio file manipulation

### [ ] Choose & Install Speech-to-Text Solution
**RECOMMENDED: OpenAI Whisper (Best Balance)**
- [ ] `pip install openai-whisper` - Free, offline, multilingual, high-accuracy
- [ ] **Why Whisper**: No API key needed, works completely offline, handles accents & noise well, 5 model sizes (tiny to large)
- [ ] Alternative: `pip install SpeechRecognition` - If you want multiple STT backend support

### [ ] Choose & Install Text-to-Speech Solution
**RECOMMENDED: pyttsx3 (Offline) or gTTS (Google Cloud - Free Tier)**

**Option A: pyttsx3 (Offline - No Internet Required)**
- [ ] `pip install pyttsx3` - Lightweight, offline TTS

**Option B: gTTS (Online - Free but requires internet)**
- [ ] `pip install gtts` - Google Text-to-Speech, free tier

**Option C: Coqui TTS (Advanced - Customizable voices)**
- [ ] `pip install TTS` - Open-source, PyTorch-based

---

## Phase 2: Project Structure

### [ ] Create Project Directory
```
speech_agent/
├── main.py                 # Entry point
├── audio_capture.py        # Microphone listening module
├── transcriber.py          # Speech-to-text module
├── text_to_speech.py       # TTS module
├── config.py               # Configuration (model sizes, voice settings)
├── requirements.txt        # Dependencies
└── logs/                   # Log directory
```

### [ ] Create requirements.txt
```
pyaudio==0.2.11
numpy>=1.24.0
pydub>=0.25.1
openai-whisper>=20230314
pyttsx3>=2.90
```

---

## Phase 3: Audio Capture Module (audio_capture.py)

### [ ] Implement Microphone Listener
- [ ] Import PyAudio and create audio stream
- [ ] Set audio parameters (sample rate: 16000Hz, channels: 1 mono, bit depth: 16-bit)
- [ ] Implement `record_audio()` function that:
  - [ ] Captures audio from microphone
  - [ ] Returns audio data as numpy array or WAV file
  - [ ] Add timeout/duration parameter
  - [ ] Handle empty/silent audio gracefully

### [ ] Implement Audio Processing
- [ ] Add silence detection to stop recording automatically
- [ ] Implement audio normalization
- [ ] Add option to save raw audio to WAV file for debugging

### [ ] Error Handling
- [ ] Handle microphone not found errors
- [ ] Handle permission denied errors
- [ ] Log all audio capture events

---

## Phase 4: Speech-to-Text Module (transcriber.py)

### [ ] Implement Whisper Transcription
- [ ] Load Whisper model (start with "base" or "small" for balance)
  - [ ] `tiny` - Smallest, fastest, for CPU-only machines
  - [ ] `base` - Good balance of speed/accuracy
  - [ ] `small` - Better accuracy, slower
  - [ ] Configure based on system specs

- [ ] Create `transcribe_audio()` function that:
  - [ ] Takes audio file/array as input
  - [ ] Returns transcribed text string
  - [ ] Returns confidence/detection metadata if available

- [ ] Add language detection
  - [ ] Auto-detect language from audio
  - [ ] Option to specify language manually
  - [ ] Handle multilingual input

### [ ] Error Handling
- [ ] Handle corrupted audio files
- [ ] Handle no speech detected
- [ ] Return meaningful error messages
- [ ] Log transcription results

---

## Phase 5: Text-to-Speech Module (text_to_speech.py)

### [ ] Implement pyttsx3 TTS (Recommended for offline)
- [ ] Initialize pyttsx3 engine
- [ ] Create `synthesize_speech()` function that:
  - [ ] Takes text string as input
  - [ ] Converts text to speech
  - [ ] Plays audio immediately

- [ ] Add voice customization:
  - [ ] Speed control (0.5x to 2.0x)
  - [ ] Volume control (0.0 to 1.0)
  - [ ] Voice selection (available system voices)
  - [ ] Language support

- [ ] Alternative: Implement gTTS for cloud-based option
  - [ ] Save to temporary MP3 file
  - [ ] Play using platform audio player

### [ ] Audio Playback
- [ ] Implement platform-agnostic playback (Windows/Mac/Linux)
- [ ] Use `pygame.mixer` or `simpleaudio` for playback
- [ ] Add option to save TTS output to file

### [ ] Error Handling
- [ ] Handle empty text input
- [ ] Handle unsupported characters
- [ ] Handle audio playback failures
- [ ] Log TTS operations

---

## Phase 6: Configuration Module (config.py)

### [ ] Create Configuration Variables
```python
# Audio Settings
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_SIZE = 2048
RECORDING_DURATION = 10  # seconds

# Whisper Settings
STT_MODEL = "base"  # tiny, base, small, medium, large
LANGUAGE = None  # Auto-detect, or specify: "en", "ru", etc.

# TTS Settings
TTS_ENGINE = "pyttsx3"  # or "gtts"
TTS_SPEED = 1.0
TTS_VOLUME = 0.9
TTS_VOICE = 0  # Voice index

# Logging
LOG_LEVEL = "INFO"
LOG_FILE = "logs/speech_agent.log"

# Paths
TEMP_AUDIO_DIR = "./temp_audio"
OUTPUT_DIR = "./output"
```

---

## Phase 7: Main Application (main.py)

### [ ] Create Main Entry Point
- [ ] Initialize all modules (audio capture, transcriber, TTS)
- [ ] Create main loop that:
  - [ ] Listens for microphone input
  - [ ] Transcribes speech
  - [ ] Plays back transcribed text

### [ ] Implement CLI Interface
- [ ] Add command-line arguments:
  - [ ] `--duration` - Recording duration in seconds
  - [ ] `--model` - Whisper model size
  - [ ] `--language` - Specify language
  - [ ] `--tts-engine` - pyttsx3 or gtts
  - [ ] `--verbose` - Enable debug logging

### [ ] Workflow
```
1. Start recording from microphone (listen for X seconds)
2. Save audio to temporary file
3. Pass to Whisper for transcription
4. Display transcribed text in console
5. Pass text to TTS engine
6. Play audio aloud
7. Save transcript to log file
8. Repeat or exit based on user input
```

### [ ] Error Handling & Logging
- [ ] Set up logging to both console and file
- [ ] Handle all exceptions gracefully
- [ ] Display user-friendly error messages
- [ ] Log all transcriptions and operations

---

## Phase 8: Testing & Optimization

### [ ] Unit Tests
- [ ] Test audio capture without microphone
- [ ] Test Whisper transcription with sample audio files
- [ ] Test TTS with various text inputs
- [ ] Test configuration loading
- [ ] Test error handling for all modules

### [ ] Integration Tests
- [ ] End-to-end flow: record → transcribe → speak
- [ ] Test with different audio qualities
- [ ] Test with background noise
- [ ] Test with different languages (if multilingual support added)
- [ ] Test with long recordings (>1 hour)

### [ ] Performance Optimization
- [ ] Profile CPU/memory usage
- [ ] Optimize Whisper model size vs accuracy tradeoff
- [ ] Consider GPU acceleration (if available)
- [ ] Implement caching for repeated transcriptions
- [ ] Test latency: mic input → transcription → TTS playback

### [ ] Cross-Platform Testing
- [ ] Test on Windows
- [ ] Test on macOS
- [ ] Test on Linux
- [ ] Verify PyAudio installation compatibility

---

## Phase 9: Advanced Features (Optional)

### [ ] Conversation Mode
- [ ] Keep transcription history
- [ ] Allow multi-turn interactions
- [ ] Build conversation context

### [ ] Multiple Languages
- [ ] Auto-detect language
- [ ] Switch TTS voice based on language
- [ ] Handle code-switching (mixing languages)

### [ ] Audio File Support
- [ ] Accept .mp3, .wav, .m4a files as input
- [ ] Batch process multiple files

### [ ] Real-Time Transcription
- [ ] Stream audio chunks to Whisper
- [ ] Display partial transcriptions
- [ ] Implement punctuation restoration

### [ ] Voice Commands
- [ ] Recognize specific commands (stop, clear, save, etc.)
- [ ] Conditional TTS playback
- [ ] Silent mode option

### [ ] Output Formats
- [ ] Save transcripts as .txt, .json, .csv
- [ ] Save TTS audio as .mp3, .wav
- [ ] Generate conversation reports

---

## Phase 10: Deployment & Documentation

### [ ] Documentation
- [ ] Write README.md with:
  - [ ] Project description
  - [ ] Installation instructions
  - [ ] Usage examples
  - [ ] Configuration guide
  - [ ] Troubleshooting section

- [ ] Create INSTALLATION.md for each OS
- [ ] Add ARCHITECTURE.md explaining module design
- [ ] Create EXAMPLES.md with code snippets

### [ ] Create setup.py
- [ ] Make project installable via pip
- [ ] Specify all dependencies
- [ ] Include entry point for CLI

### [ ] GitHub Setup (Optional)
- [ ] Initialize git repository
- [ ] Create .gitignore
- [ ] Add LICENSE
- [ ] Push to GitHub with documentation

---

## Key Technical Decisions

| Component | Choice | Reason |
|-----------|--------|--------|
| **STT** | OpenAI Whisper | Free, offline, high accuracy, no API key |
| **TTS** | pyttsx3 (primary) / gTTS (alternative) | Offline option available, easy integration |
| **Audio I/O** | PyAudio | Cross-platform, reliable, standard Python audio library |
| **Model Size** | "base" Whisper | Balance between accuracy and speed |
| **Framework** | CLI-based (main.py) | Simple to test with cursor agent |

---

## Common Issues & Solutions

### PyAudio Installation Issues
- **Windows**: Use pre-compiled wheels from PyPI
- **macOS**: May need Homebrew: `brew install portaudio`
- **Linux**: Install PortAudio dev files: `apt-get install portaudio19-dev`

### Whisper Model Download
- First run downloads model (~140MB for "base")
- Store in `~/.cache/whisper/`
- Specify offline mode if needed

### Microphone Permissions
- Linux: May need to add user to audio group
- macOS: Grant microphone permissions in System Preferences
- Windows: Run as administrator if needed

### TTS Voice Not Available
- Check available voices with pyttsx3: `engine.getProperty('voices')`
- Fallback to default voice if specified voice unavailable

---

## Success Criteria

- [ ] Application successfully records from microphone
- [ ] Transcription accuracy > 95% in quiet environments
- [ ] TTS playback is clear and intelligible
- [ ] Application runs on Windows, macOS, and Linux
- [ ] Total latency (record → transcribe → TTS) < 10 seconds
- [ ] Graceful error handling for all edge cases
- [ ] Logging captures all operations
- [ ] Code is documented and maintainable

---

## Execution Order for Cursor Agent

1. **Phase 1**: Install all dependencies
2. **Phase 2**: Create project structure and requirements.txt
3. **Phase 3**: Build audio_capture.py (test with dummy recording first)
4. **Phase 4**: Build transcriber.py (test with sample audio file)
5. **Phase 5**: Build text_to_speech.py (test with simple text)
6. **Phase 6**: Create config.py with all settings
7. **Phase 7**: Build main.py with complete workflow
8. **Phase 8**: Run tests and fix issues
9. **Phase 9**: Add optional advanced features
10. **Phase 10**: Document and deploy

---

## Estimated Development Time
- **Phase 1-2**: 15 minutes (setup)
- **Phase 3-5**: 1-2 hours (core modules)
- **Phase 6-7**: 30 minutes (config & main app)
- **Phase 8**: 1-2 hours (testing)
- **Phases 9-10**: Variable (optional features & docs)

**Total: 4-6 hours for full functional MVP**