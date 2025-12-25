# Quick Summary & Prompt for Coding Agent

## System Overview (For Your Cursor Agent)

You're building a **3-program decoupled system** where each program:
1. **Runs independently** in separate processes
2. **Communicates via timestamped files** (not direct function calls)
3. **Uses Watchdog for efficient file monitoring** (minimal CPU when idle)
4. **Tracks state** to avoid reprocessing files

---

## The Three Programs

### Program 1: RECORDER
```
Purpose: Record microphone, save timestamped audio files
Input: Microphone
Output: ./data/raw_audio/2025-12-24_19-30-45-1234567_raw.wav
Runs: Every 30 seconds (configurable)
Idle CPU: <1% (sleeps between recordings)
Active CPU: 5-10%
```

### Program 2: TRANSCRIBER  
```
Purpose: Watch for new audio files, transcribe with Whisper
Input: ./data/raw_audio/ (watched with Watchdog)
Output: ./data/transcriptions/2025-12-24_19-30-45-1234567_transcribed.txt
Runs: Continuous (sleeps when no files)
Idle CPU: <1% (Watchdog sleeping)
Active CPU: 60-80% (during transcription)
```

### Program 3: RESPONDER
```
Purpose: Watch for new transcriptions, convert to speech, output to virtual device
Input: ./data/transcriptions/ (watched with Watchdog)
Output: Virtual audio device (VB-CABLE/BlackHole/PulseAudio)
Runs: Continuous (sleeps when no files)
Idle CPU: <1%
Active CPU: 10-20%
```

### Program 4: COMPRESSION (on-demand)
```
Purpose: Archive old audio/transcriptions to save disk space
Runs: On-demand (or via cron weekly/monthly)
Example: tar.gz files older than 30 days grouped by month
```

---

## File Naming System (CRITICAL)

All files use ISO timestamps for:
- **Identification**: Know when file was created
- **Sorting**: Alphabetical sort = chronological sort
- **Deduplication**: Microseconds prevent collisions
- **State Tracking**: Easy to identify "new" files

```
Format: YYYY-MM-DD_HH-MM-SS-NNNNNNN_<operation>.<ext>

Examples:
  2025-12-24_19-30-45-1234567_raw.wav              (Recorder output)
  2025-12-24_19-30-45-1234567_transcribed.txt      (Transcriber output)
  2025-12-24_19-30-45-1234567_transcribed.json     (Metadata)
```

---

## State Tracking (CRITICAL)

Each program maintains a JSON state file showing:
- Last processed filename
- Total files processed
- Last run timestamp

```json
{
  "last_processed_file": "2025-12-24_19-30-45-1234567_raw.wav",
  "total_files_processed": 42,
  "last_run": "2025-12-24T19:31:15.123456"
}
```

This allows:
- **Graceful restart**: Stop/start without reprocessing
- **Tracking progress**: Know how many files processed
- **Avoiding duplicates**: Know which file to resume from

---

## Watchdog (Efficient File Watching)

Instead of polling (checking every second), use **Watchdog** for event-based monitoring:

```python
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

observer = Observer()
observer.schedule(handler, path="./data/raw_audio/", recursive=False)
observer.start()

# Now sleeps efficiently until file appears
# Wakes up only when file created
# CPU <1% idle, responds in <100ms
```

**Benefits**:
- ✅ True event-based (OS-level notifications)
- ✅ CPU sleeps 99% of the time
- ✅ Cross-platform (Windows/macOS/Linux)
- ✅ Fast response (<100ms to new file)

---

## Directory Structure

```
speech_agent/
├── config.py                    # Shared settings
├── file_namer.py                # Timestamp utilities
├── state_tracker.py             # Track processed files
├── compression.py               # Archive old files
│
├── 1_recorder/
│   ├── recorder.py              # Record microphone
│   └── requirements.txt
│
├── 2_transcriber/
│   ├── transcriber.py           # Transcribe audio
│   └── requirements.txt
│
├── 3_responder/
│   ├── responder.py             # Convert to speech
│   └── requirements.txt
│
└── data/
    ├── raw_audio/               # Program 1 → 2
    ├── transcriptions/          # Program 2 → 3
    ├── archives/                # Compression output
    └── state/
        ├── recorder_state.json
        ├── transcriber_state.json
        └── responder_state.json
```

---

## How Watchdog Saves CPU

### Without Watchdog (Bad - polling loop)
```python
while True:
    files = os.listdir("./data/raw_audio/")
    if len(files) > last_count:
        process()
    time.sleep(1)  # CPU BUSY WAITING
    # Uses 5-10% CPU continuously
```

### With Watchdog (Good - event-based)
```python
observer = Observer()
observer.schedule(handler, "./data/raw_audio/")
observer.start()

while True:
    time.sleep(1)  # CPU SLEEPING (not busy)
    # Handler wakes up only on file events
    # Uses <1% CPU
```

**Key difference**: `time.sleep()` actually pauses CPU. Polling = CPU checking. Watchdog = OS tells us.

---

## Checklist for Cursor Agent

### Phase 1: Foundation
- [ ] Create directory structure
- [ ] Create config.py with all settings
- [ ] Create file_namer.py (FileNamer class with generate/parse)
- [ ] Create state_tracker.py (StateTracker class)
- [ ] Create requirements.txt for all three programs

