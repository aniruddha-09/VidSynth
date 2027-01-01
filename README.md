# VidSynth — AI Video Summarizer

Full-stack AI video analysis platform. Upload a video, paste a YouTube URL, or batch-process multiple files — get AI-generated chapters, speaker diarization, sentiment analysis, semantic search, and intelligent summaries. Powered by OpenAI Whisper, PySceneDetect, FAISS, and HuggingFace Transformers.

## Features

### Core Analysis
- **Audio Transcription** — OpenAI Whisper (local, on-device) with word-level timestamps
- **Scene Detection** — PySceneDetect identifies visual scene changes and extracts keyframes
- **Chapter Generation** — Automatic chapter markers based on topic shifts and scene boundaries
- **AI Summarization** — BART-large-CNN with hierarchical chunk-merge strategy and custom prompt support
- **Key Moment Extraction** — Identifies the most important moments with timestamps

### AI Enhancements
- **Speaker Diarization** — Identify and label speakers with pyannote-audio (FFmpeg silence fallback)
- **Sentiment Timeline** — Per-segment sentiment analysis with aggregate statistics
- **Semantic Search** — FAISS-powered vector search across transcript segments
- **Custom Summary Prompts** — Guide summarization with natural language instructions
- **Auto Thumbnail** — Quality-scored thumbnail selection using sharpness, brightness, and contrast

### Input/Output
- **YouTube URL Ingest** — Process any YouTube video via yt-dlp
- **PDF Export** — Professional PDF reports with chapters, sentiment, and speaker info
- **Video Clip Extraction** — Extract clips around chapter boundaries via FFmpeg
- **Word Cloud** — Frequency-based word cloud visualization
- **Shareable Links** — Token-based public share links for results
- **Export Formats** — Markdown, SRT subtitles, JSON, PDF

### Production Features
- **JWT Authentication** — Secure user registration and login with bcrypt password hashing
- **Rate Limiting** — slowapi-based request throttling per endpoint
- **Batch Processing** — Queue and process multiple videos with batch tracking
- **Webhook/Email Notifications** — Get notified when processing completes
- **Analytics Dashboard** — Track processing stats, job history, and usage metrics
- **Redis Caching** — Response caching with graceful fallback when Redis is unavailable

## Tech Stack

### Backend
- **FastAPI** — Async Python web framework with lifespan management
- **OpenAI Whisper** — Speech-to-text transcription (local inference)
- **PySceneDetect** — Video scene boundary detection
- **OpenCV** — Keyframe extraction, thumbnail quality scoring
- **HuggingFace Transformers** — Summarization (BART) and sentiment analysis (RoBERTa)
- **pyannote-audio** — Speaker diarization
- **sentence-transformers + FAISS** — Semantic search with vector embeddings
- **yt-dlp** — YouTube video download
- **reportlab** — PDF report generation
- **FFmpeg** — Audio extraction, clip extraction, video processing
- **SQLite + aiosqlite** — Async database for jobs, users, and analytics
- **Redis** — Response caching (optional, graceful fallback)
- **python-jose + passlib** — JWT tokens and bcrypt password hashing
- **slowapi** — Rate limiting middleware
- **WebSocket** — Real-time processing progress updates

### Frontend
- **React 18** — UI framework with hooks
- **Vite** — Fast build tool
- **TailwindCSS** — Utility-first styling
- **Zustand** — Lightweight state management
- **React Player** — Video playback with custom controls
- **react-dropzone** — Drag-and-drop file uploads
- **react-hot-toast** — Toast notifications
- **react-router-dom** — Client-side routing

## Architecture

```
VidSynth/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI routes (~30 endpoints)
│   │   ├── core/         # Config, database, auth, cache
│   │   ├── services/     # Transcription, scenes, summarization,
│   │   │                 # diarization, sentiment, search, YouTube,
│   │   │                 # clips, thumbnail, word cloud, PDF, notifications
│   │   ├── models/       # Pydantic schemas
│   │   └── utils/        # FFmpeg helpers, file management, logging
│   └── tests/            # Pytest test suite
├── frontend/
│   ├── src/
│   │   ├── components/   # AuthModal, SearchBar, SentimentChart,
│   │   │                 # WordCloudViz, SpeakerList, ShareButton,
│   │   │                 # YouTubeInput, BatchUpload, ExportMenu, ...
│   │   ├── pages/        # Home, Result, Analytics, SharedResult
│   │   ├── hooks/        # Zustand store with auth state
│   │   └── utils/        # API client with JWT interceptor, formatters
│   └── public/
├── docker-compose.yml    # Backend + Frontend + Redis
├── Dockerfile.backend
├── Dockerfile.frontend
└── .github/workflows/ci.yml
```

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- FFmpeg (`brew install ffmpeg` / `apt install ffmpeg`)
- Redis (optional — app works without it)

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Docker
```bash
docker-compose up --build
```

## API Endpoints

### Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Create account |
| POST | `/api/v1/auth/login` | Get JWT token |
| GET | `/api/v1/auth/me` | Get current user profile |

### Video Processing
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/videos/upload` | Upload video for processing |
| POST | `/api/v1/youtube` | Process YouTube URL |
| POST | `/api/v1/batch` | Batch upload multiple videos |
| GET | `/api/v1/batch/{batch_id}` | Get batch status |
| GET | `/api/v1/videos/{id}/status` | Check processing status |
| GET | `/api/v1/videos/{id}/result` | Get full analysis result |

### Analysis
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/videos/{id}/sentiment` | Get sentiment timeline |
| GET | `/api/v1/videos/{id}/speakers` | Get speaker diarization |
| GET | `/api/v1/videos/{id}/wordcloud` | Get word frequencies |
| POST | `/api/v1/videos/{id}/search` | Semantic transcript search |
| POST | `/api/v1/videos/{id}/resummarize` | Re-summarize with custom prompt |
| POST | `/api/v1/videos/{id}/clip` | Extract video clip |
| GET | `/api/v1/videos/{id}/thumbnail` | Get auto-selected thumbnail |

### Export & Sharing
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/videos/{id}/export/{format}` | Export (markdown/json/srt/pdf) |
| POST | `/api/v1/videos/{id}/share` | Create shareable link |
| GET | `/api/v1/shared/{token}` | View shared result |

### Other
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/analytics` | User analytics dashboard |
| WS | `/api/v1/ws/{id}` | Real-time progress updates |
| GET | `/api/v1/videos` | List all processed videos |
| DELETE | `/api/v1/videos/{id}` | Delete video and results |

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `VIDSYNTH_JWT_SECRET` | `change-me` | JWT signing secret |
| `VIDSYNTH_REDIS_URL` | `redis://localhost:6379/0` | Redis connection URL |
| `VIDSYNTH_WHISPER_MODEL` | `base` | Whisper model size |
| `VIDSYNTH_DATABASE_URL` | `sqlite+aiosqlite:///./data/vidsynth.db` | Database URL |
| `VIDSYNTH_SMTP_HOST` | — | SMTP server for email notifications |
| `VIDSYNTH_SMTP_USER` | — | SMTP username |
| `VIDSYNTH_SMTP_PASSWORD` | — | SMTP password |

## License

MIT License — see [LICENSE](LICENSE)
