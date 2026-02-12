#!/usr/bin/env python3
"""
YT-AutoPilot Pro - Video Editing Engine with FFmpeg
Assembles final videos with captions and effects
"""

import os
import json
import argparse
import subprocess
from pathlib import Path
import tempfile
import shutil

def run_ffmpeg_command(cmd, description="FFmpeg operation"):
    """Run FFmpeg command with error handling"""
    print(f"🎬 {description}...")
    
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print(f"❌ FFmpeg error: {result.stderr}")
            return False
        
        print(f"✅ {description} complete")
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def get_video_duration(video_path):
    """Get video duration using ffprobe"""
    cmd = f'ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "{video_path}"'
    
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        return float(result.stdout.strip())
    except:
        return 0

def create_concat_file(clips_dir, output_file, target_duration):
    """Create concat file for FFmpeg"""
    
    clips = sorted(Path(clips_dir).glob('clip_*.mp4'))
    
    if not clips:
        raise ValueError("No clips found")
    
    current_duration = 0
    selected_clips = []
    
    for clip in clips:
        if current_duration >= target_duration:
            break
        
        duration = get_video_duration(str(clip))
        selected_clips.append((clip, duration))
        current_duration += duration
    
    # Write concat file
    with open(output_file, 'w') as f:
        for clip, duration in selected_clips:
            # Escape single quotes
            clip_path = str(clip).replace("'", "'\\''")
            f.write(f"file '{clip_path}'\n")
            f.write(f"duration {duration}\n")
    
    return selected_clips, current_duration

def edit_long_video(script_file, audio_file, clips_dir, run_id, output_dir):
    """Edit long-form video (1920x1080)"""
    
    print("🎥 Editing long video (1920x1080)...")
    
    output_path = Path(output_dir) / 'long_video.mp4'
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Get audio duration
    audio_duration = get_video_duration(audio_file)
    print(f"⏱️ Audio duration: {audio_duration:.2f}s")
    
    # Create concat file
    concat_file = tempfile.mktemp(suffix='.txt')
    clips, total_clip_duration = create_concat_file(clips_dir, concat_file, audio_duration)
    
    print(f"📹 Selected {len(clips)} clips ({total_clip_duration:.2f}s)")
    
    # Step 1: Concatenate clips
    temp_concat = tempfile.mktemp(suffix='.mp4')
    
    concat_cmd = f"""ffmpeg -y -f concat -safe 0 -i "{concat_file}" \
        -vf "format=yuv420p" \
        -c copy "{temp_concat}" """
    
    if not run_ffmpeg_command(concat_cmd, "Concatenating clips"):
        return False
    
    # Step 2: Speed adjustment to match audio
    concat_duration = get_video_duration(temp_concat)
    speed_factor = concat_duration / audio_duration
    
    temp_timed = tempfile.mktemp(suffix='.mp4')
    
    speed_cmd = f"""ffmpeg -y -i "{temp_concat}" \
        -filter:v "setpts={speed_factor}*PTS" \
        -an "{temp_timed}" """
    
    if not run_ffmpeg_command(speed_cmd, "Adjusting speed"):
        return False
    
    # Step 3: Add audio
    temp_with_audio = tempfile.mktemp(suffix='.mp4')
    
    audio_cmd = f"""ffmpeg -y -i "{temp_timed}" -i "{audio_file}" \
        -c:v copy -c:a aac -b:a 192k -shortest "{temp_with_audio}" """
    
    if not run_ffmpeg_command(audio_cmd, "Adding audio"):
        return False
    
    # Step 4: Generate captions
    captions_file = generate_captions(script_file, audio_file)
    
    # Step 5: Burn captions
    if captions_file and Path(captions_file).exists():
        final_cmd = f"""ffmpeg -y -i "{temp_with_audio}" \
            -vf "ass={captions_file},scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2" \
            -c:v libx264 -preset medium -crf 23 -r 30 \
            -pix_fmt yuv420p -movflags +faststart \
            -c:a copy "{output_path}" """
    else:
        final_cmd = f"""ffmpeg -y -i "{temp_with_audio}" \
            -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2" \
            -c:v libx264 -preset medium -crf 23 -r 30 \
            -pix_fmt yuv420p -movflags +faststart \
            -c:a copy "{output_path}" """
    
    if not run_ffmpeg_command(final_cmd, "Final encoding"):
        return False
    
    # Cleanup
    for temp in [temp_concat, temp_timed, temp_with_audio, concat_file]:
        try:
            Path(temp).unlink()
        except:
            pass
    
    print(f"✅ Long video saved: {output_path}")
    return True

