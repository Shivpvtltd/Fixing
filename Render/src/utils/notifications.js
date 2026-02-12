/**
 * Notification System - Alerts & Monitoring
 */

const axios = require('axios');

/**
 * Send alert notification
 */
async function sendAlert({ type, message, data }) {
  try {
    // Log to console
    console.log(`🚨 ALERT [${type}]: ${message}`);
    
    // Send to Discord if webhook configured
    if (process.env.DISCORD_WEBHOOK_URL) {
      await sendDiscordAlert({ type, message, data });
    }
    
    // Send to Slack if webhook configured
    if (process.env.SLACK_WEBHOOK_URL) {
      await sendSlackAlert({ type, message, data });
    }
    
    // Send email if configured
    if (process.env.EMAIL_SERVICE) {
      await sendEmailAlert({ type, message, data });
    }
    
    // Save to Firestore
    const { getFirestore } = require('./firebase');
    const db = getFirestore();
    
    await db.collection('alerts').add({
      type,
      message,
      data,
      createdAt: new Date().toISOString(),
      read: false
    });
    
  } catch (error) {
    console.error('❌ Failed to send alert:', error);
  }
}

/**
 * Send Discord notification
 */
async function sendDiscordAlert({ type, message, data }) {
  const colorMap = {
    'processing_failed': 0xFF0000, // Red
    'backup_triggered': 0xFFA500,  // Orange
    'upload_success': 0x00FF00,    // Green
    'error': 0xFF0000,
    'warning': 0xFFFF00
  };
  
  const embed = {
    title: `YT-AutoPilot Alert: ${type}`,
    description: message,
    color: colorMap[type] || 0x808080,
    timestamp: new Date().toISOString(),
    fields: []
  };
  
  if (data) {
    Object.entries(data).forEach(([key, value]) => {
      embed.fields.push({
        name: key,
        value: String(value).substring(0, 1024),
        inline: true
      });
    });
  }
  
  await axios.post(process.env.DISCORD_WEBHOOK_URL, {
    embeds: [embed]
  });
}

/**
 * Send Slack notification
 */
async function sendSlackAlert({ type, message, data }) {
  const blocks = [
    {
      type: 'header',
      text: {
        type: 'plain_text',
        text: `🚨 YT-AutoPilot Alert: ${type}`
      }
    },
    {
      type: 'section',
      text: {
        type: 'mrkdwn',
        text: message
      }
    }
  ];
  
  if (data) {
    const fields = Object.entries(data).map(([key, value]) => ({
      type: 'mrkdwn',
      text: `*${key}:*\n${value}`
    }));
    
    blocks.push({
      type: 'section',
      fields
    });
  }
  
  await axios.post(process.env.SLACK_WEBHOOK_URL, { blocks });
}

/**
 * Send email alert (using SendGrid or similar)
 */
async function sendEmailAlert({ type, message, data }) {
  // Implement email sending logic
  // This is a placeholder - integrate with your email service
  console.log('📧 Email alert would be sent:', { type, message });
}

/**
 * Send success notification
 */
async function sendSuccessNotification({ title, videoId, videoType }) {
  await sendAlert({
    type: 'upload_success',
    message: `Successfully uploaded ${videoType} video: ${title}`,
    data: {
      videoId,
      title,
      videoType,
      url: `https://youtube.com/watch?v=${videoId}`
    }
  });
}

module.exports = {
  sendAlert,
  sendSuccessNotification
};
