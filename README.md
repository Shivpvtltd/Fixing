# YT-AutoPilot Pro 🎬

Fully Autonomous YouTube Content Generation Ecosystem for Hindi-Speaking Indian Audiences

## 🎯 System Overview

YT-AutoPilot Pro is a 3-Tier distributed system that automatically creates, edits, and publishes high-quality educational YouTube content exposing hidden truths about human psychology, history, politics, business, and society.

**Core Philosophy:** Every video provides "Aha!" moments - insights that change how viewers see the world.

## 🏗️ Three-Tier Architecture

### Tier 1: Render (Lightweight Orchestration)
- **Resources:** 512MB RAM, Node.js
- **Responsibilities:**
  - User authentication & Google OAuth
  - Scheduling & cron job triggering (4:00 PM daily)
  - Retry logic & error handling
  - Firestore database operations
  - YouTube API upload coordination

### Tier 2: GitHub Actions (Heavy Processing)
- **Resources:** Ubuntu latest, 2000+ mins/month
- **Responsibilities:**
  - AI script generation (Gemini 2.5 Pro)
  - Text-to-Speech synthesis (Bark)
  - Stock footage acquisition (Pexels API)
  - Video editing & rendering (FFmpeg)
  - Thumbnail generation (Stable Diffusion)
  - Caption generation (Vosk Hindi model)

### Tier 3: Cloud Infrastructure
- **Firebase Firestore:** Metadata, configs, status tracking
- **Cloudinary:** Temporary video/audio/asset storage
- **YouTube Data API v3:** Content publishing

## 📁 Project Structure

```
yt-autopilot-pro/
├── tier-1-render/          # Node.js orchestration server
│   ├── src/               # Main server code
│   ├── config/            # Configuration files
│   ├── middleware/        # Auth & validation
│   └── utils/             # Helper functions
├── tier-2-github-actions/  # Processing workflows
│   ├── workflows/         # YAML workflow files
│   ├── scripts/           # Python processing scripts
│   └── templates/         # Asset templates
├── tier-3-cloud/          # Cloud configurations
│   ├── firebase/          # Firestore schemas & rules
│   └── cloudinary/        # Upload presets
└── shared-configs/        # Shared configurations
    ├── categories/        # 8 categories + 32 sub-categories
    ├── prompts/           # AI prompts
    └── tools/             # Tool configurations
```

## 🚀 Quick Start

### Prerequisites
- Node.js 18+
- Python 3.9+
- FFmpeg 5.0+
- Firebase project
- Google Cloud project with YouTube API enabled

### Environment Setup

1. **Clone and navigate:**
```bash
cd yt-autopilot-pro
```

2. **Install Tier 1 dependencies:**
```bash
cd tier-1-render
npm install
cd ..
```

3. **Install Tier 2 Python dependencies:**
```bash
pip install -r tier-2-github-actions/scripts/requirements.txt
```

4. **Configure environment variables:**
```bash
cp tier-1-render/.env.example tier-1-render/.env
# Edit .env with your API keys
```

5. **Deploy to Render:**
- Connect GitHub repo to Render
- Set environment variables in Render dashboard
- Deploy as Web Service

6. **Configure GitHub Actions:**
- Add repository secrets (GEMINI_API_KEY, etc.)
- Workflows will trigger automatically

## 📊 Content Architecture

### 8 Main Categories → 32 Sub-Categories

1. **मानव मनोविज्ञान और व्यवहार** (Human Psychology)
   - डार्क साइकोलॉजी, लाइफ हैक्स, व्यवहार मनोविज्ञान, बॉडी लैंग्वेज

2. **इतिहास की छुपी सच्चाई** (Hidden History)
   - अनकही कहानियां, ऐतिहासिक षड्यंत्र, राजाओं की कहानियां

3. **राजनीति का खेल** (Politics Decoded)
   - वोट बैंक साइकोलॉजी, स्कीमों का मकसद, नेताओं की ट्रिक्स

4. **बिजनेस की बुनियाद** (Business Fundamentals)
   - बिजनेसमैन माइंडसेट, सिस्टम बिल्डिंग, पैसे का काम

5. **स्टडी सिस्टम रिव्यू** (Education Exposed)
   - पुरानी पढ़ाई, स्कूल vs रियल लाइफ, सक्सेस की पढ़ाई

6. **समाज का सच** (Society Reality)
   - गरीबी का चक्र, अमीर समाज के रहस्य, सोशल क्लास

7. **कम्युनिकेशन मास्टरी** (Communication)
   - प्रेजेंटेशन, बोलने की कला, प्रभावशाली लेखन

8. **इंसानी जिंदगी की हकीकत** (Life Reality)
   - सक्सेस का झूठ, रिश्तों का बाजार, जीने का तरीका

## ⏰ Daily Automation Schedule (IST)

| Time | Phase | Description |
|------|-------|-------------|
| 4:00 PM | Trigger | Cron job activates, checks Firestore |
| 4:00:30 PM | Content Gen | Gemini generates script |
| 4:15 PM | Audio | Bark TTS generates voice |
| 4:35 PM | Visuals | Pexels API downloads footage |
| 4:50 PM | Thumbnail | Stable Diffusion generates thumbnail |
| 5:00 PM | Editing | FFmpeg assembles video |
| 5:00 PM | Upload | Long video uploaded to YouTube |
| 5:30 PM | Short Upload | Short version uploaded |
| 5:35 PM | Cleanup | Temp files deleted |
| 5:05 PM (next day) | Backup | Fail-safe backup trigger |

## 🛠️ Technology Stack

| Component | Technology |
|-----------|-----------|
| Frontend | HTML5, CSS3, Vanilla JS |
| Backend | Node.js, Express |
| Script AI | Gemini 2.5 Pro |
| TTS Engine | Bark (suno/bark) |
| Video Editing | FFmpeg |
| Thumbnails | Stable Diffusion XL |
| Captions | Vosk (Hindi model) |
| Stock Media | Pexels API |
| Storage | Cloudinary + Firebase |
| Database | Firebase Firestore |
| Auth | Google OAuth 2.0 |

## 🛡️ Quality Gates

All videos must pass:
1. ✅ Duration Match (±2 seconds)
2. ✅ Resolution Check (1920x1080 or 1080x1920)
3. ✅ Frame Rate (30fps constant)
4. ✅ Audio Sync (100% match)
5. ✅ Caption Position (center alignment)
6. ✅ File Integrity (no corruption)
7. ✅ Thumbnail Quality (1280x720, <2MB)

## 📈 Success Metrics

- **Monthly Videos:** 60-65 (30 long + 30-35 shorts)
- **Success Rate:** >95%
- **Processing Time:** 35-45 minutes per video pair
- **GitHub Actions:** Within free tier (2000 mins)

## 🔧 Configuration

See `shared-configs/` for:
- Category definitions and metadata
- AI prompts for Gemini, Bark, Stable Diffusion
- FFmpeg presets and encoding settings
- Tool-specific configurations

## 🚨 Error Handling

- **Retry Logic:** Exponential backoff (2min → 5min → 10min)
- **Fallback Systems:** Cloudinary → Firebase, Bark → gTTS
- **Backup Trigger:** Auto-starts at 5:05 PM if main fails
- **Monitoring:** Real-time Firestore listeners

## 📄 License

MIT License - Feel free to modify and distribute.

## 🤝 Contributing

This is a production-ready system. For modifications:
1. Fork the repository
2. Create feature branch
3. Test thoroughly
4. Submit pull request

---

**Ready to automate your YouTube channel?** Deploy and let the system work for you! 🎬✨
# Fixing
