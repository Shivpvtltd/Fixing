#!/usr/bin/env python3
"""
YT-AutoPilot Pro - Upload to Cloud Storage
Uploads assets to Cloudinary for Tier 1 retrieval
"""

import os
import json
import argparse
from pathlib import Path
import cloudinary
import cloudinary.uploader

# Configure Cloudinary
cloudinary.config(
    cloud_name=os.getenv('CLOUDINARY_CLOUD_NAME'),
    api_key=os.getenv('CLOUDINARY_API_KEY'),
    api_secret=os.getenv('CLOUDINARY_API_SECRET')
)

def upload_file(file_path, folder, resource_type='auto'):
    """Upload file to Cloudinary"""
    
    try:
        result = cloudinary.uploader.upload(
            file_path,
            folder=f'yt-autopilot/{folder}',
            resource_type=resource_type
        )
        
        return {
            'url': result['secure_url'],
            'public_id': result['public_id']
        }
        
    except Exception as e:
        print(f"❌ Upload error for {file_path}: {e}")
        return None

def upload_all_files(files_dir, run_id):
    """Upload all files in directory"""
    
    files_dir = Path(files_dir)
    
    if not files_dir.exists():
        print(f"❌ Directory not found: {files_dir}")
        return {}
    
    uploaded = {}
    
    # Upload videos
    for video_file in files_dir.glob('*_video.mp4'):
        print(f"⬆️ Uploading video: {video_file.name}")
        result = upload_file(str(video_file), f'{run_id}/videos', 'video')
        if result:
            uploaded[video_file.stem] = result
    
    # Upload thumbnails
    for thumb_file in files_dir.glob('thumbnail*.jpg'):
        print(f"⬆️ Uploading thumbnail: {thumb_file.name}")
        result = upload_file(str(thumb_file), f'{run_id}/thumbnails', 'image')
        if result:
            uploaded[thumb_file.stem] = result
    
    # Upload script
    script_file = files_dir / 'script.json'
    if script_file.exists():
        print(f"⬆️ Uploading script: {script_file.name}")
        result = upload_file(str(script_file), f'{run_id}/scripts', 'raw')
        if result:
            uploaded['script'] = result
    
    return uploaded

def main():
    parser = argparse.ArgumentParser(description='Upload to cloud storage')
    parser.add_argument('--run-id', required=True, help='Run ID')
    parser.add_argument('--files-dir', required=True, help='Directory with files to upload')
    
    args = parser.parse_args()
    
    try:
        print(f"☁️ Uploading files for run: {args.run_id}")
        
        uploaded = upload_all_files(args.files_dir, args.run_id)
        
        # Save manifest
        manifest = {
            'run_id': args.run_id,
            'uploaded': uploaded,
            'count': len(uploaded)
        }
        
        with open('output/upload_manifest.json', 'w') as f:
            json.dump(manifest, f, indent=2)
        
        print(f"✅ Uploaded {len(uploaded)} files")
        
        # Output URLs for GitHub Actions
        for key, data in uploaded.items():
            print(f"::set-output name={key}_url::{data['url']}")
        
    except Exception as e:
        print(f"❌ Upload failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)

if __name__ == '__main__':
    main()