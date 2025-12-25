# Virtual Audio Output & Real-Time Speech Processing Guide

## Overview: Real-Time Voice Channel Streaming

Yes, you absolutely can run everything in real-time:
1. **Listen** to microphone continuously
2. **Transcribe** speech to text instantly
3. **Send to TTS** in parallel
4. **Output to virtual voice channel** simultaneously

This is perfect for Discord bots, Zoom, OBS, streaming, voice chats, etc.

---

## Part 1: Real-Time Streaming Architecture

### How It Works

```
Microphone Input (continuous stream)
        ↓
Whisper Transcription (real-time chunks)
        ↓
TTS Engine (generates speech)
        ↓
Virtual Audio Device / Physical Speaker
        ↓
Available to other apps (Discord, Zoom, OBS, etc.)
```

### Latency Timeline
- **Microphone → Memory**: ~50ms
- **Transcription (Whisper)**: 1-3 seconds (depends on model size)
- **Text → TTS**: 500ms - 2 seconds
- **Total latency**: 2-5 seconds (acceptable for most use cases)

### Key Libraries for Real-Time Processing

| Library | Purpose | Installation |
|---------|---------|--------------|
| `sounddevice` | Real-time audio streaming | `pip install sounddevice soundfile` |
| `numpy` | Audio chunk processing | `pip install numpy` |
| `threading` | Parallel processing (transcription while recording) | Built-in |
| `queue` | Thread-safe data passing | Built-in |
| `whisper` | Real-time transcription | `pip install openai-whisper` |
| `pyttsx3` | Local TTS | `pip install pyttsx3` |
| `pygame` | Virtual device routing | `pip install pygame` |

---

## Part 2: Virtual Audio Output Devices by OS

### Windows: VB-Audio Virtual Cable

**Why**: Industry standard, free, reliable, works with Discord/Zoom/OBS

#### Installation
1. Download VB-CABLE Virtual Audio Device (free): https://vb-audio.com/Cable/
2. Run installer as administrator
3. Restart your computer
4. Open Sound Settings → verify "CABLE Input" appears as output device

#### Code Integration
```python
from pygame import mixer
import pyttsx3

# Step 1: List all available audio devices
mixer.init()
devices = mixer.get_devices()
for i, device in enumerate(devices):
    print(f"{i}: {device[0]} (channels: {device[1]})")

# Step 2: Initialize mixer with VB-CABLE
cable_device_index = 2  # Replace with your VB-CABLE index
mixer.init(devicename="CABLE Input (VB-Audio Virtual Cable)")

# Step 3: Generate TTS and output to virtual cable
engine = pyttsx3.init()
engine.save_to_file("Hello from virtual channel!", "output.wav")
engine.runAndWait()

# Step 4: Play on virtual device
mixer.music.load("output.wav")
mixer.music.play()

# Now Discord/Zoom/OBS can "hear" this audio from CABLE Input
```

#### Using in Other Apps
- **Discord**: Voice channel → User Settings → Voice & Video → Microphone = "CABLE Output"
- **OBS**: Settings → Audio → Microphone = "CABLE Output"
- **Zoom**: Settings → Audio → Microphone = "CABLE Output"
- **Google Meet**: Browser will ask for microphone → Select "CABLE Output"

---

### macOS: BlackHole or Native Audio Routing

**Option A: BlackHole (Recommended - Free)**
1. Download: https://github.com/ExistentialAudio/BlackHole
2. Install and restart
3. BlackHole will appear as audio output device

**Option B: Using Native SoundDeviceAPI**
```python
import sounddevice as sd
import soundfile as sf

# List all devices
print(sd.query_devices())

# Find your audio output device
# Record and play to specific device
with sd.OutputStream(device=2, channels=2, samplerate=44100) as stream:
    stream.write(audio_data)
```

**Option C: System Audio Routing (Built-in)**
```bash
# Enable audio loopback (macOS)
sudo launchctl load /Library/LaunchDaemons/com.apple.audio.CoreAudio.plist
```

