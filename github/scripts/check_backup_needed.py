#!/usr/bin/env python3
"""
YT-AutoPilot Pro - Backup Check
Checks if backup workflow should be triggered
"""

import os
import json
import requests
import re
from datetime import datetime
import firebase_admin
from firebase_admin import credentials, firestore


# ---------- GitHub Actions Output Helper ----------

def gha_output(key, value):
    """Write outputs for GitHub Actions"""
    import re
    
    # First convert to string and strip
    clean_value = str(value).strip()
    
    # Remove all newlines, carriage returns, tabs
    clean_value = re.sub(r'[\n\r\t]', ' ', clean_value)
    
    # Replace multiple spaces with single space
    clean_value = re.sub(r'\s+', ' ', clean_value)
    
    # Remove quotes and special characters that could break shell commands
    clean_value = clean_value.replace('"', '').replace("'", '').replace('\\', '')
    
    # Trim to safe length
    clean_value = clean_value[:200]
    
    output_file = os.getenv("GITHUB_OUTPUT")
    if output_file:
        with open(output_file, "a") as f:
            f.write(f"{key}={clean_value}\n")
    
    # Also use old format for compatibility
    print(f"::set-output name={key}::{clean_value}")


# ---------- Firebase Initialization ----------

def initialize_firebase():
    """Initialize Firebase using validated service account JSON"""

    if not firebase_admin._apps:

        raw = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON")

        if not raw:
            raise RuntimeError(
                "❌ FIREBASE_SERVICE_ACCOUNT_JSON secret is missing"
            )

        try:
            service_account = json.loads(raw)
        except json.JSONDecodeError as e:
            raise RuntimeError(
                f"❌ Firebase JSON is invalid: {e}"
            )

        # Validate required Firebase fields
        required = [
            "type",
            "project_id",
            "private_key",
            "client_email",
            "token_uri",
        ]

        missing = [k for k in required if k not in service_account]

        if missing:
            raise RuntimeError(
                f"❌ Firebase credential missing fields: {missing}"
            )

        cred = credentials.Certificate(service_account)
        firebase_admin.initialize_app(cred)

    return firestore.client()


# ---------- Tier Health Check ----------

def check_tier1_health(health_url):
    """Check if Tier 1 server is healthy"""
    if not health_url or health_url == "":
        print("⚠️ TIER1_HEALTH_URL not set")
        return False
    
    try:
        response = requests.get(health_url, timeout=10)
        data = response.json()
        return data.get('status') == 'healthy'
    except Exception as e:
        print(f"⚠️ Tier 1 health check failed: {e}")
        return False


# ---------- Upload Check ----------

def get_last_video_upload(db):
    """Check if video uploaded today"""
    try:
        today = datetime.now().replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        videos = (
            db.collection('videos')
            .where('uploadedAt', '>=', today.isoformat())
            .limit(1)
            .get()
        )

        return len(videos) > 0

    except Exception as e:
        print(f"⚠️ Error checking uploads: {e}")
        return False


# ---------- Episode Info ----------

def get_current_episode(db):
    """Fetch current episode metadata"""
    try:
        doc = db.collection('system').document('current_episode').get()

        if doc.exists:
            data = doc.to_dict()
            # Ensure all fields are present
            return {
                'mainCategory': data.get('mainCategory', 'Human Psychology & Behavior'),
                'subCategory': data.get('subCategory', 'Dark Psychology'),
                'episode': data.get('episode', 1)
            }

    except Exception as e:
        print(f"⚠️ Error getting episode: {e}")

    # Default fallback
    return {
        'mainCategory': 'Human Psychology & Behavior',
        'subCategory': 'Dark Psychology',
        'episode': 1
    }


# ---------- Workflow Trigger ----------

def trigger_workflow_directly(episode_data, github_token, repository):
    """Directly trigger workflow from Python"""
    import time
    
    run_id = f"backup_{int(time.time())}"
    
    payload = {
        'ref': 'main',
        'inputs': {
            'run_id': run_id,
            'main_category': episode_data['mainCategory'],
            'sub_category': episode_data['subCategory'],
            'episode': str(episode_data['episode']),
            'is_retry': 'false',
            'attempt': '1'
        }
    }
    
    url = f"https://api.github.com/repos/{repository}/actions/workflows/main.yml/dispatches"
    headers = {
        'Authorization': f"token {github_token}",
        'Accept': 'application/vnd.github.v3+json',
        'Content-Type': 'application/json'
    }
    
    try:
        print(f"🚀 Triggering workflow with payload: {json.dumps(payload, indent=2)}")
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 204:
            print(f"✅ Workflow triggered successfully: {run_id}")
            return True
        else:
            print(f"❌ Failed to trigger workflow. Status: {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error triggering workflow: {e}")
        return False


# ---------- Main Logic ----------

def main():
    print("🔍 Checking if backup is needed...")

    # Get GitHub context
    github_token = os.getenv('GITHUB_TOKEN')
    repository = os.getenv('GITHUB_REPOSITORY')
    
    try:
        # Firebase
        db = initialize_firebase()
        print("✅ Firebase initialized")
    except Exception as e:
        print(f"❌ Firebase initialization failed: {e}")
        print("🚨 Assuming backup needed due to Firebase error")
        
        # Set outputs for GitHub Actions
        gha_output("backup_needed", "true")
        gha_output("category", "Human Psychology & Behavior")
        gha_output("sub_category", "Dark Psychology")
        gha_output("episode", "1")
        
        # Try to trigger workflow directly
        if github_token and repository:
            episode_data = {
                'mainCategory': 'Human Psychology & Behavior',
                'subCategory': 'Dark Psychology',
                'episode': 1
            }
            trigger_workflow_directly(episode_data, github_token, repository)
        return

    try:
        # Upload check
        has_upload = get_last_video_upload(db)

        if has_upload:
            print("✅ Video uploaded today. Backup not needed.")
            gha_output("backup_needed", "false")
            return

        # Health check
        health_url = os.getenv('TIER1_HEALTH_URL')

        if health_url and health_url.strip():
            is_healthy = check_tier1_health(health_url)

            if is_healthy:
                print("⚠️ Tier 1 healthy — processing likely ongoing.")
                now = datetime.now()

                if now.hour < 17 or (now.hour == 17 and now.minute < 30):
                    print("⏰ Still within processing window.")
                    gha_output("backup_needed", "false")
                    return

        # Backup trigger
        episode = get_current_episode(db)

        print("🚨 Backup needed — triggering pipeline.")
        print(f"📋 Episode: {episode['subCategory']} - Ep {episode['episode']}")

        # Set outputs
        gha_output("backup_needed", "true")
        gha_output("category", episode['mainCategory'])
        gha_output("sub_category", episode['subCategory'])
        gha_output("episode", str(episode['episode']))

        # Also trigger workflow directly for redundancy
        if github_token and repository:
            trigger_workflow_directly(episode, github_token, repository)

    except Exception as e:
        print(f"❌ Error in backup check logic: {e}")
        # On any error, trigger backup to be safe
        gha_output("backup_needed", "true")
        gha_output("category", "Human Psychology & Behavior")
        gha_output("sub_category", "Dark Psychology")
        gha_output("episode", "1")
        
        # Try to trigger workflow directly
        if github_token and repository:
            episode_data = {
                'mainCategory': 'Human Psychology & Behavior',
                'subCategory': 'Dark Psychology',
                'episode': 1
            }
            trigger_workflow_directly(episode_data, github_token, repository)


# ---------- Entry ----------

if __name__ == '__main__':
    main()