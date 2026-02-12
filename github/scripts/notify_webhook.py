#!/usr/bin/env python3
"""
YT-AutoPilot Pro - Webhook Notification
Notifies Tier 1 server of processing status
"""

import os
import json
import argparse
import requests
from datetime import datetime
import sys

def validate_url(url):
    """Validate if URL is properly formatted"""
    if not url:
        return False
    if not url.startswith(('http://', 'https://')):
        return False
    return True

def send_webhook(webhook_url, data):
    """Send webhook notification"""
    
    if not validate_url(webhook_url):
        print(f"❌ Invalid webhook URL: {webhook_url}")
        return False
    
    try:
        # Remove any trailing slashes and ensure proper endpoint
        webhook_url = webhook_url.rstrip('/')
        
        # If URL ends with /api/webhook or similar, use as-is
        # Otherwise, append /webhook endpoint
        if not any(webhook_url.endswith(x) for x in ['/webhook', '/api', '/v1', '/v2']):
            webhook_url = f"{webhook_url}/webhook"
        
        headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'YT-AutoPilot-Pro/1.0'
        }
        
        print(f"📤 Sending webhook to: {webhook_url}")
        
        response = requests.post(
            webhook_url,
            json=data,
            headers=headers,
            timeout=30,
            allow_redirects=True
        )
        
        print(f"📥 Response status: {response.status_code}")
        
        if response.status_code in [200, 201, 202, 204]:
            print(f"✅ Webhook sent successfully: {data.get('action', 'unknown')}")
            return True
        else:
            print(f"❌ Webhook failed with status {response.status_code}")
            print(f"Response: {response.text[:500]}")
            return False
        
    except requests.exceptions.ConnectionError as e:
        print(f"❌ Connection error: {e}")
        print("💡 Check if the webhook URL is correct and accessible")
        return False
    except requests.exceptions.Timeout:
        print(f"❌ Webhook timeout after 30 seconds")
        return False
    except Exception as e:
        print(f"❌ Webhook failed: {e}")
        return False

def send_health_ping(health_url, run_id, phase):
    """Send health ping to Tier 1"""
    
    if not health_url:
        return False
    
    if not validate_url(health_url):
        print(f"❌ Invalid health URL: {health_url}")
        return False
    
    try:
        health_url = health_url.rstrip('/')
        
        # Ensure proper endpoint
        if not health_url.endswith('/health'):
            health_url = f"{health_url}/health"
        
        payload = {
            'runId': run_id,
            'phase': phase,
            'timestamp': datetime.now().isoformat(),
            'status': 'alive'
        }
        
        response = requests.post(
            health_url,
            json=payload,
            timeout=10,
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code in [200, 201, 202, 204]:
            print(f"✅ Health ping sent: {phase}")
            return True
        else:
            print(f"⚠️ Health ping failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"⚠️ Health ping failed: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Send webhook notification')
    parser.add_argument('--action', required=True, help='Action type')
    parser.add_argument('--run-id', required=True, help='Run ID')
    parser.add_argument('--status', required=True, help='Status')
    parser.add_argument('--video-type', help='Video type (long/short)')
    parser.add_argument('--error', help='Error message')
    
    args = parser.parse_args()
    
    webhook_url = os.getenv('TIER1_WEBHOOK_URL')
    health_url = os.getenv('TIER1_HEALTH_URL')
    
    # Debug info
    print(f"🔧 Debug: Webhook URL = {webhook_url}")
    print(f"🔧 Debug: Health URL = {health_url}")
    
    if not webhook_url:
        print("⚠️ TIER1_WEBHOOK_URL not set")
        print("💡 Please set the webhook URL in GitHub secrets")
        sys.exit(0)  # Don't fail the workflow
    
    # Build payload
    payload = {
        'action': args.action,
        'data': {
            'runId': args.run_id,
            'status': args.status,
            'timestamp': datetime.now().isoformat(),
            'source': 'github-actions'
        }
    }
    
    if args.video_type:
        payload['data']['videoType'] = args.video_type
    
    if args.error:
        payload['data']['error'] = args.error
    
    # Send webhook
    success = send_webhook(webhook_url, payload)
    
    # Also send health ping if health URL is available
    if health_url:
        send_health_ping(health_url, args.run_id, args.action)
    
    if not success:
        print("⚠️ Webhook failed but continuing workflow...")
        # Don't exit with error to avoid failing the workflow
        # exit(1)  # Commented out to prevent workflow failure

if __name__ == '__main__':
    main()