#### Code Example
```python
import pyttsx3
import subprocess

engine = pyttsx3.init()
engine.setProperty('rate', 150)

# On macOS, you can try using avplayer to route to specific output
# Or use BlackHole device if installed

text = "Hello from Python!"
engine.say(text)
engine.runAndWait()
```

---

### Linux: PulseAudio Virtual Sink

**Why**: Linux audio system, powerful routing, free

#### Configuration
```bash
# Create a virtual sink (loopback)
pactl load-module module-loopback latency_msec=1

# List available devices
pactl list short sinks

# Create a null sink (doesn't need physical output)
pactl load-module module-null-sink sink_name=virtual_output
```

#### Python Implementation
```python
import pyttsx3
import os
import pulsectl

# Get PulseAudio context
with pulsectl.Pulsectl() as pulse:
    # List sinks
    for sink in pulse.sink_list():
        print(f"Sink: {sink.name}")
    
    # Set default sink to virtual
    pulse.default_set(pulse.sink_list()[0])

# TTS will now output to virtual sink
engine = pyttsx3.init()
engine.say("Hello from virtual sink!")
engine.runAndWait()
```

---

## Part 3: Real-Time Processing Implementation

### Architecture: Multi-Threaded Real-Time Loop

```python
import threading
import queue
import sounddevice as sd
import numpy as np
import whisper
import pyttsx3
from queue import Queue

# Shared data structures
audio_queue = Queue(maxsize=10)
transcription_queue = Queue(maxsize=10)
tts_queue = Queue(maxsize=10)

# Thread 1: Audio Capture
def audio_capture_thread(duration_seconds=5, sample_rate=16000):
    """Continuously capture audio chunks from microphone"""
    chunk_duration = 1  # Process 1-second chunks
    chunk_samples = int(chunk_duration * sample_rate)
    
    while True:
        try:
            # Record 1-second chunk
            audio_data = sd.rec(chunk_samples, samplerate=sample_rate, channels=1)
            sd.wait()  # Wait for recording to complete
            
            # Add to queue for transcription
            audio_queue.put({
                'data': audio_data.flatten(),
                'timestamp': time.time()
            })
            print(f"[AUDIO] Captured chunk at {time.time()}")
        except Exception as e:
            print(f"[ERROR] Audio capture: {e}")

# Thread 2: Speech-to-Text Transcription
def transcription_thread():
    """Real-time transcription of audio chunks"""
    model = whisper.load_model("base")
    full_transcript = ""
    
    while True:
        try:
            chunk = audio_queue.get(timeout=2)
            audio_data = chunk['data']
            
            # Transcribe chunk
            result = model.transcribe(audio_data, language="en", fp16=False)
            text = result['text'].strip()
            
            if text:  # Only process non-empty transcriptions
                full_transcript += " " + text
                transcription_queue.put({
                    'text': text,
                    'full_transcript': full_transcript,
                    'timestamp': chunk['timestamp']
                })
                print(f"[TRANSCRIBED] {text}")
        
        except queue.Empty:
            continue
        except Exception as e:
            print(f"[ERROR] Transcription: {e}")

# Thread 3: Text-to-Speech Synthesis
def tts_thread(use_virtual_device=True):
    """Real-time TTS output"""
    engine = pyttsx3.init()
    engine.setProperty('rate', 150)
    engine.setProperty('volume', 0.9)
    
    # If using virtual device (Windows example)
    if use_virtual_device:
        try:
            from pygame import mixer
            mixer.init(devicename="CABLE Input (VB-Audio Virtual Cable)")
        except:
            print("[WARNING] Virtual device not available, using default speaker")
    
    while True:
        try:
            transcription = transcription_queue.get(timeout=2)
            text = transcription['text']
            
            # Convert to speech
            engine.save_to_file(text, "tts_output.wav")
            engine.runAndWait()
            
            print(f"[TTS OUTPUT] Spoke: {text}")
            
            # Optional: Play audio
            if use_virtual_device:
                try:
                    mixer.music.load("tts_output.wav")
                    mixer.music.play()
                except:
                    pass
        
        except queue.Empty:
            continue
        except Exception as e:
            print(f"[ERROR] TTS: {e}")

# Main: Start all threads
def main():
    print("Starting real-time speech agent...")
    
    # Create and start threads
    threads = [
        threading.Thread(target=audio_capture_thread, daemon=True),
        threading.Thread(target=transcription_thread, daemon=True),
        threading.Thread(target=tts_thread, args=(True,), daemon=True)  # True = use virtual device
    ]
    
    for t in threads:
        t.start()
    
    # Keep main thread alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[STOP] Shutting down...")

if __name__ == "__main__":
    main()
```