def edit_short_video(script_file, audio_file, clips_dir, run_id, output_dir):
    """Edit short-form video (1080x1920)"""
    
    print("📱 Editing short video (1080x1920)...")
    
    output_path = Path(output_dir) / 'short_video.mp4'
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Get short script audio or extract from main
    short_audio = extract_short_audio(script_file, audio_file)
    
    if not short_audio:
        print("⚠️ Using main audio for short")
        short_audio = audio_file
    
    audio_duration = get_video_duration(short_audio)
    print(f"⏱️ Short audio duration: {audio_duration:.2f}s")
    
    # Create concat file
    concat_file = tempfile.mktemp(suffix='.txt')
    clips, _ = create_concat_file(clips_dir, concat_file, audio_duration)
    
    # Step 1: Concatenate and convert to vertical
    temp_concat = tempfile.mktemp(suffix='.mp4')
    
    concat_cmd = f"""ffmpeg -y -f concat -safe 0 -i "{concat_file}" \
        -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p" \
        -c:v libx264 -preset fast -crf 23 -r 30 "{temp_concat}" """
    
    if not run_ffmpeg_command(concat_cmd, "Concatenating for short"):
        return False
    
    # Step 2: Add zoom effect and audio
    final_cmd = f"""ffmpeg -y -i "{temp_concat}" -i "{short_audio}" \
        -filter_complex "
            [0:v]zoompan=z='min(zoom+0.0015,1.3)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'[v];
            [v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2[final]
        " \
        -map "[final]" -map 1:a \
        -c:v libx264 -preset fast -crf 23 -r 30 \
        -pix_fmt yuv420p -movflags +faststart \
        -c:a aac -b:a 192k -shortest "{output_path}" """
    
    if not run_ffmpeg_command(final_cmd, "Final short encoding"):
        return False
    
    # Cleanup
    for temp in [temp_concat, concat_file]:
        try:
            Path(temp).unlink()
        except:
            pass
    
    print(f"✅ Short video saved: {output_path}")
    return True

def extract_short_audio(script_file, audio_file):
    """Extract or generate short version audio"""
    
    try:
        with open(script_file, 'r') as f:
            script_data = json.load(f)
        
        short_script = script_data.get('short_version', {}).get('full_script', '')
        
        if not short_script:
            return None
        
        # For now, just extract first 45 seconds of main audio
        output = tempfile.mktemp(suffix='.wav')
        
        cmd = f'ffmpeg -y -i "{audio_file}" -t 45 -c copy "{output}"'
        
        if run_ffmpeg_command(cmd, "Extracting short audio"):
            return output
        
    except Exception as e:
        print(f"⚠️ Short audio extraction failed: {e}")
    
    return None

def generate_captions(script_file, audio_file):
    """Generate ASS captions from script"""
    
    try:
        with open(script_file, 'r') as f:
            script_data = json.load(f)
        
        script_text = script_data.get('script', {}).get('full_text', '')
        
        # Clean text (remove markers)
        import re
        clean_text = re.sub(r'\[.*?\]', '', script_text)
        
        # Split into lines (simple approach)
        lines = [l.strip() for l in clean_text.split('.') if l.strip()]
        
        # Create ASS file
        ass_file = tempfile.mktemp(suffix='.ass')
        
        with open(ass_file, 'w', encoding='utf-8') as f:
            # Header
            f.write("""[Script Info]
Title: YT AutoPilot Captions
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Montserrat Bold,68,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,4,0,10,100,100,540,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""")
            
            # Dialogue lines (simple timing)
            current_time = 5.0  # Start after 5 seconds
            
            for line in lines[:30]:  # Limit to 30 lines
                start = format_time(current_time)
                end = format_time(current_time + 3.5)
                
                # Break long lines
                if len(line) > 60:
                    words = line.split()
                    mid = len(words) // 2
                    line = ' '.join(words[:mid]) + '\\N' + ' '.join(words[mid:])
                
                f.write(f'Dialogue: 0,{start},{end},Default,,0,0,0,,{{\\an5}}{line}\n')
                
                current_time += 3.5
        
        return ass_file
        
    except Exception as e:
        print(f"⚠️ Caption generation failed: {e}")
        return None

def format_time(seconds):
    """Format seconds to ASS time format"""
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centis = int((seconds % 1) * 100)
    return f"{hrs}:{mins:02d}:{secs:02d}.{centis:02d}"

def main():
    parser = argparse.ArgumentParser(description='Edit video with FFmpeg')
    parser.add_argument('--type', required=True, choices=['long', 'short'], help='Video type')
    parser.add_argument('--script-file', required=True, help='Path to script JSON')
    parser.add_argument('--audio-file', required=True, help='Path to audio file')
    parser.add_argument('--clips-dir', required=True, help='Directory with clips')
    parser.add_argument('--run-id', required=True, help='Run ID')
    parser.add_argument('--output-dir', default='output/final', help='Output directory')
    
    args = parser.parse_args()
    
    try:
        if args.type == 'long':
            success = edit_long_video(
                args.script_file,
                args.audio_file,
                args.clips_dir,
                args.run_id,
                args.output_dir
            )
        else:
            success = edit_short_video(
                args.script_file,
                args.audio_file,
                args.clips_dir,
                args.run_id,
                args.output_dir
            )
        
        if not success:
            exit(1)
        
    except Exception as e:
        print(f"❌ Video editing failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)

if __name__ == '__main__':
    main()