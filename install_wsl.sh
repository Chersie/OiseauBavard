#!/bin/bash

# WSL Installation Script for OiseauBavard
# This script installs all required dependencies for the decoupled speech agent

echo "🚀 Installing OiseauBavard dependencies for WSL..."

# Update package list
echo "📦 Updating package list..."
sudo apt update

# Install system dependencies
echo "🔧 Installing system dependencies..."
sudo apt install -y python3 python3-pip python3-dev ffmpeg git build-essential

# Install Python packages for shared components
echo "🐍 Installing shared Python packages..."
pip3 install -r requirements.txt

# Install Python packages for recorder
echo "🎤 Installing recorder dependencies..."
pip3 install -r 1_recorder/requirements.txt

# Install Python packages for transcriber
echo "🗣️ Installing transcriber dependencies..."
pip3 install -r 2_transcriber/requirements.txt

# Install Python packages for responder
echo "🔊 Installing responder dependencies..."
pip3 install -r 3_responder/requirements.txt

# Verify installations
echo "✅ Verifying installations..."
python3 -c "import whisper; print('Whisper:', whisper.__version__)"
python3 -c "import torch; print('PyTorch:', torch.__version__)"
python3 -c "import sounddevice; print('Sounddevice: OK')"
python3 -c "import pyttsx3; print('pyttsx3: OK')"

echo "🎉 Installation complete!"
echo ""
echo "To run the system:"
echo "1. Start recorder: python3 1_recorder/recorder.py &"
echo "2. Start transcriber: python3 2_transcriber/transcriber.py &"
echo "3. Start responder: python3 3_responder/responder.py &"
