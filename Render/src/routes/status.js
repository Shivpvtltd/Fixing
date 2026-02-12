/**
 * Status Routes - System Monitoring & Analytics
 */

const express = require('express');
const { 
  getWorkflowStatus, 
  getSystemStats,
  getRecentVideos,
  getCategoryProgress 
} = require('../utils/firestore');

const router = express.Router();

// Get current system status
router.get('/system', async (req, res) => {
  try {
    const stats = await getSystemStats();
    const recentVideos = await getRecentVideos(5);
    
    res.json({
      status: 'healthy',
      timestamp: new Date().toISOString(),
      stats,
      recentVideos,
      nextScheduledRun: getNextRunTime()
    });
  } catch (error) {
    res.status(500).json({
      status: 'error',
      error: error.message
    });
  }
});

// Get workflow status by run ID
router.get('/workflow/:runId', async (req, res) => {
  try {
    const { runId } = req.params;
    const status = await getWorkflowStatus(runId);
    
    if (!status) {
      return res.status(404).json({ error: 'Workflow not found' });
    }
    
    res.json(status);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Get category progress
router.get('/categories', async (req, res) => {
  try {
    const progress = await getCategoryProgress();
    
    res.json({
      categories: progress,
      totalEpisodes: progress.reduce((sum, cat) => sum + cat.episodesCompleted, 0),
      lastUpdated: new Date().toISOString()
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Get recent videos
router.get('/videos', async (req, res) => {
  try {
    const limit = parseInt(req.query.limit) || 10;
    const videos = await getRecentVideos(limit);
    
    res.json({
      videos,
      count: videos.length
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Get daily stats
router.get('/stats/daily', async (req, res) => {
  try {
    const days = parseInt(req.query.days) || 7;
    const { getDailyStats } = require('../utils/firestore');
    const stats = await getDailyStats(days);
    
    res.json({
      period: `${days} days`,
      stats
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Get YouTube analytics
router.get('/analytics/youtube', async (req, res) => {
  try {
    const { getYouTubeAnalytics } = require('../utils/youtube');
    const analytics = await getYouTubeAnalytics();
    
    res.json(analytics);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Get processing queue
router.get('/queue', async (req, res) => {
  try {
    const { getProcessingQueue } = require('../utils/firestore');
    const queue = await getProcessingQueue();
    
    res.json({
      queue,
      pendingCount: queue.filter(q => q.status === 'pending').length,
      processingCount: queue.filter(q => q.status === 'processing').length
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Helper function to get next scheduled run time
function getNextRunTime() {
  const now = new Date();
  const next = new Date();
  next.setUTCHours(10, 30, 0, 0); // 4:00 PM IST = 10:30 AM UTC
  
  if (next <= now) {
    next.setDate(next.getDate() + 1);
  }
  
  return next.toISOString();
}

module.exports = router;
