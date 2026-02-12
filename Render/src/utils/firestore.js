/**
 * Firestore Database Operations
 */

const { getFirestore } = require('./firebase');
const db = getFirestore();

// Collection references
const collections = {
  users: db.collection('users'),
  workflows: db.collection('workflows'),
  videos: db.collection('videos'),
  episodes: db.collection('episodes'),
  categories: db.collection('categories'),
  system: db.collection('system'),
  usedAssets: db.collection('used_assets'),
  analytics: db.collection('analytics')
};

// User token operations
async function saveUserTokens(userId, data) {
  await collections.users.doc(userId).set(data, { merge: true });
}

async function getUserTokens(userId) {
  const doc = await collections.users.doc(userId).get();
  return doc.exists ? doc.data() : null;
}

// Workflow status operations
async function updateWorkflowStatus(data) {
  const { runId, ...statusData } = data;
  await collections.workflows.doc(runId).set(statusData, { merge: true });
}

async function getWorkflowStatus(runId) {
  const doc = await collections.workflows.doc(runId).get();
  return doc.exists ? { runId, ...doc.data() } : null;
}

async function getProcessingQueue() {
  const snapshot = await collections.workflows
    .where('status', 'in', ['triggered', 'script_ready', 'audio_ready', 'assets_ready', 'video_rendering'])
    .orderBy('updatedAt', 'desc')
    .limit(20)
    .get();
  
  return snapshot.docs.map(doc => ({ runId: doc.id, ...doc.data() }));
}

// Episode management
async function getCurrentEpisode() {
  const doc = await collections.system.doc('current_episode').get();
  
  if (!doc.exists) {
    // Initialize with first episode
    const initialData = {
      mainCategory: 'Human Psychology & Behavior',
      subCategory: 'Dark Psychology',
      episode: 1,
      totalEpisodesInSubCategory: 10,
      lastUpdated: new Date().toISOString()
    };
    await collections.system.doc('current_episode').set(initialData);
    return initialData;
  }
  
  return doc.data();
}

async function updateEpisodeCounter({ mainCategory, subCategory, episode }) {
  const currentRef = collections.system.doc('current_episode');
  const current = await currentRef.get();
  const data = current.data();
  
  // Increment episode
  let nextEpisode = episode + 1;
  let nextSubCategory = subCategory;
  let nextMainCategory = mainCategory;
  
  // Check if sub-category is complete
  if (nextEpisode > data.totalEpisodesInSubCategory) {
    nextEpisode = 1;
    
    // Get next sub-category
    const subCategories = await getSubCategories(mainCategory);
    const currentIndex = subCategories.findIndex(s => s.name === subCategory);
    
    if (currentIndex < subCategories.length - 1) {
      // Move to next sub-category
      nextSubCategory = subCategories[currentIndex + 1].name;
    } else {
      // Move to next main category
      const mainCategories = await getMainCategories();
      const mainIndex = mainCategories.findIndex(m => m.name === mainCategory);
      
      if (mainIndex < mainCategories.length - 1) {
        nextMainCategory = mainCategories[mainIndex + 1].name;
        const newSubCats = await getSubCategories(nextMainCategory);
        nextSubCategory = newSubCats[0].name;
      } else {
        // Cycle back to first category
        nextMainCategory = mainCategories[0].name;
        const firstSubCats = await getSubCategories(nextMainCategory);
        nextSubCategory = firstSubCats[0].name;
      }
    }
  }
  
  await currentRef.update({
    mainCategory: nextMainCategory,
    subCategory: nextSubCategory,
    episode: nextEpisode,
    lastUpdated: new Date().toISOString()
  });
  
  // Also update category progress
  await updateCategoryProgress(mainCategory, subCategory, episode);
}

async function getSubCategories(mainCategory) {
  const snapshot = await collections.categories
    .where('mainCategory', '==', mainCategory)
    .orderBy('order')
    .get();
  
  return snapshot.docs.map(doc => doc.data());
}

async function getMainCategories() {
  const snapshot = await collections.categories
    .where('type', '==', 'main')
    .orderBy('order')
    .get();
  
  return snapshot.docs.map(doc => doc.data());
}

async function updateCategoryProgress(mainCategory, subCategory, episode) {
  const progressRef = collections.episodes.doc(`${mainCategory}_${subCategory}`);
  
  await progressRef.set({
    mainCategory,
    subCategory,
    lastEpisode: episode,
    completedAt: new Date().toISOString()
  }, { merge: true });
}

