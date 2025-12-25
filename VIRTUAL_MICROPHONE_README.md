# Virtual Microphone Setup Guide

This guide shows you how to route your AI voice responses to a virtual microphone so they can be heard in Discord, Zoom, OBS, and other applications.

## Overview

Your voice processing pipeline now supports routing TTS (Text-to-Speech) output to virtual audio devices. This allows AI-generated responses to appear as microphone input to other applications.

```
Microphone Input → Record → Transcribe → Generate Response → TTS → Virtual Microphone → Discord/Zoom/OBS
```

## Quick Setup

### 1. Install Virtual Audio Device

**Windows (Recommended: VB-CABLE)**
```bash
python setup_virtual_audio.py
```
This will guide you through installing VB-CABLE, the industry-standard virtual audio device for Windows.

**macOS (BlackHole)**
```bash
python setup_virtual_audio.py
```
Installs BlackHole, the recommended virtual audio device for macOS.

**Linux (PulseAudio)**
```bash
python setup_virtual_audio.py
```
Sets up a virtual PulseAudio sink.

### 2. Configure Your Application

**Discord:**
- User Settings → Voice & Video → Microphone
- Select "CABLE Output" (Windows) or "BlackHole" (macOS)

**Zoom:**
- Settings → Audio → Microphone
- Select the virtual device

**OBS:**
- Settings → Audio → Microphone/Auxiliary Audio
- Select the virtual device

### 3. Test Setup

```bash
python test_virtual_microphone.py
```

This will speak test messages through the virtual microphone. If you hear them in your application, the setup is working!

### 4. Run Your Voice Agent

```bash
python 3_responder/responder.py
```

The responder will now output AI responses through the virtual microphone.

## Configuration Options

Edit `config.py` to customize virtual audio behavior:

```python
# Enable virtual device routing
USE_VIRTUAL_DEVICE = True

# Virtual device selection
VIRTUAL_DEVICE_NAME = None      # Auto-detect, or specify name like "CABLE Input"
VIRTUAL_DEVICE_INDEX = None     # Or specify by device index number
AUTO_SELECT_VIRTUAL = True      # Auto-select first virtual device found
```

## Available Commands

- `python virtual_audio.py` - List all audio devices and test virtual setup
- `python setup_virtual_audio.py` - Install/setup virtual audio device
- `python test_virtual_microphone.py` - Test TTS output to virtual microphone
- `python detect_devices.py` - Simple device detection script

## Troubleshooting

### No Virtual Devices Detected

**Windows:**
- Install VB-CABLE from https://vb-audio.com/Cable/
- Run installer as Administrator
- Restart computer

**macOS:**
- Install BlackHole from https://github.com/ExistentialAudio/BlackHole
- Restart computer

**Linux:**
- Run: `pactl load-module module-null-sink sink_name=virtual_speaker`

### Audio Not Appearing in Discord/Zoom

1. Check that the virtual device is selected as microphone
2. Verify the device appears in your system's sound settings
3. Test with `python test_virtual_microphone.py`
4. Check application volume settings

### TTS Not Working

1. Ensure `USE_VIRTUAL_DEVICE = True` in config.py
2. Check that pygame is installed: `pip install pygame`
3. Verify TTS engine is working: gTTS or pyttsx3

### Poor Audio Quality

- Adjust `TTS_SPEED` and `TTS_VOLUME` in config.py
- Try different TTS engines: `"gtts"` vs `"pyttsx3"`
- Check virtual device sample rate compatibility

## Technical Details

The virtual microphone system uses:

- **sounddevice** - For device detection and audio streaming
- **pygame** - For audio playback routing to virtual devices
- **gTTS/pyttsx3** - For text-to-speech generation
- **Platform-specific virtual devices** - VB-CABLE (Windows), BlackHole (macOS), PulseAudio (Linux)

## Real-Time Performance

Typical latency: 2-5 seconds from speech to response
- Speech recording: ~0.5s
- Transcription (Whisper): 1-3s
- TTS generation: 0.5-2s
- Audio playback: ~0.1s

## Advanced Usage

### Custom Device Selection

```python
# Specify exact device name
VIRTUAL_DEVICE_NAME = "CABLE Input (VB-Audio Virtual Cable)"

# Or use device index
VIRTUAL_DEVICE_INDEX = 5
```

### Multiple Virtual Devices

You can have multiple virtual devices for different purposes:
- One for Discord voice chat
- One for OBS streaming
- One for recording

### Low-Latency Mode

For minimal delay, use:
```python
TTS_ENGINE = "pyttsx3"  # Faster than gTTS
TTS_SPEED = 200         # Slightly faster speech
```

## Support

If you encounter issues:

1. Run `python virtual_audio.py` to diagnose device detection
2. Test with `python test_virtual_microphone.py`
3. Check logs in the `logs/` directory
4. Ensure all dependencies are installed: `pip install -r requirements.txt`

The virtual microphone feature makes your AI voice agent compatible with any application that accepts microphone input!
