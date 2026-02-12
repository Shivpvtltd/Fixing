#!/usr/bin/env python3
"""
YT-AutoPilot Pro - Stock Footage Acquisition
Downloads clips from Pexels API with duplicate prevention
"""

import os
import json
import argparse
import hashlib
import requests
from pathlib import Path
from urllib.parse import urlparse
import time

PEXELS_API_KEY = os.getenv('PEXELS_API_KEY')
PEXELS_API_URL = 'https://api.pexels.com/videos/search'

# Stock footage priority queue
STOCK_PRIORITY = [
    {'type': 'nature', 'keywords': ['morning sunrise', 'peaceful forest', 'flowing river', 'mountain landscape'], 'max_usage': 2},
    {'type': 'urban', 'keywords': ['city night', 'busy street india', 'office building', 'traffic'], 'max_usage': 2},
    {'type': 'people', 'keywords': ['thinking person', 'family dinner', 'office meeting', 'friends talking'], 'max_usage': 3},
    {'type': 'abstract', 'keywords': ['light rays', 'water ripples', 'time lapse clouds', 'bokeh lights'], 'max_usage': 2}
]

SCENE_KEYWORDS = {
    'nature_morning': ['morning sunrise india', 'peaceful nature morning', 'sunrise mountains'],
    'office_tension': ['office stress', 'corporate meeting', 'work pressure'],
    'family_dining': ['indian family dinner', 'family eating together', 'home dinner'],
    'phone_scrolling': ['person using phone', 'social media scrolling', 'mobile addiction'],
    'thinking_alone': ['person thinking', 'contemplating window', 'alone thinking'],
    'celebration': ['people celebrating', 'success celebration', 'happy moment'],
    'dark_alley': ['dark street night', 'mysterious alley', 'night shadows'],
    'books_study': ['books reading', 'studying books', 'library study']
}

def get_file_hash(filepath):
    """Calculate MD5 hash of file"""
    hash_md5 = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def check_duplicate_in_firestore(md5_hash):
    """Check if asset was already used"""
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
        
        # Initialize if not already
        if not firebase_admin._apps:
            service_account_str = os.getenv('FIREBASE_SERVICE_ACCOUNT_JSON')
            if not service_account_str:
                print("⚠️ FIREBASE_SERVICE_ACCOUNT_JSON not set")
                return False, 0
                
            service_account = json.loads(service_account_str)
            cred = credentials.Certificate(service_account)
            firebase_admin.initialize_app(cred)
        
        db = firestore.client()
        doc = db.collection('used_assets').document(md5_hash).get()
        
        if not doc.exists:
            return False, 0
        
        data = doc.to_dict()
        max_allowed = data.get('maxAllowed', 3)
        usage_count = data.get('usageCount', 0)
        
        return usage_count >= max_allowed, usage_count
        
    except Exception as e:
        print(f"⚠️ Firestore check error: {e}")
        return False, 0

def save_asset_to_firestore(md5_hash, video_id, metadata):
    """Save asset usage to Firestore"""
    try:
        import firebase_admin
        from firebase_admin import firestore
        
        db = firestore.client()
        ref = db.collection('used_assets').document(md5_hash)
        
        doc = ref.get()
        if doc.exists:
            ref.update({
                'usageCount': firestore.Increment(1),
                'usedIn': firestore.ArrayUnion([{
                    'date': firestore.SERVER_TIMESTAMP,
                    'videoId': video_id,
                    'runId': metadata.get('run_id')
                }])
            })
        else:
            ref.set({
                'md5Hash': md5_hash,
                'usageCount': 1,
                'maxAllowed': 3,
                'pexelsId': video_id,
                'usedIn': [{
                    'date': firestore.SERVER_TIMESTAMP,
                    'videoId': video_id,
                    'runId': metadata.get('run_id')
                }]
            })
            
    except Exception as e:
        print(f"⚠️ Firestore save error: {e}")

def search_pexels(query, per_page=10):
    """Search Pexels for videos"""
    headers = {
        'Authorization': PEXELS_API_KEY
    }
    
    params = {
        'query': query,
        'per_page': per_page,
        'orientation': 'landscape'
    }
    
    try:
        response = requests.get(PEXELS_API_URL, headers=headers, params=params)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"❌ Pexels search error: {e}")
        return {'videos': []}

def download_video(url, output_path):
    """Download video from URL"""
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        return True
    except Exception as e:
        print(f"❌ Download error: {e}")
        return False

def get_best_video_file(video):
    """Get best quality video file"""
    files = video.get('video_files', [])
    
    # Prefer 1080p or 720p
    for quality in ['hd', 'sd']:
        for file in files:
            if file.get('quality') == quality:
                return file
    
    # Fallback to first available
    return files[0] if files else None

