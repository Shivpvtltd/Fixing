/**
 * Cloudinary Integration - Temporary Asset Storage
 */

const cloudinary = require('cloudinary').v2;

// Configure Cloudinary
cloudinary.config({
  cloud_name: process.env.CLOUDINARY_CLOUD_NAME,
  api_key: process.env.CLOUDINARY_API_KEY,
  api_secret: process.env.CLOUDINARY_API_SECRET
});

/**
 * Upload video to Cloudinary
 */
async function uploadVideo(filePath, options = {}) {
  try {
    const result = await cloudinary.uploader.upload(filePath, {
      resource_type: 'video',
      folder: 'yt-autopilot/videos',
      ...options
    });
    
    return {
      url: result.secure_url,
      publicId: result.public_id,
      duration: result.duration,
      format: result.format
    };
  } catch (error) {
    console.error('❌ Cloudinary video upload error:', error);
    throw error;
  }
}

/**
 * Upload audio to Cloudinary
 */
async function uploadAudio(filePath, options = {}) {
  try {
    const result = await cloudinary.uploader.upload(filePath, {
      resource_type: 'video', // Cloudinary treats audio as video
      folder: 'yt-autopilot/audio',
      ...options
    });
    
    return {
      url: result.secure_url,
      publicId: result.public_id,
      duration: result.duration
    };
  } catch (error) {
    console.error('❌ Cloudinary audio upload error:', error);
    throw error;
  }
}

/**
 * Upload image to Cloudinary
 */
async function uploadImage(filePath, options = {}) {
  try {
    const result = await cloudinary.uploader.upload(filePath, {
      resource_type: 'image',
      folder: 'yt-autopilot/images',
      ...options
    });
    
    return {
      url: result.secure_url,
      publicId: result.public_id,
      width: result.width,
      height: result.height
    };
  } catch (error) {
    console.error('❌ Cloudinary image upload error:', error);
    throw error;
  }
}

/**
 * Delete asset from Cloudinary
 */
async function deleteAsset(publicId) {
  try {
    await cloudinary.uploader.destroy(publicId);
    console.log('✅ Deleted from Cloudinary:', publicId);
  } catch (error) {
    console.error('❌ Cloudinary delete error:', error);
  }
}

/**
 * Delete temp assets by run ID
 */
async function deleteTempAssets(runId) {
  try {
    // Search for assets with runId prefix
    const result = await cloudinary.search
      .expression(`folder:yt-autopilot/* AND filename:${runId}`)
      .execute();
    
    for (const asset of result.resources) {
      await deleteAsset(asset.public_id);
    }
    
    console.log(`✅ Cleaned up ${result.resources.length} temp assets`);
  } catch (error) {
    console.error('❌ Cleanup error:', error);
  }
}

/**
 * Get asset info
 */
async function getAssetInfo(publicId) {
  try {
    const result = await cloudinary.api.resource(publicId);
    return result;
  } catch (error) {
    console.error('❌ Error getting asset info:', error);
    return null;
  }
}

module.exports = {
  cloudinary,
  uploadVideo,
  uploadAudio,
  uploadImage,
  deleteAsset,
  deleteTempAssets,
  getAssetInfo
};
