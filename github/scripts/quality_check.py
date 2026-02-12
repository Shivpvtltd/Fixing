#!/usr/bin/env python3
"""
YT-AutoPilot Pro - Quality Assurance Gate
Validates video meets all quality standards
"""

import argparse
import subprocess
import json
from pathlib import Path

def run_ffprobe(video_path, query):
    """Run ffprobe command"""
    cmd = f'ffprobe -v error {query} "{video_path}"'
    
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True
        )
        return result.stdout.strip()
    except:
        return None

def check_resolution(video_path, expected_width, expected_height):
    """Check video resolution"""
    width = run_ffprobe(video_path, '-select_streams v:0 -show_entries stream=width -of csv=s=x:p=0')
    height = run_ffprobe(video_path, '-select_streams v:0 -show_entries stream=height -of csv=s=x:p=0')
    
    if not width or not height:
        return False, "Could not detect resolution"
    
    w, h = int(width), int(height)
    
    if w != expected_width or h != expected_height:
        return False, f"Resolution mismatch: {w}x{h} (expected {expected_width}x{expected_height})"
    
    return True, f"Resolution OK: {w}x{h}"

def check_framerate(video_path, expected_fps=30):
    """Check frame rate"""
    fps_str = run_ffprobe(video_path, '-select_streams v:0 -show_entries stream=r_frame_rate -of default=noprint_wrappers=1:nokey=1')
    
    if not fps_str:
        return False, "Could not detect frame rate"
    
    # Parse fraction like "30/1"
    if '/' in fps_str:
        num, den = fps_str.split('/')
        fps = float(num) / float(den)
    else:
        fps = float(fps_str)
    
    if abs(fps - expected_fps) > 1:
        return False, f"Frame rate mismatch: {fps} fps (expected {expected_fps})"
    
    return True, f"Frame rate OK: {fps} fps"

def check_duration(video_path, audio_path=None, tolerance=2):
    """Check video duration matches audio (if provided)"""
    video_duration = float(run_ffprobe(video_path, '-show_entries format=duration -of default=noprint_wrappers=1:nokey=1') or 0)
    
    if audio_path:
        audio_duration = float(run_ffprobe(audio_path, '-show_entries format=duration -of default=noprint_wrappers=1:nokey=1') or 0)
        
        diff = abs(video_duration - audio_duration)
        
        if diff > tolerance:
            return False, f"Duration mismatch: video={video_duration:.2f}s, audio={audio_duration:.2f}s (diff={diff:.2f}s)"
        
        return True, f"Duration OK: {video_duration:.2f}s (diff={diff:.2f}s)"
    
    # Just check video has reasonable duration
    if video_duration < 10:
        return False, f"Video too short: {video_duration:.2f}s"
    
    return True, f"Duration OK: {video_duration:.2f}s"

def check_video_codec(video_path):
    """Check video codec"""
    codec = run_ffprobe(video_path, '-select_streams v:0 -show_entries stream=codec_name -of default=noprint_wrappers=1:nokey=1')
    
    if not codec:
        return False, "Could not detect codec"
    
    if codec not in ['h264', 'libx264']:
        return False, f"Unexpected codec: {codec} (expected h264)"
    
    return True, f"Codec OK: {codec}"

def check_audio_codec(video_path):
    """Check audio codec"""
    codec = run_ffprobe(video_path, '-select_streams a:0 -show_entries stream=codec_name -of default=noprint_wrappers=1:nokey=1')
    
    if not codec:
        return False, "No audio stream found"
    
    if codec not in ['aac', 'mp3']:
        return False, f"Unexpected audio codec: {codec} (expected aac)"
    
    return True, f"Audio codec OK: {codec}"

def check_file_integrity(video_path):
    """Check file is not corrupted"""
    cmd = f'ffmpeg -v error -i "{video_path}" -f null - 2>&1'
    
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.stderr:
            errors = [l for l in result.stderr.split('\n') if l.strip() and 'error' in l.lower()]
            if errors:
                return False, f"File errors detected: {errors[:3]}"
        
        return True, "File integrity OK"
        
    except Exception as e:
        return False, f"Integrity check failed: {e}"

def check_bitrate(video_path, min_bitrate=4000):
    """Check video bitrate"""
    bitrate_str = run_ffprobe(video_path, '-show_entries format=bit_rate -of default=noprint_wrappers=1:nokey=1')
    
    if not bitrate_str:
        return False, "Could not detect bitrate"
    
    bitrate_kbps = int(bitrate_str) / 1000
    
    if bitrate_kbps < min_bitrate:
        return False, f"Bitrate too low: {bitrate_kbps:.0f} kbps (min {min_bitrate})"
    
    return True, f"Bitrate OK: {bitrate_kbps:.0f} kbps"

def run_quality_checks(video_path, video_type='long', audio_path=None):
    """Run all quality checks"""
    
    print(f"🔍 Running quality checks for {video_type} video...")
    
    # Define expected specs
    if video_type == 'long':
        expected_width, expected_height = 1920, 1080
        min_bitrate = 8000
    else:  # short
        expected_width, expected_height = 1080, 1920
        min_bitrate = 4000
    
    checks = [
        ("Resolution", lambda: check_resolution(video_path, expected_width, expected_height)),
        ("Frame Rate", lambda: check_framerate(video_path)),
        ("Duration", lambda: check_duration(video_path, audio_path)),
        ("Video Codec", lambda: check_video_codec(video_path)),
        ("Audio Codec", lambda: check_audio_codec(video_path)),
        ("File Integrity", lambda: check_file_integrity(video_path)),
        ("Bitrate", lambda: check_bitrate(video_path, min_bitrate))
    ]
    
    results = []
    all_passed = True
    
    for check_name, check_func in checks:
        try:
            passed, message = check_func()
            results.append({
                'check': check_name,
                'passed': passed,
                'message': message
            })
            
            status = "✅" if passed else "❌"
            print(f"{status} {check_name}: {message}")
            
            if not passed:
                all_passed = False
                
        except Exception as e:
            results.append({
                'check': check_name,
                'passed': False,
                'message': str(e)
            })
            print(f"❌ {check_name}: Error - {e}")
            all_passed = False
    
    return all_passed, results

def main():
    parser = argparse.ArgumentParser(description='Quality check video')
    parser.add_argument('--video', required=True, help='Path to video file')
    parser.add_argument('--type', required=True, choices=['long', 'short'], help='Video type')
    parser.add_argument('--audio', help='Path to audio file (for duration check)')
    parser.add_argument('--output', help='Output JSON file for results')
    
    args = parser.parse_args()
    
    try:
        passed, results = run_quality_checks(args.video, args.type, args.audio)
        
        # Save results
        if args.output:
            with open(args.output, 'w') as f:
                json.dump({
                    'passed': passed,
                    'video': args.video,
                    'type': args.type,
                    'checks': results
                }, f, indent=2)
        
        if passed:
            print("\n✅ All quality checks passed!")
            exit(0)
        else:
            print("\n❌ Some quality checks failed!")
            exit(1)
        
    except Exception as e:
        print(f"❌ Quality check failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)

if __name__ == '__main__':
    main()