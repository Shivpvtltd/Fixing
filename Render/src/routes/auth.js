/**
 * Authentication Routes - Google OAuth & YouTube API
 */

const express = require('express');
const passport = require('passport');
const GoogleStrategy = require('passport-google-oauth20').Strategy;
const jwt = require('jsonwebtoken');
const { saveUserTokens, getUserTokens } = require('../utils/firestore');

const router = express.Router();

// Passport Google OAuth configuration
passport.use(new GoogleStrategy({
  clientID: process.env.YOUTUBE_CLIENT_ID,
  clientSecret: process.env.YOUTUBE_CLIENT_SECRET,
  callbackURL: `${process.env.BASE_URL}/auth/youtube/callback`,
  scope: [
    'profile',
    'email',
    'https://www.googleapis.com/auth/youtube.upload',
    'https://www.googleapis.com/auth/youtube.readonly'
  ]
}, async (accessToken, refreshToken, profile, done) => {
  try {
    const userData = {
      googleId: profile.id,
      email: profile.emails[0].value,
      displayName: profile.displayName,
      accessToken,
      refreshToken,
      updatedAt: new Date().toISOString()
    };
    
    // Save to Firestore
    await saveUserTokens(profile.id, userData);
    
    return done(null, userData);
  } catch (error) {
    return done(error, null);
  }
}));

passport.serializeUser((user, done) => {
  done(null, user.googleId);
});

passport.deserializeUser(async (id, done) => {
  try {
    const user = await getUserTokens(id);
    done(null, user);
  } catch (error) {
    done(error, null);
  }
});

// Initialize passport
router.use(passport.initialize());

// YouTube Auth URL
router.get('/youtube', passport.authenticate('google', {
  accessType: 'offline',
  prompt: 'consent',
  scope: [
    'profile',
    'email',
    'https://www.googleapis.com/auth/youtube.upload',
    'https://www.googleapis.com/auth/youtube.readonly'
  ]
}));

// YouTube Auth Callback
router.get('/youtube/callback',
  passport.authenticate('google', { failureRedirect: '/auth/failed' }),
  async (req, res) => {
    try {
      // Generate JWT for session management
      const token = jwt.sign(
        { 
          userId: req.user.googleId,
          email: req.user.email 
        },
        process.env.JWT_SECRET,
        { expiresIn: '7d' }
      );
      
      // Redirect to frontend with token
      res.redirect(`/?token=${token}`);
    } catch (error) {
      console.error('Auth callback error:', error);
      res.redirect('/auth/failed');
    }
  }
);

// Auth failed
router.get('/failed', (req, res) => {
  res.status(401).json({
    error: 'Authentication failed',
    message: 'Could not authenticate with YouTube'
  });
});

// Verify token
router.post('/verify', async (req, res) => {
  try {
    const { token } = req.body;
    
    if (!token) {
      return res.status(400).json({ error: 'Token required' });
    }
    
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    const userTokens = await getUserTokens(decoded.userId);
    
    if (!userTokens) {
      return res.status(404).json({ error: 'User not found' });
    }
    
    res.json({
      valid: true,
      user: {
        userId: decoded.userId,
        email: decoded.email,
        displayName: userTokens.displayName
      }
    });
  } catch (error) {
    res.status(401).json({
      valid: false,
      error: 'Invalid token'
    });
  }
});

// Refresh YouTube token
router.post('/refresh', async (req, res) => {
  try {
    const { userId } = req.body;
    const { refreshYouTubeToken } = require('../utils/youtube');
    
    const result = await refreshYouTubeToken(userId);
    
    res.json({
      success: true,
      message: 'Token refreshed successfully',
      expiresIn: result.expiresIn
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

// Logout
router.post('/logout', (req, res) => {
  res.json({ success: true, message: 'Logged out successfully' });
});

module.exports = router;
