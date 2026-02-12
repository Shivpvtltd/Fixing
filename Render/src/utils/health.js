/**
 * System Health Monitoring
 */

const { getFirestore } = require('./firebase');
const db = getFirestore();

/**
 * Check overall system health
 */
async function checkSystemHealth() {
  const checks = await Promise.all([
    checkFirebaseConnection(),
    checkYouTubeAuth(),
    checkGitHubConnection(),
    checkRecentActivity()
  ]);
  
  const allHealthy = checks.every(c => c.healthy);
  
  return {
    status: allHealthy ? 'healthy' : 'degraded',
    timestamp: new Date().toISOString(),
    checks: {
      firebase: checks[0],
      youtube: checks[1],
      github: checks[2],
      activity: checks[3]
    }
  };
}

/**
 * Check Firebase connection
 */
async function checkFirebaseConnection() {
  try {
    await db.collection('system').doc('health').get();
    return { healthy: true, message: 'Connected' };
  } catch (error) {
    return { healthy: false, message: error.message };
  }
}

/**
 * Check YouTube authentication
 */
async function checkYouTubeAuth() {
  try {
    const { getUserTokens } = require('./firestore');
    const tokens = await getUserTokens('default');
    
    if (!tokens || !tokens.refreshToken) {
      return { healthy: false, message: 'No refresh token' };
    }
    
    // Check if token is expired
    if (tokens.expiryDate && new Date(tokens.expiryDate) < new Date()) {
      return { healthy: true, message: 'Token expired (will refresh)', warning: true };
    }
    
    return { healthy: true, message: 'Authenticated' };
  } catch (error) {
    return { healthy: false, message: error.message };
  }
}

/**
 * Check GitHub connection
 */
async function checkGitHubConnection() {
  try {
    const axios = require('axios');
    
    await axios.get('https://api.github.com/rate_limit', {
      headers: {
        'Authorization': `token ${process.env.GITHUB_TOKEN}`
      }
    });
    
    return { healthy: true, message: 'Connected' };
  } catch (error) {
    return { healthy: false, message: error.message };
  }
}

/**
 * Check recent activity
 */
async function checkRecentActivity() {
  try {
    const fivePM = new Date();
    fivePM.setHours(17, 0, 0, 0);
    
    const doc = await db.collection('system').doc('last_activity').get();
    
    if (!doc.exists) {
      return { healthy: true, message: 'No activity recorded yet' };
    }
    
    const lastActivity = new Date(doc.data().timestamp);
    
    if (lastActivity < fivePM && new Date() > fivePM) {
      return { 
        healthy: false, 
        message: 'No activity since 5 PM',
        lastActivity: lastActivity.toISOString()
      };
    }
    
    return { 
      healthy: true, 
      message: 'Activity normal',
      lastActivity: lastActivity.toISOString()
    };
  } catch (error) {
    return { healthy: false, message: error.message };
  }
}

/**
 * Mark system as healthy
 */
async function markSystemHealthy() {
  await db.collection('system').doc('last_activity').set({
    timestamp: new Date().toISOString(),
    status: 'healthy'
  });
}

module.exports = {
  checkSystemHealth,
  markSystemHealthy
};
