#!/usr/bin/env python3
"""
YT-AutoPilot Pro - Audio Generation with Bark TTS
PyTorch 2.5.1 compatible version
"""

import os
import json
import argparse
import numpy as np
import re
from pathlib import Path
from scipy.io import wavfile
import torch

# Check PyTorch version
if torch.__version__.startswith('2.6'):
    print(f"❌ PyTorch version {torch.__version__} is not compatible with Bark")
    print("✅ Please downgrade to PyTorch 2.5.1: pip install torch==2.5.1")
    exit(1)

print(f"✅ PyTorch version: {torch.__version__}")

# Try to import Bark
try:
    from bark import SAMPLE_RATE, generate_audio, preload_models
    from bark.generation import SUPPORTED_LANGS
    BARK_AVAILABLE = True
    print("✅ Bark TSS imported successfully")
except ImportError as e:
    print(f"❌ Bark not installed: {e}")
    print("📦 Installing Bark...")
    os.system('pip install git+https://github.com/suno-ai/bark.git')
    try:
        from bark import SAMPLE_RATE, generate_audio, preload_models
        BARK_AVAILABLE = True
        print("✅ Bark TTS installed and imported")
    except:
        print("❌ Failed to install Bark")
        exit(1)

def preprocess_script_for_bark(script_text):
    """Clean script and extract emotion markers"""
    
    # Remove scene markers
    cleaned = re.sub(r'\[SCENE:.*?\]', '', script_text)
    
    # Parse emotion markers
    segments = []
    current_pos = 0
    
    # Pattern for markers
    marker_pattern = r'\[(PAUSE-\d|EMPHASIS|WHISPER|EXCITED|SERIOUS|QUESTION)\]'
    
    for match in re.finditer(marker_pattern, cleaned):
        # Text before marker
        if match.start() > current_pos:
            text = cleaned[current_pos:match.start()].strip()
            if text:
                segments.append({'text': text, 'emotion': 'normal'})
        
        # Marker
        marker = match.group(1)
        segments.append({'marker': marker})
        current_pos = match.end()
    
    # Remaining text
    if current_pos < len(cleaned):
        text = cleaned[current_pos:].strip()
        if text:
            segments.append({'text': text, 'emotion': 'normal'})
    
    return segments

def generate_silence(duration_seconds, sample_rate=24000):
    """Generate silence"""
    return np.zeros(int(duration_seconds * sample_rate), dtype=np.float32)

def apply_emotion_effect(audio, emotion):
    """Apply emotion effect to audio"""
    if emotion == 'EMPHASIS':
        return np.clip(audio * 1.3, -1, 1)
    elif emotion == 'WHISPER':
        return audio * 0.5
    elif emotion == 'EXCITED':
        return np.clip(audio * 1.2, -1, 1)
    elif emotion == 'SERIOUS':
        return audio * 0.9
    return audio

def generate_with_bark(segments, output_path):
    """Generate audio using Bark TTS with PyTorch 2.5"""
    
    if not BARK_AVAILABLE:
        raise ImportError("Bark not available")
    
    print("🔄 Preloading Bark models (this may take 2-3 minutes)...")
    print("⏳ This happens only once per runner...")
    
    # For PyTorch 2.5, this works without any patches
    preload_models()
    print("✅ Bark models loaded successfully")
    
    audio_pieces = []
    
    for segment in segments:
        if 'marker' in segment:
            marker = segment['marker']
            
            if marker.startswith('PAUSE-'):
                duration = int(marker.split('-')[1])
                silence = generate_silence(duration)
                audio_pieces.append(silence)
                print(f"⏸️ Added {duration}s pause")
                
        elif 'text' in segment:
            text = segment['text']
            emotion = segment.get('emotion', 'normal')
            
            if not text.strip():
                continue
            
            print(f"🔊 Generating: {text[:50]}...")
            
            try:
                # Generate audio with Hindi speaker
                audio_array = generate_audio(
                    text,
                    history_prompt="v2/hi_speaker_0",  # Hindi speaker
                    text_temp=0.7,
                    waveform_temp=0.7,
                    silent=False
                )
                
                # Apply emotion effect
                if emotion != 'normal':
                    audio_array = apply_emotion_effect(audio_array, emotion)
                
                audio_pieces.append(audio_array)
                
            except Exception as e:
                print(f"⚠️ Error generating segment: {e}")
                # Add short silence on error
                audio_pieces.append(generate_silence(0.5))
    
    # Concatenate all pieces
    if audio_pieces:
        final_audio = np.concatenate(audio_pieces)
        
        # Normalize
        max_val = np.max(np.abs(final_audio))
        if max_val > 0:
            final_audio = final_audio / max_val
        
        # Convert to 16-bit PCM
        final_audio = (final_audio * 32767).astype(np.int16)
        
        # Save
        wavfile.write(output_path, SAMPLE_RATE, final_audio)
        
        duration = len(final_audio) / SAMPLE_RATE
        print(f"✅ Audio saved: {output_path} ({duration:.2f}s)")
        
        return duration
    else:
        raise ValueError("No audio generated")

def main():
    parser = argparse.ArgumentParser(description='Generate audio with Bark TTS')
    parser.add_argument('--script-file', required=True, help='Path to script JSON')
    parser.add_argument('--run-id', required=True, help='Run ID')
    parser.add_argument('--output-dir', default='output', help='Output directory')
    
    args = parser.parse_args()
    
    try:
        # Load script
        with open(args.script_file, 'r', encoding='utf-8') as f:
            script_data = json.load(f)
        
        script_text = script_data['script']['full_text']
        
        # Create output directory
        output_dir = Path(args.output_dir)
        output_dir.mkdir(exist_ok=True)
        
        output_path = output_dir / 'audio.wav'
        
        # Preprocess
        segments = preprocess_script_for_bark(script_text)
        
        # Generate audio with Bark
        print("🎧 Bark TTS - Hindi Voice Generation")
        duration = generate_with_bark(segments, str(output_path))
        
        # Output for GitHub Actions
        print(f"::set-output name=duration::{duration}")
        print(f"::set-output name=audio_path::{output_path}")
        
    except Exception as e:
        print(f"❌ Audio generation failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)

if __name__ == '__main__':
    main()