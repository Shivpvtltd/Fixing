/**
 * Upload Routes - Manual Upload & Resumable Uploads
 */

const express = require('express');
const multer = require('multer');
const path = require('path');
const fs = require('fs-extra');
const { uploadToYouTube, resumableUpload } = require('../utils/youtube');
const { saveVideoMetadata } = require('../utils/firestore');

const router = express.Router();

// Configure multer for temporary storage
const storage = multer.diskStorage({
  destination: (req, file, cb) => {
    const uploadDir = path.join(__dirname, '../../temp/uploads');
    fs.ensureDirSync(uploadDir);
    cb(null, uploadDir);
  },
  filename: (req, file, cb) => {
    const uniqueSuffix = Date.now() + '-' + Math.round(Math.random() * 1E9);
    cb(null, file.fieldname + '-' + uniqueSuffix + path.extname(file.originalname));
  }
});

const upload = multer({ 
  storage,
  limits: { fileSize: 2 * 1024 * 1024 * 1024 }, // 2GB limit
  fileFilter: (req, file, cb) => {
    const allowedTypes = ['video/mp4', 'video/quicktime', 'video/x-msvideo'];
    if (allowedTypes.includes(file.mimetype)) {
      cb(null, true);
    } else {
      cb(new Error('Invalid file type. Only MP4, MOV, AVI allowed.'));
    }
  }
});

// Manual video upload endpoint
router.post('/manual', upload.single('video'), async (req, res) => {
  try {
    if (!req.file) {
      return res.status(400).json({ error: 'No video file provided' });
    }
    
    const {
      title,
      description,
      tags,
      categoryId = '27', // Education
      privacyStatus = 'private',
      videoType = 'long'
    } = req.body;
    
    if (!title || !description) {
      return res.status(400).json({ 
        error: 'Title and description are required' 
      });
    }
    
    console.log('📤 Manual upload started:', title);
    
    // Upload to YouTube
    const result = await uploadToYouTube({
      videoPath: req.file.path,
      metadata: {
        title,
        description,
        tags: tags ? tags.split(',').map(t => t.trim()) : [],
        categoryId,
        privacyStatus
      },
      videoType
    });
    
    // Save metadata
    await saveVideoMetadata({
      videoType,
      youtubeVideoId: result.videoId,
      metadata: {
        title,
        description,
        tags
      },
      uploadedAt: new Date().toISOString(),
      isManual: true
    });
    
    // Cleanup temp file
    await fs.remove(req.file.path);
    
    res.json({
      success: true,
      videoId: result.videoId,
      url: `https://youtube.com/watch?v=${result.videoId}`,
      message: 'Video uploaded successfully'
    });
    
  } catch (error) {
    // Cleanup on error
    if (req.file) {
      await fs.remove(req.file.path).catch(() => {});
    }
    
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

// Resumable upload status check
router.get('/resumable/:uploadId', async (req, res) => {
  try {
    const { uploadId } = req.params;
    const { getResumableUploadStatus } = require('../utils/youtube');
    
    const status = await getResumableUploadStatus(uploadId);
    
    res.json(status);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Retry failed upload
router.post('/retry/:runId', async (req, res) => {
  try {
    const { runId } = req.params;
    const { getWorkflowStatus } = require('../utils/firestore');
    
    const workflow = await getWorkflowStatus(runId);
    
    if (!workflow) {
      return res.status(404).json({ error: 'Workflow not found' });
    }
    
    if (workflow.status !== 'failed') {
      return res.status(400).json({ 
        error: 'Can only retry failed workflows' 
      });
    }
    
    // Trigger retry
    const { triggerGitHubWorkflow } = require('../utils/github');
    await triggerGitHubWorkflow({
      runId,
      category: workflow.category,
      subCategory: workflow.subCategory,
      episode: workflow.episode,
      isRetry: true,
      attempt: (workflow.attempt || 1) + 1
    });
    
    res.json({
      success: true,
      message: 'Retry triggered successfully'
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Get upload progress
router.get('/progress/:runId', async (req, res) => {
  try {
    const { runId } = req.params;
    const { getWorkflowStatus } = require('../utils/firestore');
    
    const workflow = await getWorkflowStatus(runId);
    
    if (!workflow) {
      return res.status(404).json({ error: 'Workflow not found' });
    }
    
    res.json({
      runId,
      status: workflow.status,
      progress: calculateProgress(workflow.status),
      currentPhase: workflow.currentPhase,
      updatedAt: workflow.updatedAt
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Helper to calculate progress percentage
function calculateProgress(status) {
  const progressMap = {
    'triggered': 5,
    'script_ready': 15,
    'audio_ready': 30,
    'assets_ready': 45,
    'thumbnail_ready': 55,
    'long_video_ready': 70,
    'long_uploaded': 80,
    'short_video_ready': 85,
    'short_uploaded': 95,
    'completed': 100,
    'failed': 0
  };
  
  return progressMap[status] || 0;
}

module.exports = router;
