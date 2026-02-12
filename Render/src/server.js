/**
 * YT-AutoPilot Pro - Tier 1: Render Orchestration Server
 * 
 * Responsibilities:
 * - User authentication & Google OAuth management
 * - Scheduling & cron job triggering (4:00 PM daily)
 * - Retry logic & error handling coordination
 * - Firestore database operations
 * - Webhook management for GitHub Actions
 * - YouTube API upload coordination
 * - Backup system monitoring (5:05 PM trigger check)
 */

require('dotenv').config();
const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const cron = require('node-cron');
const winston = require('winston');
const path = require('path');
const session = require('express-session');
const passport = require('passport');

const authRoutes = require('./routes/auth');
const webhookRoutes = require('./routes/webhooks');
const statusRoutes = require('./routes/status');
const uploadRoutes = require('./routes/upload');
const { initializeFirebase } = require('./utils/firebase');
const { triggerGitHubWorkflow } = require('./utils/github');
const { checkSystemHealth } = require('./utils/health');
const { scheduleBackupCheck } = require('./utils/backup');

// Initialize logger
const logger = winston.createLogger({
  level: 'info',
  format: winston.format.combine(
    winston.format.timestamp(),
    winston.format.errors({ stack: true }),
    winston.format.json()
  ),
  transports: [
    new winston.transports.Console(),
    new winston.transports.File({ filename: 'logs/error.log', level: 'error' }),
    new winston.transports.File({ filename: 'logs/combined.log' })
  ]
});

// Initialize Express app
const app = express();
const PORT = process.env.PORT || 3000;

// Security middleware
app.use(helmet());
app.use(cors({
  origin: process.env.ALLOWED_ORIGINS?.split(',') || ['http://localhost:3000'],
  credentials: true
}));

// Session middleware (REQUIRED for Passport OAuth)
app.use(session({
  secret: process.env.SESSION_SECRET || 'yt-autopilot-secret',
  resave: false,
  saveUninitialized: false,
  cookie: {
    secure: process.env.NODE_ENV === 'production',
    httpOnly: true,
    maxAge: 24 * 60 * 60 * 1000
  }
}));

// Passport middleware
app.use(passport.initialize());
app.use(passport.session());

// Rate limiting
const limiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  max: 100,
  message: 'Too many requests from this IP'
});
app.use(limiter);

// Body parsing
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// Initialize Firebase
initializeFirebase();

// API Routes (before static files)
app.use('/auth', authRoutes);
app.use('/webhooks', webhookRoutes);
app.use('/status', statusRoutes);
app.use('/upload', uploadRoutes);

// Health check endpoint
app.get('/health', async (req, res) => {
  const health = await checkSystemHealth();
  res.status(health.status === 'healthy' ? 200 : 503).json(health);
});

// Static files
app.use(express.static(path.join(__dirname, '../public')));

// SPA catch-all route
app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, '../public/index.html'));
});

// Daily automation trigger
cron.schedule('30 10 * * *', async () => {
  logger.info('🕐 Daily automation triggered at 4:00 PM IST');
  
  try {
    const { getCurrentEpisode } = require('./utils/firestore');
    const currentEpisode = await getCurrentEpisode();
    
    logger.info(`📋 Current episode: ${currentEpisode.subCategory} - Ep ${currentEpisode.episode}`);
    
    const result = await triggerGitHubWorkflow({
      category: currentEpisode.mainCategory,
      subCategory: currentEpisode.subCategory,
      episode: currentEpisode.episode,
      episodeData: currentEpisode
    });
    
    if (result.success) {
      const { updateWorkflowStatus } = require('./utils/firestore');
      await updateWorkflowStatus({
        runId: result.runId,
        status: 'triggered',
        triggeredAt: new Date().toISOString(),
        category: currentEpisode.mainCategory,
        subCategory: currentEpisode.subCategory,
        episode: currentEpisode.episode
      });
    }
  } catch (error) {
    logger.error('❌ Daily automation error:', error);
  }
}, {
  scheduled: true,
  timezone: 'Asia/Kolkata'
});

// Backup check trigger
cron.schedule('35 11 * * *', async () => {
  logger.info('🔍 Backup check triggered');
  await scheduleBackupCheck();
}, {
  scheduled: true,
  timezone: 'Asia/Kolkata'
});

// Token refresh cron
cron.schedule('0 */6 * * *', async () => {
  logger.info('🔄 Refreshing YouTube tokens');
  try {
    const { refreshYouTubeToken } = require('./utils/youtube');
    await refreshYouTubeToken();
  } catch (error) {
    logger.error('❌ Token refresh error:', error);
  }
});

// Error handler
app.use((err, req, res, next) => {
  logger.error('Unhandled error:', err);
  res.status(500).json({
    error: 'Internal server error',
    message: process.env.NODE_ENV === 'development' ? err.message : undefined
  });
});

// Start server
app.listen(PORT, () => {
  logger.info(`🚀 Tier 1 Server running on port ${PORT}`);
  logger.info(`📅 Daily automation scheduled`);
  logger.info(`🔍 Backup monitoring active`);
});

module.exports = app;