def acquire_assets_for_scene(scene_type, target_duration, run_id, attempt=0):
    """Acquire assets for a specific scene"""
    
    keywords = SCENE_KEYWORDS.get(scene_type, ['abstract background'])
    
    # Rotate through keywords based on attempt
    keyword = keywords[attempt % len(keywords)]
    
    print(f"🔍 Searching for: {keyword}")
    
    results = search_pexels(keyword, per_page=15)
    videos = results.get('videos', [])
    
    if not videos:
        print(f"⚠️ No results for {keyword}, trying generic...")
        results = search_pexels('abstract background', per_page=10)
        videos = results.get('videos', [])
    
    clips_dir = Path('output/clips')
    clips_dir.mkdir(parents=True, exist_ok=True)
    
    downloaded = []
    current_duration = 0
    
    for video in videos:
        if current_duration >= target_duration:
            break
        
        video_file = get_best_video_file(video)
        if not video_file:
            continue
        
        video_id = str(video['id'])
        url = video_file['link']
        
        # Download to temp
        temp_path = clips_dir / f"temp_{video_id}.mp4"
        
        print(f"⬇️ Downloading: {video_id}")
        
        if download_video(url, str(temp_path)):
            # Check hash
            file_hash = get_file_hash(str(temp_path))
            is_duplicate, usage = check_duplicate_in_firestore(file_hash)
            
            if is_duplicate:
                print(f"⚠️ Duplicate detected (used {usage} times), skipping...")
                temp_path.unlink()
                continue
            
            # Rename with hash
            final_path = clips_dir / f"clip_{video_id}_{file_hash[:8]}.mp4"
            temp_path.rename(final_path)
            
            # Save to Firestore
            save_asset_to_firestore(file_hash, video_id, {'run_id': run_id})
            
            duration = video.get('duration', 15)
            downloaded.append({
                'path': str(final_path),
                'video_id': video_id,
                'duration': duration,
                'hash': file_hash
            })
            
            current_duration += duration
            print(f"✅ Downloaded: {final_path.name} ({duration}s)")
        
        # Rate limiting
        time.sleep(0.5)
    
    return downloaded

def acquire_all_assets(script_data, target_duration, run_id):
    """Acquire all assets based on script scenes"""
    
    scene_breakdown = script_data.get('script', {}).get('scene_breakdown', [])
    
    if not scene_breakdown:
        # Generic acquisition
        print("🎬 No scene breakdown, using generic acquisition...")
        return acquire_generic_assets(target_duration, run_id)
    
    all_clips = []
    
    for scene in scene_breakdown:
        scene_type = scene.get('scene_type', 'nature_morning')
        scene_duration = parse_timestamp_range(scene.get('timestamp', '0:00-0:15'))
        
        clips = acquire_assets_for_scene(scene_type, scene_duration, run_id)
        all_clips.extend(clips)
    
    return all_clips

def parse_timestamp_range(timestamp_str):
    """Parse timestamp range to seconds"""
    try:
        parts = timestamp_str.split('-')
        if len(parts) == 2:
            start = parse_time(parts[0])
            end = parse_time(parts[1])
            return end - start
    except:
        pass
    return 15  # Default

def parse_time(time_str):
    """Parse time string to seconds"""
    parts = time_str.strip().split(':')
    if len(parts) == 2:
        return int(parts[0]) * 60 + int(parts[1])
    elif len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    return 0

def acquire_generic_assets(target_duration, run_id):
    """Acquire generic assets when no scenes specified"""
    
    all_clips = []
    priority_index = 0
    
    while sum(c['duration'] for c in all_clips) < target_duration and priority_index < len(STOCK_PRIORITY) * 3:
        priority = STOCK_PRIORITY[priority_index % len(STOCK_PRIORITY)]
        keyword = priority['keywords'][priority_index % len(priority['keywords'])]
        
        print(f"🔍 Searching: {keyword}")
        
        results = search_pexels(keyword, per_page=10)
        videos = results.get('videos', [])
        
        for video in videos:
            if sum(c['duration'] for c in all_clips) >= target_duration:
                break
            
            video_file = get_best_video_file(video)
            if not video_file:
                continue
            
            video_id = str(video['id'])
            url = video_file['link']
            
            clips_dir = Path('output/clips')
            clips_dir.mkdir(parents=True, exist_ok=True)
            
            temp_path = clips_dir / f"temp_{video_id}.mp4"
            
            if download_video(url, str(temp_path)):
                file_hash = get_file_hash(str(temp_path))
                is_duplicate, _ = check_duplicate_in_firestore(file_hash)
                
                if is_duplicate:
                    temp_path.unlink()
                    continue
                
                final_path = clips_dir / f"clip_{video_id}_{file_hash[:8]}.mp4"
                temp_path.rename(final_path)
                
                save_asset_to_firestore(file_hash, video_id, {'run_id': run_id})
                
                duration = video.get('duration', 15)
                all_clips.append({
                    'path': str(final_path),
                    'video_id': video_id,
                    'duration': duration,
                    'hash': file_hash
                })
                
                print(f"✅ Downloaded: {final_path.name}")
            
            time.sleep(0.3)
        
        priority_index += 1
    
    return all_clips

def main():
    parser = argparse.ArgumentParser(description='Acquire stock footage')
    parser.add_argument('--script-file', required=True, help='Path to script JSON')
    parser.add_argument('--duration', required=True, type=float, help='Target duration in seconds')
    parser.add_argument('--run-id', required=True, help='Run ID')
    
    args = parser.parse_args()
    
    try:
        # Load script
        with open(args.script_file, 'r', encoding='utf-8') as f:
            script_data = json.load(f)
        
        print(f"🎬 Acquiring assets for {args.duration}s of content...")
        
        # Acquire assets
        clips = acquire_all_assets(script_data, args.duration, args.run_id)
        
        total_duration = sum(c['duration'] for c in clips)
        
        print(f"\n✅ Acquired {len(clips)} clips ({total_duration:.1f}s total)")
        
        # Save manifest
        manifest = {
            'run_id': args.run_id,
            'clips': clips,
            'total_duration': total_duration,
            'target_duration': args.duration
        }
        
        with open('output/clips_manifest.json', 'w') as f:
            json.dump(manifest, f, indent=2)
        
        # Output for GitHub Actions
        print(f"::set-output name=clip_count::{len(clips)}")
        print(f"::set-output name=total_duration::{total_duration}")
        
    except Exception as e:
        print(f"❌ Asset acquisition failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)

if __name__ == '__main__':
    main()