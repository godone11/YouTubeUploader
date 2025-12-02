# 🎥 YouTube Uploader

A clean, dedicated desktop application for uploading videos to YouTube with OAuth authentication.

## ✨ Features

- **OAuth Authentication** - Secure Google OAuth 2.0 authentication
- **Full Upload Control** - Title, description, tags, privacy settings
- **Upload History** - Track all your uploads with timestamps and status
- **Dark/Light Mode** - Toggle between themes instantly
- **Progress Tracking** - Real-time upload progress
- **Clean UI** - Focused, professional interface
- **Auto Token Refresh** - Stays authenticated automatically

## 🚀 Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get YouTube API Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable **YouTube Data API v3**
4. Create **OAuth 2.0 Client ID** (Desktop app type)
5. Copy the **Client ID** and **Client Secret**

### 3. Configure the App

1. Launch the app: `Launch YouTubeUploader.bat` or `python app.py`
2. Paste your **Client ID** and **Client Secret**
3. Click **Save Credentials**
4. Click **Authenticate** (browser will open)
5. Sign in with your Google account
6. Grant permissions
7. Done!

## 📖 Usage

1. **Browse** for your video file
2. Enter **title**, **description**, and **tags**
3. Choose **privacy** level (public/unlisted/private)
4. Click **🚀 UPLOAD TO YOUTUBE**
5. Wait for upload to complete
6. Get the video URL from the success message

## 🔧 Configuration

All settings are stored in `config.json`:
- API credentials
- Theme preference
- Upload history

## 📝 Notes

- Credentials are stored securely in `token.pickle`
- First authentication requires browser
- Subsequent uses auto-refresh tokens
- Supports all major video formats
- Upload history shows last 10 uploads

## 🎨 Dark/Light Mode

Toggle anytime with the ☀️/🌙 button in the top right.

## 🔗 Next Steps

This app is designed to work standalone **or** as part of a larger workflow system where multiple platform uploaders are connected together.

---

**Built for personal use. No app review required. Free forever.**





