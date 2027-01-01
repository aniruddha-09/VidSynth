# VidSynth — AI Video Summarizer

Upload any video and get AI-generated chapters, key moments, full transcript, and a concise summary. Powered by OpenAI Whisper for transcription, PySceneDetect for visual scene analysis, and LLMs for intelligent summarization.

## Features

- **Audio Transcription** — OpenAI Whisper (local, on-device) with word-level timestamps
- **Scene Detection** — PySceneDetect identifies visual scene changes and extracts keyframes
- **Chapter Generation** — Automatic chapter markers based on topic shifts and scene boundaries
- **AI Summarization** — LLM-powered summary with key takeaways and topic segmentation
- **Key Moment Extraction** — Identifies the most important moments with timestamps
- **Interactive Player** — Video player with clickable chapter markers and timeline
- **Transcript Viewer** — Full searchable transcript synced with video playback
- **Export Options** — Download summary as Markdown, JSON, or SRT subtitles
- **Batch Processing** — Queue multiple videos for processing
- **Processing Pipeline** — Async task queue with real-time progress via WebSocket

## Tech Stack

### Backend
- **FastAPI** — Async Python web framework
- **OpenAI Whisper** — Speech-to-text transcription (runs locally)
- **PySceneDetect** — Video scene boundary detection
- **OpenCV** — Video frame extraction and processing
- **Transformers** — HuggingFace summarization pipeline
- **FFmpeg** — Audio extraction and video processing
- **SQLite** — Lightweight database for job tracking
- **WebSocket** — Real-time processing progress updates

### Frontend
- **React 18** — UI framework with hooks
- **Vite** — Fast build tool
- **TailwindCSS** — Utility-first styling
- **React Player** — Video playback with custom controls
- **Zustand** — Lightweight state management

## Architecture

```
VidSynth/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI routes (upload, status, results)
│   │   ├── core/         # Config, database, dependencies
│   │   ├── services/     # Transcription, scene detection, summarization
│   │   ├── models/       # Pydantic schemas and DB models
│   │   └── utils/        # FFmpeg helpers, file management
│   └── tests/            # Pytest test suite
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── pages/        # Page views
│   │   ├── hooks/        # Custom hooks
│   │   └── utils/        # API client, formatters
│   └── public/
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.frontend
└── .github/workflows/ci.yml
```

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- FFmpeg installed (`brew install ffmpeg` / `apt install ffmpeg`)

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

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/videos/upload` | Upload video for processing |
| GET | `/api/v1/videos/{id}/status` | Check processing status |
| GET | `/api/v1/videos/{id}/result` | Get full analysis result |
| GET | `/api/v1/videos/{id}/transcript` | Get transcript with timestamps |
| GET | `/api/v1/videos/{id}/summary` | Get AI summary |
| GET | `/api/v1/videos/{id}/chapters` | Get chapter list |
| GET | `/api/v1/videos/{id}/export/{format}` | Export as markdown/json/srt |
| WS | `/api/v1/ws/{id}` | Real-time progress updates |
| GET | `/api/v1/videos` | List all processed videos |
| DELETE | `/api/v1/videos/{id}` | Delete video and results |

## License

MIT License — see [LICENSE](LICENSE)
