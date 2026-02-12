#!/usr/bin/env python3
"""
YT-AutoPilot Pro - Script Generation with Gemini 2.0/2.5 API
Generates complete YouTube video scripts in Hinglish
"""

import os
import json
import argparse
from pathlib import Path
from datetime import datetime
import sys

# Use the new google.genai package
try:
    from google import genai
    from google.genai import types
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    print("❌ google.genai module not found!")
    print("\n📦 Installing required package...")
    print("   pip install google-genai")
    print("\n🔧 Or update requirements.txt:")
    print("   Add: google-genai>=1.8.0")
    sys.exit(1)

# Configure Gemini Client
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

if not GEMINI_API_KEY:
    print("❌ GEMINI_API_KEY not set in environment variables")
    sys.exit(1)

# Initialize client
client = genai.Client(api_key=GEMINI_API_KEY)

# Load category configurations
CATEGORIES_CONFIG = {
    "Human Psychology & Behavior": {
        "hindi_name": "मानव मनोविज्ञान और व्यवहार",
        "sub_categories": {
            "Dark Psychology": "डार्क साइकोलॉजी",
            "Life Hacks Psychology": "लाइफ हैक्स मनोविज्ञान",
            "Behavioral Psychology": "व्यवहार मनोविज्ञान",
            "Body Language Secrets": "बॉडी लैंग्वेज सीक्रेट्स"
        }
    },
    "Hidden Historical Truths": {
        "hindi_name": "इतिहास की छुपी सच्चाई",
        "sub_categories": {
            "Untold School History": "वो सच जो स्कूलों में नहीं पढ़ाए",
            "Historical Conspiracies": "ऐतिहासिक षड्यंत्र",
            "Real Stories of Kings": "राजाओं की असली कहानियां",
            "Unknown Freedom Struggle": "स्वतंत्रता संग्राम के अनसुने पहलू"
        }
    },
    "Politics Decoded": {
        "hindi_name": "राजनीति का खेल",
        "sub_categories": {
            "Vote Bank Psychology": "वोट बैंक की साइकोलॉजी",
            "Real Intent Behind Schemes": "स्कीमों का असली मकसद",
            "Leader Manipulation": "नेताओं की मैनिपुलेशन ट्रिक्स",
            "Election Strategies": "चुनावी रणनीतियां"
        }
    },
    "Business Fundamentals": {
        "hindi_name": "बिजनेस की बुनियाद",
        "sub_categories": {
            "Businessman Mindset": "बिजनेसमैन माइंडसेट",
            "Building Systems": "सिस्टम बनाना सीखो",
            "Money Works For You": "पैसे काम करें आप नहीं",
            "Startup Psychology": "स्टार्टअप साइकोलॉजी"
        }
    },
    "Education System Exposed": {
        "hindi_name": "स्टडी सिस्टम रिव्यू",
        "sub_categories": {
            "Why Old Education Fails": "पुरानी पढ़ाई क्यों फेल है",
            "School vs Real Life": "स्कूल vs रियल लाइफ",
            "Real Education for Success": "सक्सेस की असली पढ़ाई",
            "Daily Routine Mastery": "डेली रूटीन मास्टरी"
        }
    },
    "Society Reality": {
        "hindi_name": "समाज का सच",
        "sub_categories": {
            "Cycle of Poverty": "गरीबी का चक्र",
            "Secrets of Rich Society": "अमीर समाज के रहस्य",
            "Social Class Psychology": "सोशल क्लास साइकोलॉजी",
            "Breaking the System": "ब्रेकिंग द सिस्टम"
        }
    },
    "Communication Mastery": {
        "hindi_name": "कम्युनिकेशन मास्टरी",
        "sub_categories": {
            "Presentation Psychology": "प्रेजेंटेशन साइकोलॉजी",
            "Less Education More Impact": "कम पढ़े लिखे का जादू",
            "Art of Speaking": "बोलने की कला",
            "Impactful Writing": "प्रभावशाली लेखन"
        }
    },
    "Human Life Reality": {
        "hindi_name": "इंसानी जिंदगी की हकीकत",
        "sub_categories": {
            "Lies About Success": "सक्सेस का झूठ",
            "Relations Marketplace": "रिश्तों का बाजार",
            "Emotional Manipulation": "भावनाओं की दुकानदारी",
            "Real Way of Living": "जीने का असली तरीका"
        }
    }
}

