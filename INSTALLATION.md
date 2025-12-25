# Installation Guide

## Windows Installation

### Prerequisites
- Python 3.8 or higher
- Microphone access
- Administrator privileges (for microphone permissions)

### Step-by-Step Installation

1. **Download Python**
   - Go to https://python.org/downloads/
   - Download Python 3.11+ for Windows
   - Run installer and check "Add Python to PATH"

2. **Install Dependencies**
   ```cmd
   pip install -r requirements.txt
   ```

3. **Grant Microphone Permissions**
   - Go to Settings > Privacy & Security > Microphone
   - Allow microphone access for Python applications

4. **Test Installation**
   ```cmd
   python main.py --once --duration 3 --verbose
   ```

### Troubleshooting Windows Issues

**PyAudio Installation Fails**
- The app automatically uses sounddevice as fallback
- No action needed

**Permission Denied**
- Run Command Prompt as Administrator
- Or run: `python main.py` as administrator

## macOS Installation

### Prerequisites
- macOS 10.12 or higher
- Xcode Command Line Tools
- Microphone access

### Step-by-Step Installation

1. **Install Xcode Command Line Tools**
   ```bash
   xcode-select --install
   ```

2. **Install Python** (if not already installed)
   ```bash
   brew install python
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Grant Microphone Permissions**
   - Go to System Preferences > Security & Privacy > Microphone
   - Allow microphone access for Terminal/Python

5. **Test Installation**
   ```bash
   python main.py --once --duration 3 --verbose
   ```

## Linux Installation

### Prerequisites
- Ubuntu/Debian or similar distribution
- Python 3.8+
- Audio development libraries

### Ubuntu/Debian Installation

1. **Install System Dependencies**
   ```bash
   sudo apt update
   sudo apt install python3 python3-pip portaudio19-dev
   ```

2. **Install Python Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Add User to Audio Group** (if needed)
   ```bash
   sudo usermod -a -G audio $USER
   ```
   Log out and back in for changes to take effect.

4. **Test Installation**
   ```bash
   python main.py --once --duration 3 --verbose
   ```

### Arch Linux Installation

```bash
sudo pacman -S python python-pip portaudio
pip install -r requirements.txt
```

## Docker Installation (Cross-Platform)

### Build Docker Image
```bash
docker build -t speech-agent .
```

### Run Container
```bash
# Linux/Mac
docker run --device /dev/snd -it speech-agent

# Windows (may require additional audio device mapping)
docker run -it speech-agent
```

## Virtual Environment (Recommended)

### Create Virtual Environment
```bash
python -m venv speech_env
```

### Activate Environment
```bash
# Windows
speech_env\Scripts\activate

# macOS/Linux
source speech_env/bin/activate
```

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run Application
```bash
python main.py --once --duration 3
```

## Verifying Installation

Run the test command and look for:
- "Found X input device(s)" - Audio devices detected
- "Whisper model loaded successfully" - STT ready
- "TTS playback completed" - Speech synthesis works
- "Speech synthesis completed successfully" - Full pipeline working

## Common Installation Issues

### "No module named 'whisper'"
```bash
pip install openai-whisper
```

### "No module named 'pyttsx3'"
```bash
pip install pyttsx3
```

### Audio Device Not Found
- Check microphone is plugged in and enabled
- Try different USB port
- Restart computer
- Check OS audio settings

### PortAudio Library Not Found (Linux)
```bash
sudo apt install portaudio19-dev
pip uninstall pyaudio
pip install pyaudio
```

### Permission Issues
- Windows: Run as Administrator
- macOS: Grant microphone permissions in System Preferences
- Linux: Add user to audio group or run with sudo
