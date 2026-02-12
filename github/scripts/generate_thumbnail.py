#!/usr/bin/env python3
"""
YT-AutoPilot Pro - Thumbnail Generation with Stable Diffusion
Generates eye-catching YouTube thumbnails
"""

import os
import json
import argparse
import requests
from pathlib import Path
import base64
from PIL import Image, ImageDraw, ImageFont
import io

STABILITY_API_KEY = os.getenv('STABILITY_API_KEY')
STABILITY_API_URL = 'https://api.stability.ai/v2beta/stable-image/generate/sd3'

# Thumbnail prompts by category
THUMBNAIL_PROMPTS = {
    'Human Psychology & Behavior': {
        'base': 'Split face showing fake smile vs real emotion, dark mysterious background, dramatic side lighting, cinematic composition, eye-catching colors, 4k detailed, youtube thumbnail style, text space on left third',
        'negative': 'blurry, low quality, watermark, distorted face, boring, plain background, cluttered, cartoon, anime'
    },
    'Hidden Historical Truths': {
        'base': 'Ancient Indian manuscript burning with hidden door opening, mysterious golden light emerging, dust particles in air, historical revelation moment, dramatic shadows, youtube thumbnail style, 4k detailed',
        'negative': 'modern elements, blurry, low quality, cartoon, anime, watermark'
    },
    'Politics Decoded': {
        'base': 'Hand pulling strings of puppet politician, crowd silhouette in background, red and dark blue color scheme, conspiracy theme, dramatic lighting, youtube thumbnail style, 4k detailed',
        'negative': 'real politician faces, blurry, low quality, watermark, cartoon'
    },
    'Business Fundamentals': {
        'base': 'Businessman silhouette sitting on throne made of money and gears, dark golden and black theme, success visualization, cinematic lighting, youtube thumbnail style, 4k detailed',
        'negative': 'blurry, low quality, cartoon, cluttered background, watermark'
    },
    'Education System Exposed': {
        'base': 'Broken school building with light coming through cracks, student silhouette looking at bright future, metaphorical transformation, dramatic lighting, youtube thumbnail style, 4k detailed',
        'negative': 'blurry, low quality, cartoon, watermark, cluttered'
    },
    'Society Reality': {
        'base': 'Two worlds divided - rich vs poor, stark contrast, social inequality visualization, dramatic lighting, emotional impact, youtube thumbnail style, 4k detailed',
        'negative': 'blurry, low quality, cartoon, watermark, offensive imagery'
    },
    'Communication Mastery': {
        'base': 'Person speaking with powerful sound waves, confident posture, microphone, spotlight effect, public speaking visualization, youtube thumbnail style, 4k detailed',
        'negative': 'blurry, low quality, cartoon, watermark, cluttered background'
    },
    'Human Life Reality': {
        'base': 'Person at crossroads with multiple paths, life choices visualization, dramatic sunset lighting, contemplative mood, youtube thumbnail style, 4k detailed',
        'negative': 'blurry, low quality, cartoon, watermark, plain background'
    }
}

def generate_with_stability(prompt, negative_prompt, output_path, width=1280, height=720):
    """Generate image using Stability AI API"""
    
    print(f"🎨 Generating thumbnail with Stability AI...")
    
    headers = {
        'Authorization': f'Bearer {STABILITY_API_KEY}',
        'Accept': 'application/json'
    }
    
    payload = {
        'prompt': prompt,
        'negative_prompt': negative_prompt,
        'width': width,
        'height': height,
        'cfg_scale': 7.5,
        'steps': 40,
        'samples': 2
    }
    
    try:
        response = requests.post(
            STABILITY_API_URL,
            headers=headers,
            json=payload,
            timeout=120
        )
        
        response.raise_for_status()
        data = response.json()
        
        if 'artifacts' in data and len(data['artifacts']) > 0:
            # Save images
            for i, artifact in enumerate(data['artifacts']):
                if 'base64' in artifact:
                    img_data = base64.b64decode(artifact['base64'])
                    img = Image.open(io.BytesIO(img_data))
                    
                    if i == 0:
                        img.save(output_path, 'JPEG', quality=95)
                        print(f"✅ Thumbnail saved: {output_path}")
                    else:
                        alt_path = str(output_path).replace('.jpg', '_alt.jpg')
                        img.save(alt_path, 'JPEG', quality=95)
                        print(f"✅ Alternative saved: {alt_path}")
            
            return True
        else:
            print("❌ No images in response")
            return False
            
    except Exception as e:
        print(f"❌ Stability API error: {e}")
        return False

