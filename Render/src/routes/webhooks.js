/**
 * Webhook Routes - GitHub Actions Communication
 */

const express = require('express');
const crypto = require('crypto');
const { 
  updateWorkflowStatus, 
  saveVideoMetadata,
  updateEpisodeCounter,
  getCurrentEpisode 
} = require('../utils/firestore');
const { uploadToYouTube } = require('../utils/youtube');
const { deleteTempAssets } = require('../utils/cloudinary');

const router = express.Router();

// Verify GitHub webhook signature
const verifyGitHubSignature = (payload, signature) => {
  const hmac = crypto.createHmac('sha256', process.env.GITHUB_WEBHOOK_SECRET);
  const digest = 'sha256=' + hmac.update(payload).digest('hex');
  return crypto.timingSafeEqual(Buffer.from(signature), Buffer.from(digest));
};

// Main GitHub Actions webhook
router.post('/github-actions', async (req, res) => {
  try {
    const signature = req.headers['x-hub-signature-256'];
    const payload = JSON.stringify(req.body);
    
    // Verify signature
    if (!verifyGitHubSignature(payload, signature)) {
      return res.status(401).json({ error: 'Invalid signature' });
    }
    
    const { action, data } = req.body;
    
    console.log(`📥 Received GitHub Actions webhook: ${action}`);
    
    switch (action) {
      case 'script_generated':
        await handleScriptGenerated(data);
        break;
        
      case 'audio_generated':
        await handleAudioGenerated(data);
        break;
        
      case 'assets_downloaded':
        await handleAssetsDownloaded(data);
        break;
        
      case 'video_rendered':
        await handleVideoRendered(data);
        break;
        
      case 'thumbnail_generated':
        await handleThumbnailGenerated(data);
        break;
        
      case 'upload_ready':
        await handleUploadReady(data);
        break;
        
      case 'processing_complete':
        await handleProcessingComplete(data);
        break;
        
      case 'processing_failed':
        await handleProcessingFailed(data);
        break;
        
      default:
        console.log(`⚠️ Unknown action: ${action}`);
    }
    
    res.json({ received: true });
  } catch (error) {
    console.error('❌ Webhook error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Handle script generation completion
async function handleScriptGenerated(data) {
  console.log('📝 Script generated:', data.title);
  
  await updateWorkflowStatus({
    runId: data.runId,
    status: 'script_ready',
    scriptData: {
      title: data.title,
      wordCount: data.wordCount,
      estimatedDuration: data.estimatedDuration,
      sceneCount: data.sceneBreakdown?.length
    },
    updatedAt: new Date().toISOString()
  });
}

// Handle audio generation completion
async function handleAudioGenerated(data) {
  console.log('🎵 Audio generated:', data.duration);
  
  await updateWorkflowStatus({
    runId: data.runId,
    status: 'audio_ready',
    audioData: {
      duration: data.duration,
      url: data.audioUrl
    },
    updatedAt: new Date().toISOString()
  });
}

// Handle assets download completion
async function handleAssetsDownloaded(data) {
  console.log('🎬 Assets downloaded:', data.clipCount, 'clips');
  
  await updateWorkflowStatus({
    runId: data.runId,
    status: 'assets_ready',
    assetsData: {
      clipCount: data.clipCount,
      totalDuration: data.totalDuration,
      clips: data.clips
    },
    updatedAt: new Date().toISOString()
  });
}

// Handle video rendering completion
async function handleVideoRendered(data) {
  console.log('🎥 Video rendered:', data.videoType);
  
  await updateWorkflowStatus({
    runId: data.runId,
    status: data.videoType === 'long' ? 'long_video_ready' : 'short_video_ready',
    videoData: {
      type: data.videoType,
      url: data.videoUrl,
      duration: data.duration,
      resolution: data.resolution
    },
    updatedAt: new Date().toISOString()
  });
}

// Handle thumbnail generation
async function handleThumbnailGenerated(data) {
  console.log('🖼️ Thumbnail generated');
  
  await updateWorkflowStatus({
    runId: data.runId,
    status: 'thumbnail_ready',
    thumbnailData: {
      url: data.thumbnailUrl,
      alternativeUrl: data.alternativeUrl
    },
    updatedAt: new Date().toISOString()
  });
}

// Handle upload ready signal
async function handleUploadReady(data) {
  console.log('⬆️ Upload ready for:', data.videoType);
  
  try {
    // Upload to YouTube
    const uploadResult = await uploadToYouTube({
      videoUrl: data.videoUrl,
      thumbnailUrl: data.thumbnailUrl,
      metadata: data.metadata,
      videoType: data.videoType
    });
    
    // Save metadata
    await saveVideoMetadata({
      runId: data.runId,
      youtubeVideoId: uploadResult.videoId,
      videoType: data.videoType,
      metadata: data.metadata,
      uploadedAt: new Date().toISOString()
    });
    
    // Update workflow status
    await updateWorkflowStatus({
      runId: data.runId,
      status: data.videoType === 'long' ? 'long_uploaded' : 'short_uploaded',
      youtubeData: {
        videoId: uploadResult.videoId,
        url: `https://youtube.com/watch?v=${uploadResult.videoId}`
      },
      updatedAt: new Date().toISOString()
    });
    
    console.log('✅ Uploaded to YouTube:', uploadResult.videoId);
  } catch (error) {
    console.error('❌ YouTube upload failed:', error);
    throw error;
  }
}

// Handle processing completion
async function handleProcessingComplete(data) {
  console.log('✅ Processing complete for run:', data.runId);
  
  // Update workflow status
  await updateWorkflowStatus({
    runId: data.runId,
    status: 'completed',
    completedAt: new Date().toISOString(),
    finalData: data
  });
  
  // Increment episode counter
  await updateEpisodeCounter({
    mainCategory: data.mainCategory,
    subCategory: data.subCategory,
    episode: data.episode
  });
  
  // Cleanup temp assets
  await deleteTempAssets(data.runId);
  
  // Mark system as healthy
  const { markSystemHealthy } = require('../utils/health');
  await markSystemHealthy();
  
  console.log('🎉 Episode', data.episode, 'completed successfully!');
}

// Handle processing failure
async function handleProcessingFailed(data) {
  console.error('❌ Processing failed:', data.error);
  
  await updateWorkflowStatus({
    runId: data.runId,
    status: 'failed',
    error: data.error,
    failedAt: new Date().toISOString(),
    phase: data.phase
  });
  
  // Trigger retry if attempts < 4
  if (data.attempt < 4) {
    console.log(`🔄 Scheduling retry ${data.attempt}/4 in ${data.retryDelay} minutes`);
    
    setTimeout(async () => {
      const { triggerGitHubWorkflow } = require('../utils/github');
      await triggerGitHubWorkflow({
        runId: data.runId,
        category: data.mainCategory,
        subCategory: data.subCategory,
        episode: data.episode,
        attempt: data.attempt + 1,
        isRetry: true
      });
    }, data.retryDelay * 60 * 1000);
  } else {
    console.error('❌ Max retries exceeded. Manual intervention required.');
    
    // Send alert (implement notification system)
    const { sendAlert } = require('../utils/notifications');
    await sendAlert({
      type: 'processing_failed',
      message: `Max retries exceeded for run ${data.runId}`,
      data
    });
  }
}

// Health ping from GitHub Actions
router.post('/health-ping', async (req, res) => {
  const { runId, phase, timestamp } = req.body;
  
  await updateWorkflowStatus({
    runId,
    lastPing: timestamp,
    currentPhase: phase,
    updatedAt: new Date().toISOString()
  });
  
  res.json({ received: true });
});

module.exports = router;