### Phase 2: Program 1 - Recorder
- [ ] Install: sounddevice, soundfile
- [ ] Create Recorder class with record_single()
- [ ] Test: Record 1 file locally
- [ ] Implement continuous loop with interval
- [ ] Verify: Files save with correct timestamp format
- [ ] Test: 2 minute run, verify sleep works

### Phase 3: Program 2 - Transcriber
- [ ] Install: openai-whisper, watchdog
- [ ] Create Transcriber class with transcribe_file()
- [ ] Test: Transcribe dummy audio file
- [ ] Implement state_tracker
- [ ] Implement Watchdog file watcher
- [ ] Test: Add new file to raw_audio/, verify auto-transcription
- [ ] Verify: Transcribed file appears in transcriptions/ folder
- [ ] Test: Restart → only processes new files (state tracking works)

### Phase 4: Program 3 - Responder
- [ ] Install: pyttsx3, pygame, watchdog
- [ ] Create Responder class with speak_text()
- [ ] Setup virtual device (VB-CABLE for Windows)
- [ ] Implement Watchdog file watcher
- [ ] Test: Create dummy transcription, hear it speak
- [ ] Implement state_tracker
- [ ] Add virtual device fallback (default speaker if unavailable)
- [ ] Test: Run all 3 programs together for 2 minutes

### Phase 5: Compression
- [ ] Create compression.py with Compressor class
- [ ] Implement archive_old_files()
- [ ] Test: Manually run compression
- [ ] Verify: tar.gz files created correctly
- [ ] Create manifest files for tracking

### Phase 6: Testing & Docs
- [ ] Write README.md with setup instructions
- [ ] Write ARCHITECTURE.md explaining system
- [ ] Test: 30-minute continuous run
- [ ] Measure: CPU/memory usage (idle vs. active)
- [ ] Create requirements.txt for each program
- [ ] Add error handling tests


---

## Key Technical Decisions

| Decision | Choice | Why |
|----------|--------|-----|
| **IPC Method** | File-based (not sockets/queues) | Simple, persistent, debuggable |
| **File Watching** | Watchdog (not polling) | Efficient, event-based, minimal CPU |
| **Timestamps** | ISO format + microseconds | Sortable, unique, human-readable |
| **State Storage** | JSON files (not database) | Simple, portable, human-readable |
| **TTS Engine** | pyttsx3 (not cloud API) | Offline, free, local device routing |
| **Transcription** | Whisper (not cloud API) | Offline, free, no API keys |
| **Virtual Audio** | VB-CABLE/BlackHole (not manual routing) | Industry standard, works with all apps |

---

## Running All Three Programs

Terminal 1:
```bash
cd 1_recorder && python recorder.py
# Output: Records 5s audio every 30s
```

Terminal 2:
```bash
cd 2_transcriber && python transcriber.py
# Output: Watches raw_audio/, transcribes new files
```

Terminal 3:
```bash
cd 3_responder && python responder.py
# Output: Watches transcriptions/, speaks new ones
```

Terminal 4 (on-demand):
```bash
python compression.py
# Output: Archives files older than 30 days
```

---

## Resource Usage

| Scenario | Memory | CPU |
|----------|--------|-----|
| **All 3 Idle** | 2.0 GB (Whisper model) | <1% |
| **Recorder Recording** | 2.0 GB | 5-10% |
| **Transcriber Transcribing** | 2.1 GB | 60-80% |
| **All 3 Processing** | 2.2 GB | 70-100% |

**Why efficient**:
- Whisper model loaded once (cache)
- Watchdog sleeps, not polling
- Each program sleeps between operations
- Multi-threaded I/O (no blocking)

---

## Common Issues & Fixes

**Issue**: Virtual device not found
- **Fix**: Check device name, fallback to speaker

**Issue**: File reprocessed after restart
- **Fix**: State tracker prevents this

**Issue**: Latency too high
- **Fix**: Use smaller Whisper model ("tiny" instead of "base")

**Issue**: Disk fills up
- **Fix**: Run compression script monthly

**Issue**: One program crashes
- **Fix**: Restart independently, state tracking resumes from last file

---

## Next Steps for Cursor Agent

1. **Start with Phase 1**: Create structure and utility classes
2. **Build Program 1**: Simple recording loop (good foundation)
3. **Add Watchdog to Program 2**: Understand file watching pattern
4. **Replicate pattern to Program 3**: Same Watchdog pattern
5. **Add state tracking**: Verify no reprocessing after restart
6. **Test end-to-end**: All 3 programs running together
7. **Add error handling**: Graceful degradation
8. **Optimize & measure**: CPU/memory profiling

**Key insight**: Once you understand the file-watching pattern in Program 2, Program 3 is nearly identical. Program 1 is even simpler (just save files).

---

## Files You Now Have

1. **speech_agent_checklist.md** - Original checklist with all technical details
2. **virtual_audio_guide.md** - Virtual audio setup for Windows/macOS/Linux
3. **decoupled_architecture.md** - This full architecture (2000+ lines)
4. **quick_summary.md** - This file (quick reference for agent)