---

## Part 4: Quick Setup for Each OS

### Windows (Easiest)

**5-Minute Setup:**
1. Download & install VB-CABLE: https://vb-audio.com/Cable/
2. Restart computer
3. Run Python script with virtual device routing
4. Open Discord/Zoom → select "CABLE Output" as microphone

**Test Code:**
```python
import pyttsx3
from pygame import mixer

# Initialize
mixer.init(devicename="CABLE Input (VB-Audio Virtual Cable)")
engine = pyttsx3.init()

# Test
engine.say("Testing virtual audio output!")
engine.runAndWait()

# Play
mixer.music.load("tts_output.wav")
mixer.music.play()

print("✓ Audio should appear in Discord/Zoom/OBS now!")
```

### macOS (Medium)

**Setup:**
1. Install BlackHole: https://github.com/ExistentialAudio/BlackHole
2. System Preferences → Sound → Output = BlackHole
3. Run Python script

**Test Code:**
```python
import pyttsx3

engine = pyttsx3.init()
engine.say("Testing BlackHole audio output")
engine.runAndWait()

print("✓ Check System Preferences Audio output setting")
```

### Linux (Advanced)

**Setup:**
```bash
pactl load-module module-null-sink sink_name=virtual_speaker sink_properties=device.description="Virtual Speaker"
pactl load-module module-loopback latency_msec=1
```

**Python:**
```python
import pyttsx3
import os

# Set ALSA device
os.environ['ALSA_CARD'] = 'default'

engine = pyttsx3.init()
engine.say("Testing PulseAudio virtual sink")
engine.runAndWait()
```

---

## Part 5: Troubleshooting Virtual Audio

### Problem: Virtual Device Not Appearing

**Solution:**
```python
from pygame import mixer
mixer.init()

# Print all devices
print(mixer.get_devices())

# Find VB-CABLE/BlackHole in output
# Note the index number and use explicitly
```

### Problem: Audio Plays But Apps Can't Hear It

**Windows:**
- Open Sound Settings → App volume & device preferences
- Set your app's output to "CABLE Input"
- In Discord: Voice Settings → Microphone = "CABLE Output"

**macOS:**
- System Preferences → Sound → Input = "BlackHole"

**Linux:**
```bash
# Check default sink
pactl get-default-sink

# Set default
pactl set-default-sink virtual_speaker
```

### Problem: Latency Too High (>5 seconds)

**Solutions:**
1. Use smaller Whisper model: `model = whisper.load_model("tiny")`
2. Process shorter audio chunks (500ms instead of 1s)
3. Use real-time Whisper streaming (WhisperFlow library)
4. Enable GPU acceleration if available
5. Reduce TTS speed/quality

### Problem: Multiple Audio Outputs Simultaneously

**Scenario**: Output to both speaker AND virtual device

```python
import pyttsx3
from pygame import mixer
import threading

def play_both(text):
    engine = pyttsx3.init()
    
    # Save to file
    engine.save_to_file(text, "output.wav")
    engine.runAndWait()
    
    # Play to speaker (default)
    mixer.init()  # Default device
    mixer.music.load("output.wav")
    mixer.music.play()
    
    # Also play to virtual device
    mixer.init(devicename="CABLE Input")
    mixer.music.load("output.wav")
    mixer.music.play()
```

---

## Part 6: Integration with Video Conferencing