# Episode ideas database
EPISODE_IDEAS = {
    ("Human Psychology & Behavior", "Dark Psychology"): [
        "Gaslighting: Kaise Log Tumhari Yaadashth Ko Control Karte Hain",
        "Emotional Blackmail Ke 5 Chehre Jo Tum Pehchan Nahi Paate",
        "Manipulation Ke 7 Signs - Pehchano Aur Bacho",
        "Love Bombing: Pyar Ya Phasaav?",
        "Toxic Log Kaise Tumhari Energy Churate Hain",
        "Narcissist Ki Pehchan Kaise Karein?",
        "Guilt Tripping Se Kaise Bachein?",
        "Passive-Aggressive Behavior Samajhna",
        "Trauma Bonding Kya Hai?",
        "Toxic Workplace Se Kaise Nikle?"
    ],
    ("Human Psychology & Behavior", "Life Hacks Psychology"): [
        "Baat Maanwane Ka Psychology",
        "Interview Mein Select Hone Ke Tarike",
        "First Impression Kaise Banaye?",
        "Logon Ko Apni Taraf Kaise Karein?",
        "Negotiation Ke Psychology Tricks",
        "Memory Improve Karne Ke Tarike",
        "Decision Making Ke Shortcuts",
        "Social Anxiety Kaise Kam Karein?",
        "Confidence Dikhane Ke Tarike",
        "Influence Kaise Badhayein?"
    ]
}

def get_episode_title(category, sub_category, episode):
    """Get episode title from database or generate"""
    key = (category, sub_category)
    if key in EPISODE_IDEAS:
        ideas = EPISODE_IDEAS[key]
        if episode <= len(ideas):
            return ideas[episode - 1]
    return f"{sub_category} - Episode {episode}"

