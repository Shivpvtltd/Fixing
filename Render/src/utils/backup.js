/**
 * Backup System - Fail-safe Trigger
 */

const { getFirestore } = require('./firebase');
const { triggerGitHubWorkflow } = require('./github');
const db = getFirestore();

/**
 * Schedule backup check at 5:05 PM
 */
async function scheduleBackupCheck() {
  try {
    console.log('🔍 Running backup check...');
    
    // Check if video was uploaded today
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    
    const snapshot = await db.collection('videos')
      .where('uploadedAt', '>=', today.toISOString())
      .limit(1)
      .get();
    
    if (snapshot.empty) {
      console.log('⚠️ No video uploaded today. Triggering backup workflow...');
      
      // Get current episode
      const { getCurrentEpisode } = require('./firestore');
      const currentEpisode = await getCurrentEpisode();
      
      // Trigger backup workflow
      const result = await triggerGitHubWorkflow({
        category: currentEpisode.mainCategory,
        subCategory: currentEpisode.subCategory,
        episode: currentEpisode.episode,
        isBackup: true
      });
      
      if (result.success) {
        console.log('✅ Backup workflow triggered:', result.runId);
        
        // Mark system as using backup
        await db.collection('system').doc('backup').set({
          triggered: true,
          triggeredAt: new Date().toISOString(),
          runId: result.runId
        });
        
        // Send alert
        const { sendAlert } = require('./notifications');
        await sendAlert({
          type: 'backup_triggered',
          message: 'Backup workflow triggered due to missed upload',
          data: { runId: result.runId }
        });
      } else {
        console.error('❌ Failed to trigger backup:', result.error);
      }
    } else {
      console.log('✅ Video uploaded today. Backup not needed.');
      
      // Update backup status
      await db.collection('system').doc('backup').set({
        triggered: false,
        checkedAt: new Date().toISOString()
      });
    }
  } catch (error) {
    console.error('❌ Backup check error:', error);
  }
}

/**
 * Check if backup is needed (for manual trigger)
 */
async function isBackupNeeded() {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  
  const snapshot = await db.collection('videos')
    .where('uploadedAt', '>=', today.toISOString())
    .limit(1)
    .get();
  
  return snapshot.empty;
}

module.exports = {
  scheduleBackupCheck,
  isBackupNeeded
};