def generate_fallback_thumbnail(output_path, title, category):
    """Generate simple fallback thumbnail"""
    
    print("🎨 Generating fallback thumbnail...")
    
    # Create base image
    img = Image.new('RGB', (1280, 720), color='#1a1a2e')
    draw = ImageDraw.Draw(img)
    
    # Add gradient-like effect
    for y in range(720):
        color = (
            int(26 + (y / 720) * 40),
            int(26 + (y / 720) * 30),
            int(46 + (y / 720) * 20)
        )
        draw.line([(0, y), (1280, y)], fill=color)
    
    # Add text
    try:
        # Try to load a font, fallback to default
        try:
            font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 60)
            font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
        except:
            font_large = ImageFont.load_default()
            font_small = ImageFont.load_default()
        
        # Draw category
        draw.text((50, 50), category, fill='#ffd700', font=font_small)
        
        # Draw title (wrapped)
        words = title.split()
        lines = []
        current_line = []
        
        for word in words:
            current_line.append(word)
            if len(' '.join(current_line)) > 25:
                lines.append(' '.join(current_line[:-1]))
                current_line = [current_line[-1]]
        
        if current_line:
            lines.append(' '.join(current_line))
        
        y_offset = 250
        for line in lines[:3]:  # Max 3 lines
            draw.text((50, y_offset), line, fill='#ffffff', font=font_large)
            y_offset += 80
        
        # Add decorative elements
        draw.rectangle([(40, 230), (60, 230 + y_offset - 250)], fill='#ff6b6b')
        
    except Exception as e:
        print(f"⚠️ Text rendering error: {e}")
    
    img.save(output_path, 'JPEG', quality=90)
    print(f"✅ Fallback thumbnail saved: {output_path}")
    
    return True

def generate_thumbnail(script_file, run_id, output_dir='output'):
    """Generate thumbnail based on script"""
    
    # Load script
    with open(script_file, 'r') as f:
        script_data = json.load(f)
    
    category = script_data.get('generation_info', {}).get('category', 'General')
    title = script_data.get('metadata', {}).get('final_title', 'Untitled')
    thumbnail_concept = script_data.get('metadata', {}).get('thumbnail_concept', '')
    
    print(f"🖼️ Generating thumbnail for: {title}")
    print(f"📁 Category: {category}")
    
    # Get prompt for category
    prompt_config = THUMBNAIL_PROMPTS.get(category, THUMBNAIL_PROMPTS['Human Psychology & Behavior'])
    
    # Enhance prompt with concept
    if thumbnail_concept:
        prompt = f"{thumbnail_concept}, {prompt_config['base']}"
    else:
        prompt = prompt_config['base']
    
    negative_prompt = prompt_config['negative']
    
    # Create output directory
    output_path = Path(output_dir) / 'thumbnail.jpg'
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Try Stability AI
    if STABILITY_API_KEY:
        success = generate_with_stability(prompt, negative_prompt, output_path)
        if success:
            return str(output_path)
    
    # Fallback
    print("⚠️ Using fallback thumbnail generation")
    generate_fallback_thumbnail(output_path, title, category)
    
    return str(output_path)

def main():
    parser = argparse.ArgumentParser(description='Generate thumbnail')
    parser.add_argument('--script-file', required=True, help='Path to script JSON')
    parser.add_argument('--run-id', required=True, help='Run ID')
    parser.add_argument('--output-dir', default='output', help='Output directory')
    
    args = parser.parse_args()
    
    try:
        thumbnail_path = generate_thumbnail(
            args.script_file,
            args.run_id,
            args.output_dir
        )
        
        print(f"::set-output name=thumbnail_path::{thumbnail_path}")
        
    except Exception as e:
        print(f"❌ Thumbnail generation failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)

if __name__ == '__main__':
    main()