def create_script_prompt(category, sub_category, episode, title):
    """Create the master prompt for Gemini"""
    
    hindi_category = CATEGORIES_CONFIG.get(category, {}).get("hindi_name", category)
    hindi_sub = CATEGORIES_CONFIG.get(category, {}).get("sub_categories", {}).get(sub_category, sub_category)
    
    prompt = f"""You are an elite Hindi content strategist and scriptwriter. Your expertise is creating viral YouTube content that feels like a trusted friend revealing life-changing secrets.

TASK: Create a complete YouTube video script for Indian audience.

INPUT PARAMETERS:
- Main Category: {category} ({hindi_category})
- Sub-Category: {sub_category} ({hindi_sub})
- Episode: {episode}
- Title: {title}
- Target Duration: 12-15 minutes (1800-2200 words when spoken)
- Target Audience: 18-35 years, Hindi-speaking, Indian urban/semi-urban
- Tone: Conversational, slightly conspiratorial, empowering, eye-opening
- Language: HINGLISH (Roman Hindi - Hindi words in English script)

CONTENT REQUIREMENTS:

1. HOOK (0-30 seconds / 75-100 words):
   - Start with a shocking question or relatable scenario
   - Create immediate "this is about me" feeling
   - Example: "Tumne kabhi notice kiya hai ki jab tum kisi se argue karte ho, toh baad mein tumhe khud pe shak hone lagta hai?"

2. PROBLEM AGITATION (30-90 seconds / 150-200 words):
   - Describe the pain point in vivid detail
   - Use "tum" (you) extensively for personalization
   - Make viewer feel understood and frustrated

3. PROMISE (90-120 seconds / 100-150 words):
   - Clear statement of what they'll learn
   - "Aaj ke baad tum kabhi fooled nahi hoge"
   - Build anticipation for the reveal

4. MAIN CONTENT (8-12 minutes / 1200-1600 words):
   - 3-4 distinct sections with clear transitions
   - Each section: Concept → Indian Example → Psychology Explanation → Practical Application
   - Use real-life scenarios: Office politics, family dynamics, relationships, social media
   - Include "Research ke mutabik" (According to research) for credibility
   - Add "Mere saath hua tha" (Happened with me) type personal touches

5. PRACTICAL TIPS (2-3 minutes / 300-400 words):
   - 3-5 actionable steps
   - Specific, not generic ("Phone uthane se pehle 2 baar socho" not just "Be careful")
   - Include early warning signs to watch for

6. CONCLUSION (1-2 minutes / 200-300 words):
   - Summary of key insight
   - Emotional reinforcement: "Tum smart ho, bas aware hona hai"
   - Call-to-action: Comment, share with friend, subscribe
   - Teaser for next episode

BARK TTS MARKERS (USE EXACTLY):
[PAUSE-1] [PAUSE-2] [PAUSE-3] [EMPHASIS] [WHISPER] [EXCITED] [SERIOUS] [QUESTION]

SCENE MARKERS FOR VIDEO EDITING:
[SCENE: nature_morning] [SCENE: office_tension] [SCENE: family_dining] 
[SCENE: phone_scrolling] [SCENE: thinking_alone] [SCENE: celebration]
[SCENE: dark_alley] [SCENE: books_study]

OUTPUT FORMAT (STRICT JSON):
{{
  "metadata": {{
    "title_options": ["Option 1", "Option 2", "Option 3"],
    "final_title": "Best title",
    "description": "200 words with keywords",
    "tags": ["tag1", "tag2", "tag3"],
    "categoryId": "27",
    "thumbnail_concept": "Description for AI thumbnail generation"
  }},
  "script": {{
    "full_text": "Complete script with all BARK markers and SCENE markers...",
    "word_count": 2100,
    "estimated_duration": "14:30",
    "scene_breakdown": [
      {{
        "timestamp": "0:00-0:30",
        "scene_type": "nature_morning",
        "dialogue": "Hook text...",
        "stock_search": "peaceful morning nature india"
      }}
    ]
  }},
  "short_version": {{
    "hook": "Kya tumhe kabhi aisa laga...",
    "full_script": "40-50 second script with markers",
    "cta": "Poori story ke liye channel check karo"
  }}
}}

Generate the complete script now."""
    
    return prompt

