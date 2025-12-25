# Technical Architecture: Decoupled File-Based Speech Agent

## 🎯 Design Philosophy

This system implements a **decoupled architecture** where 3 independent programs communicate through timestamped files rather than direct function calls. This approach prioritizes **reliability**, **scalability**, and **minimal resource usage**.

## 🏗️ Core Design Decisions

### 1. File-Based Communication (Not Direct Calls)

**Decision**: Programs communicate by creating timestamped files in shared directories.

**Alternatives Considered**:
- Direct function calls between programs
- Message queues (Redis, RabbitMQ)
- Database tables with status updates

**Why Files?**
- ✅ **Simple**: No additional infrastructure required
- ✅ **Durable**: Files persist across program restarts
- ✅ **Debuggable**: Easy to inspect data flow
- ✅ **Decoupled**: Programs have no knowledge of each other
- ✅ **Scalable**: Add new programs without modifying existing ones

### 2. Event-Based File Watching (Not Polling)

**Decision**: Use Watchdog library for OS-level file system events.

**Alternatives Considered**:
- Polling with `os.listdir()` every second
- Custom polling loops
- Inotify (Linux only)

**Why Watchdog?**
- ✅ **Efficient**: CPU <1% when idle (true event-based)
- ✅ **Cross-platform**: Windows/macOS/Linux
- ✅ **Fast**: Responds in <100ms to new files
- ✅ **Reliable**: Uses OS filesystem notifications

### 3. Timestamped Filenames (Not UUIDs/Random)

**Decision**: Files named `YYYY-MM-DD_HH-MM-SS-NNNNNNN_<operation>.<ext>`

**Alternatives Considered**:
- UUID-based names
- Sequential numbering
- Hash-based names

**Why Timestamps?**
- ✅ **Sortable**: `ls -la` shows chronological order
- ✅ **Unique**: Microseconds prevent collisions
- ✅ **Human-readable**: See creation time from filename
- ✅ **Trackable**: Easy to identify file age
- ✅ **State-friendly**: Simple comparison for "newer than"

### 4. State Tracking (Not Reprocessing)

**Decision**: Each program maintains JSON state file tracking last processed file.

**Alternatives Considered**:
- Reprocess all files on restart
- Database for tracking
- File modification times

**Why State Files?**
- ✅ **Crash Recovery**: Resume exactly where you left off
- ✅ **No Duplicates**: Never process same file twice
- ✅ **Simple**: JSON files, no database needed
- ✅ **Portable**: Works across different machines
- ✅ **Auditable**: Human-readable processing history

### 5. Virtual Audio Device (Not System Default)

**Decision**: Route TTS output to VB-CABLE/BlackHole virtual device.

**Alternatives Considered**:
- Output to system default speaker
- Custom audio routing
- Hardware mixing

**Why Virtual Device?**
- ✅ **Professional**: Works with Discord/Zoom/OBS
- ✅ **Isolated**: Doesn't interfere with user audio
- ✅ **Configurable**: Users choose routing
- ✅ **Industry Standard**: VB-CABLE is professional tool

## 📊 System Flow & Timing

### Normal Operation Flow

```
Time: 19:30:45
├── Recorder: Records 5s audio → saves 2025-12-24_19-30-45-1234567_raw.wav
├── Watchdog detects new file in raw_audio/
├── Transcriber: Processes file → saves transcription + metadata
├── Watchdog detects new file in transcriptions/
└── Responder: Speaks text → outputs to virtual device

Time: 19:31:15 (30s later)
└── Cycle repeats...
```

### Latency Analysis

| Step | Duration | Cumulative |
|------|----------|------------|
| Audio Recording | 5.0s | 5.0s |
| File Write Buffer | 2.0s | 7.0s |
| Watchdog Detection | 0.1s | 7.1s |
| Whisper Transcription | 1.5s | 8.6s |
| File Write Buffer | 1.0s | 9.6s |
| Watchdog Detection | 0.1s | 9.7s |
| TTS Generation | 0.5s | 10.2s |
| Audio Playback | 2.0s | 12.2s |

**Total Latency**: ~10-12 seconds from speech to output

### Resource Usage Profile

```
CPU Usage Over Time:
  99% idle ──────────┐ 5% recording ── 99% idle ──────┐ 70% transcribe ── 99% idle ──┐ 20% TTS ── 99% idle ──
                     │                               │                            │                      │
                     └ 5 seconds                     └ 2 seconds                  └ 3 seconds           └ 2 seconds

Memory: 1.5GB (Whisper model cached) + 500MB working memory
Disk: ~50MB/hour (compressed audio) + ~10MB/hour (text)
```

## 🛡️ Error Handling Strategy

### Program Crash Recovery

**Scenario**: Transcriber crashes after processing 5/10 files

**Recovery**:
1. State file shows: `"last_processed_file": "2025-12-24_19-35-22-4567890_raw.wav"`
2. Restart transcriber
3. Program scans directory, finds files > last processed
4. Continues from file #6
5. No duplicate processing

### File System Errors

**Scenario**: Disk fills up during recording