async function getCategoryProgress() {
  const snapshot = await collections.episodes.get();
  
  const progress = {};
  snapshot.docs.forEach(doc => {
    const data = doc.data();
    if (!progress[data.mainCategory]) {
      progress[data.mainCategory] = {
        name: data.mainCategory,
        subCategories: [],
        episodesCompleted: 0
      };
    }
    progress[data.mainCategory].subCategories.push({
      name: data.subCategory,
      lastEpisode: data.lastEpisode,
      completedAt: data.completedAt
    });
    progress[data.mainCategory].episodesCompleted += data.lastEpisode || 0;
  });
  
  return Object.values(progress);
}

// Video metadata
async function saveVideoMetadata(data) {
  const docRef = collections.videos.doc();
  await docRef.set({
    ...data,
    createdAt: new Date().toISOString()
  });
  return docRef.id;
}

async function getRecentVideos(limit = 10) {
  const snapshot = await collections.videos
    .orderBy('uploadedAt', 'desc')
    .limit(limit)
    .get();
  
  return snapshot.docs.map(doc => ({ id: doc.id, ...doc.data() }));
}

// Used assets tracking (for duplicate prevention)
async function checkDuplicateHash(md5Hash) {
  const doc = await collections.usedAssets.doc(md5Hash).get();
  
  if (!doc.exists) return false;
  
  const data = doc.data();
  const maxAllowed = data.maxAllowed || 3;
  
  return data.usageCount >= maxAllowed;
}

async function saveAssetHash(md5Hash, data) {
  const ref = collections.usedAssets.doc(md5Hash);
  const doc = await ref.get();
  
  if (doc.exists) {
    await ref.update({
      usageCount: admin.firestore.FieldValue.increment(1),
      usedIn: admin.firestore.FieldValue.arrayUnion({
        date: new Date().toISOString(),
        ...data
      })
    });
  } else {
    await ref.set({
      md5Hash,
      usageCount: 1,
      maxAllowed: 3,
      usedIn: [{
        date: new Date().toISOString(),
        ...data
      }]
    });
  }
}

// System stats
async function getSystemStats() {
  const [totalVideos, totalWorkflows, successCount, failureCount] = await Promise.all([
    collections.videos.count().get(),
    collections.workflows.count().get(),
    collections.workflows.where('status', '==', 'completed').count().get(),
    collections.workflows.where('status', '==', 'failed').count().get()
  ]);
  
  return {
    totalVideos: totalVideos.data().count,
    totalWorkflows: totalWorkflows.data().count,
    successfulRuns: successCount.data().count,
    failedRuns: failureCount.data().count,
    successRate: totalWorkflows.data().count > 0 
      ? ((successCount.data().count / totalWorkflows.data().count) * 100).toFixed(2) + '%'
      : '0%'
  };
}

async function getDailyStats(days = 7) {
  const stats = [];
  const now = new Date();
  
  for (let i = 0; i < days; i++) {
    const date = new Date(now);
    date.setDate(date.getDate() - i);
    const dateStr = date.toISOString().split('T')[0];
    
    const startOfDay = new Date(dateStr);
    const endOfDay = new Date(dateStr);
    endOfDay.setDate(endOfDay.getDate() + 1);
    
    const [completed, failed] = await Promise.all([
      collections.workflows
        .where('status', '==', 'completed')
        .where('completedAt', '>=', startOfDay.toISOString())
        .where('completedAt', '<', endOfDay.toISOString())
        .count()
        .get(),
      collections.workflows
        .where('status', '==', 'failed')
        .where('failedAt', '>=', startOfDay.toISOString())
        .where('failedAt', '<', endOfDay.toISOString())
        .count()
        .get()
    ]);
    
    stats.push({
      date: dateStr,
      completed: completed.data().count,
      failed: failed.data().count
    });
  }
  
  return stats.reverse();
}

module.exports = {
  collections,
  saveUserTokens,
  getUserTokens,
  updateWorkflowStatus,
  getWorkflowStatus,
  getProcessingQueue,
  getCurrentEpisode,
  updateEpisodeCounter,
  getSubCategories,
  getMainCategories,
  getCategoryProgress,
  saveVideoMetadata,
  getRecentVideos,
  checkDuplicateHash,
  saveAssetHash,
  getSystemStats,
  getDailyStats
};