def generate_script(category, sub_category, episode, run_id):
    """Generate script using Gemini 2.0 API"""
    
    print(f"📝 Generating script for: {category} - {sub_category} (Ep {episode})")
    
    # Debug: Check available models
    print("🔍 Checking available models...")
    try:
        models = client.models.list()
        available_models = [m.name for m in models]
        print(f"📋 Available models: {available_models[:10]}...")  # Show first 10
    except Exception as e:
        print(f"⚠️ Could not list models: {e}")
    
    # Get episode title
    title = get_episode_title(category, sub_category, episode)
    
    # Create prompt
    prompt = create_script_prompt(category, sub_category, episode, title)
    
    # Models to try in order of preference (updated for 2025)
    models_to_try = [
        'gemini-2.5-pro',      # Best quality (latest)
        'gemini-2.5-flash',    # Fast and good
        'gemini-2.0-flash',    # Good fallback
        'gemini-2.0-flash-lite',  # Fastest
    ]
    
    response = None
    model_used = None
    
    for model_name in models_to_try:
        try:
            print(f"🔄 Trying model: {model_name}...")
            
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.7,
                    max_output_tokens=8192,
                    top_p=0.9,
                    top_k=40
                )
            )
            
            model_used = model_name
            print(f"✅ Successfully used model: {model_name}")
            break
            
        except Exception as e:
            print(f"⚠️ Model {model_name} failed: {e}")
            continue
    
    if not response or not hasattr(response, 'text'):
        print("❌ All models failed. Available models are:")
        try:
            models = client.models.list()
            for m in models:
                print(f"   - {m.name}")
        except:
            pass
        raise Exception("All Gemini models failed")
    
    # Parse JSON response
    try:
        # Extract JSON from response
        text = response.text
        
        # Find JSON block
        start_idx = text.find('{')
        end_idx = text.rfind('}') + 1
        
        if start_idx == -1 or end_idx == 0:
            print("⚠️ No JSON found, extracting text directly...")
            # Try to extract as plain text
            script_data = {
                'metadata': {
                    'final_title': title,
                    'description': 'YouTube video script',
                    'tags': [category, sub_category, 'psychology', 'hindi'],
                    'thumbnail_concept': f'{title} - dramatic thumbnail'
                },
                'script': {
                    'full_text': text,
                    'word_count': len(text.split()),
                    'estimated_duration': '15:00',
                    'scene_breakdown': []
                },
                'short_version': {
                    'hook': text[:100] + '...',
                    'full_script': text[:500],
                    'cta': 'Complete video dekhne ke liye channel par jaayein'
                }
            }
        else:
            json_str = text[start_idx:end_idx]
            script_data = json.loads(json_str)
        
        # Add metadata
        script_data['generation_info'] = {
            'category': category,
            'sub_category': sub_category,
            'episode': episode,
            'run_id': run_id,
            'generated_at': datetime.now().isoformat(),
            'model_used': model_used
        }
        
        # Save to file
        output_dir = Path('output')
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / 'script.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(script_data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ Script generated: {script_data['metadata']['final_title']}")
        if 'word_count' in script_data['script']:
            print(f"📝 Word count: {script_data['script']['word_count']}")
        if 'estimated_duration' in script_data['script']:
            print(f"⏱️ Estimated duration: {script_data['script']['estimated_duration']}")
        
        return script_data
        
    except json.JSONDecodeError as e:
        print(f"❌ JSON parse error: {e}")
        print("Raw response (first 500 chars):", text[:500] if 'text' in locals() else "No response")
        
        # Create fallback script data
        script_data = {
            'metadata': {
                'final_title': title,
                'description': f'{category} - {sub_category} Episode {episode}',
                'tags': [category.replace(' ', '').lower(), sub_category.replace(' ', '').lower(), 'hindi'],
                'thumbnail_concept': f'{title} visual concept'
            },
            'script': {
                'full_text': text if 'text' in locals() else f"{title} content",
                'word_count': 2000,
                'estimated_duration': '14:30',
                'scene_breakdown': [
                    {
                        'timestamp': '0:00-0:30',
                        'scene_type': 'nature_morning',
                        'dialogue': 'Hook introduction...',
                        'stock_search': 'peaceful morning nature'
                    }
                ]
            },
            'short_version': {
                'hook': 'Kya aapne kabhi socha hai...',
                'full_script': 'Short version of the script',
                'cta': 'Poori video dekhne ke liye channel visit karein'
            },
            'generation_info': {
                'category': category,
                'sub_category': sub_category,
                'episode': episode,
                'run_id': run_id,
                'generated_at': datetime.now().isoformat(),
                'model_used': model_used,
                'error': str(e)
            }
        }
        
        # Save fallback
        output_dir = Path('output')
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / 'script.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(script_data, f, ensure_ascii=False, indent=2)
        
        print("⚠️ Created fallback script due to JSON error")
        return script_data
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        raise

def main():
    parser = argparse.ArgumentParser(description='Generate YouTube script')
    parser.add_argument('--category', required=True, help='Main category')
    parser.add_argument('--sub-category', required=True, help='Sub category')
    parser.add_argument('--episode', required=True, type=int, help='Episode number')
    parser.add_argument('--run-id', required=True, help='Run ID')
    
    args = parser.parse_args()
    
    try:
        script_data = generate_script(
            args.category,
            args.sub_category,
            args.episode,
            args.run_id
        )
        
        # Output for GitHub Actions
        print(f"::set-output name=script_data::{json.dumps(script_data)}")
        
    except Exception as e:
        print(f"❌ Script generation failed: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()