### Discord Bot Example
```python
import discord
import pyttsx3
from discord.ext import commands

bot = commands.Bot()

@bot.command()
async def speak(ctx, *, text):
    """Text-to-speech in Discord voice channel"""
    engine = pyttsx3.init()
    engine.save_to_file(text, "discord_output.wav")
    engine.runAndWait()
    
    # Your bot would use discord.py audio sink
    # to capture and play audio in voice channels
    await ctx.send(f"Spoke: {text}")
```

### OBS Integration
1. Install VB-CABLE
2. OBS → Settings → Audio
3. Set Desktop Audio Device = "CABLE Output"
4. Set Mic/Auxiliary Audio = "CABLE Input"
5. Run Python transcription script
6. Audio will appear in OBS stream

### Zoom Integration
1. Install VB-CABLE
2. Zoom → Settings → Audio
3. Microphone = "CABLE Output"
4. Speaker = CABLE Input (or default)
5. Python script outputs to CABLE

---

## Part 7: Advanced: Low-Latency Real-Time Streaming

### Option 1: WhisperFlow (Streaming Whisper)
```bash
pip install whisperflow
```

Provides true streaming transcription with partial results:
- Lower latency than batch Whisper
- Refines transcription as context arrives
- Perfect for real-time applications

### Option 2: Streaming Architecture with Overlapping Chunks
```python
# Instead of waiting for full chunks, process overlapping windows
# E.g., process chunks with 50% overlap

import numpy as np
from collections import deque

audio_buffer = deque(maxlen=32000)  # 2-second buffer at 16kHz

while listening:
    # Record 0.5s chunk
    chunk = record_audio(0.5)
    audio_buffer.extend(chunk)
    
    # Transcribe last 2 seconds (overlapping window)
    if len(audio_buffer) >= 16000:
        audio_array = np.array(list(audio_buffer))
        transcribe(audio_array)
```

### Option 3: Parallel Processing (Recommended)
```python
from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor(max_workers=3)

# Submit transcription in background
future = executor.submit(whisper_model.transcribe, audio_chunk)

# Continue recording while transcription happens
while True:
    # These run in parallel
    new_audio = record_audio(0.1)  # Recording
    if future.done():
        result = future.result()
        process_transcription(result)
        future = executor.submit(whisper_model.transcribe, next_audio)
```

---

## Part 8: Updated Checklist Items for real-time

Add these to Phase 5 (text_to_speech.py) in main checklist:

### [ ] Real-Time Virtual Audio Implementation
- [ ] Detect available audio devices at startup
- [ ] Support Windows (VB-CABLE), macOS (BlackHole), Linux (PulseAudio)
- [ ] Allow user to select output device via CLI argument
- [ ] Route TTS output to selected device
- [ ] Log device selection status
- [ ] Gracefully fallback if virtual device unavailable

### [ ] Multi-Threading for Real-Time Processing
- [ ] Implement audio capture thread
- [ ] Implement transcription thread
- [ ] Implement TTS output thread
- [ ] Use queue.Queue for thread-safe communication
- [ ] Handle thread exceptions gracefully
- [ ] Implement proper thread cleanup on exit

### [ ] Real-Time Performance Optimization
- [ ] Measure latency (record → transcribe → output)
- [ ] Optimize chunk size for speed vs accuracy
- [ ] Profile CPU usage during concurrent operations
- [ ] Test with different Whisper model sizes
- [ ] Implement buffer management for smooth audio
- [ ] Monitor memory usage over extended runs

---

## Summary: What You Can Do

✅ **Record microphone continuously in real-time**
✅ **Transcribe speech instantly with Whisper**
✅ **Convert transcribed text to speech with pyttsx3/gTTS**
✅ **Output to virtual audio device** (Discord, Zoom, OBS can hear it)
✅ **All happening in parallel** (minimal latency)
✅ **Completely free** (no API keys required)
✅ **Cross-platform** (Windows, macOS, Linux)

**Typical workflow:**
1. User speaks into microphone
2. Within 1-3 seconds: Transcribed to text
3. Within 2-3 seconds: Converted back to speech
4. Output available in Discord/Zoom/OBS
5. Other users hear the synthesized voice in real-time