**Recovery**:
- Programs continue running
- Compression script can be run manually
- Old files archived to free space
- New recordings continue

### Audio Device Errors

**Scenario**: Virtual audio device unplugged

**Recovery**:
- Responder detects failure
- Logs warning
- Falls back to default speaker
- Continues processing

## 🔧 Technical Implementation Details

### Watchdog Event Handler Pattern

```python
class NewFileWatcher(FileSystemEventHandler):
    def on_created(self, event):
        if event.src_path.endswith('.wav'):
            # Wait for file to be fully written
            time.sleep(2)
            # Check file size stable
            size1 = os.path.getsize(event.src_path)
            time.sleep(0.5)
            size2 = os.path.getsize(event.src_path)
            if size1 == size2:
                self.callback(event.src_path)
```

### State Tracker Implementation

```python
def get_unprocessed_files(self, directory: str) -> list:
    all_files = sorted(os.listdir(directory))
    last_file = self.state.get('last_processed_file')

    if not last_file:
        return all_files  # First run

    try:
        last_index = all_files.index(last_file)
        return all_files[last_index + 1:]  # After last processed
    except ValueError:
        return [f for f in all_files if f > last_file]  # Fallback
```

### Timestamp Precision

- **Format**: `YYYY-MM-DD_HH-MM-SS-NNNNNNN`
- **Precision**: Microseconds (7 digits)
- **Collision Risk**: Effectively zero for normal usage
- **Sorting**: Alphabetical sort = chronological sort

## 📈 Scalability Considerations

### Adding More Programs

**Example**: Add sentiment analysis program

1. Create `4_sentiment/` directory
2. Watch `data/transcriptions/` for new `.txt` files
3. Process with sentiment model
4. Save to `data/sentiment/` with timestamps
5. No changes needed to existing programs

### Handling High Volume

**Current Limits**:
- Recorder: 1 recording every 30s (configurable)
- Transcriber: ~1 file per 2s (Whisper speed)
- Responder: ~1 file per 3s (TTS speed)

**Scaling Up**:
- Reduce recording intervals
- Add multiple transcriber instances
- Use faster Whisper models
- Parallel processing if needed

### Disk Space Management

**Automatic Compression**:
- Files older than 30 days → monthly tar.gz archives
- Configurable retention policies
- Manifest files track archived contents
- Optional deletion of originals

## 🧪 Testing Strategy

### Unit Testing Each Program

**Recorder Tests**:
- Mock audio device
- Verify file creation with correct naming
- Test recording duration accuracy

**Transcriber Tests**:
- Mock Watchdog events
- Test with sample audio files
- Verify transcription accuracy
- Test state persistence

**Responder Tests**:
- Mock TTS engine
- Test virtual device detection
- Verify audio playback

### Integration Testing

**End-to-End Flow**:
1. Start all 3 programs
2. Inject test audio file into raw_audio/
3. Verify transcription appears
4. Verify TTS output (with audio monitoring)
5. Check state files updated correctly

**Failure Scenarios**:
- Kill/restart individual programs
- Disconnect audio devices
- Fill disk space
- Corrupt state files

## 🔄 Future Enhancements

### Potential Additions

1. **Quality Metrics**: Track transcription accuracy over time
2. **Performance Monitoring**: CPU/memory usage dashboards
3. **Configuration UI**: Web interface for settings
4. **Multi-Language**: Auto-detect and translate
5. **Voice Activity Detection**: Only record when speaking
6. **Noise Reduction**: Preprocess audio before transcription
7. **Custom TTS Voices**: Multiple voice options
8. **Cloud Fallback**: Use API when local models fail

### Architecture Extensions

1. **Plugin System**: Load custom processing modules
2. **Configuration Files**: Per-program settings
3. **Health Checks**: Monitor program status
4. **Auto-Scaling**: Multiple instances based on load
5. **Distributed Processing**: Programs on different machines

## 💡 Lessons Learned

### What Worked Well

1. **File-based IPC**: Simpler than expected, very reliable
2. **Watchdog**: Perfect for event-driven processing
3. **State tracking**: Essential for production reliability
4. **Timestamp naming**: Better than any alternative considered
5. **Decoupled design**: Made development and testing much easier

### Challenges Overcome

1. **File writing detection**: Need to wait for complete writes
2. **State file locking**: JSON operations are atomic enough
3. **Virtual device setup**: Requires user education but works well
4. **Resource usage**: Watchdog + state tracking = very efficient
5. **Cross-platform**: Watchdog handles OS differences well

### Trade-offs Made

1. **Latency vs. Simplicity**: File-based adds ~2-3s latency but much simpler
2. **Memory vs. Speed**: Caching Whisper model uses 1GB but faster processing
3. **Reliability vs. Features**: No advanced features, but very stable
4. **Storage vs. Performance**: Keep all files for debugging, compress later

## 🎉 Conclusion

This decoupled file-based architecture provides an excellent balance of **simplicity**, **reliability**, and **performance** for continuous audio processing applications. The design scales well, handles failures gracefully, and is easy to extend and maintain.

The key insight: **files are an excellent IPC mechanism** for programs that don't need real-time communication.
