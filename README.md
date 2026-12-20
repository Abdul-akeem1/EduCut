# EduCut

A tool that checks a video against its stated requirements (length, captions, structure), so university students can fix problems in a recorded video assessment before they submit it. EduCut generates captions for the student to review and flags issues. It never changes, adds or generates what the student says.

## Structure

| Folder | Purpose |
| --- | --- |
| `frontend/` | Web app — React, TypeScript, Vite, Tailwind CSS, shadcn/ui, Vitest |
| `backend/` | API and video processing — Python, FastAPI, pytest |
| `.github/workflows/` | CI — runs backend and frontend tests on every pull request |

Features are added one at a time. Progress is tracked with GitHub Issues and the project kanban board.

## Running the backend

Requires Python 3.14 and FFmpeg (for example `winget install Gyan.FFmpeg`).

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements-dev.txt
pip install -r requirements-gpu.txt   # optional, NVIDIA GPU only
uvicorn app.main:app --reload   # http://127.0.0.1:8000/api/health
pytest                          # unit tests
pytest --cov=app --cov-report=term-missing   # with line coverage, as CI runs it (at least 80%)
```

Settings (Whisper model size, device, temp folder, upload limits) can be changed with `EDUCUT_*` environment variables. Copy `backend/.env.example` to `backend/.env` to override them.

`POST /api/analyse` takes a multipart form with `video` (the file) and `requirements` (JSON matching `Requirements` in `frontend/src/types/analysis.ts`). It returns the captions and one result per check. Everything runs on this computer, and the upload and its audio are deleted when the analysis finishes.

Videos EduCut can't check are rejected before transcription, with a message in `detail` that names the file:

| Status | When |
| --- | --- |
| 413 | The upload is over `EDUCUT_MAX_UPLOAD_MB` (default 500 MB) |
| 415 | The file is not an MP4, MOV or WebM. The format is read from the file, not its extension |
| 422 | The file can't be read, has no video track, has no audio track, is over `EDUCUT_MAX_DURATION_MINUTES` (default 15), or the requirements are invalid |

`POST /api/captions/export` takes `{"format": "srt" | "vtt", "captions": [...]}` and returns the captions as a subtitle file, with the text exactly as given.

Uploads are saved under a random name in a temporary folder, never under the browser's file name. Browsers may call the API from the addresses in `EDUCUT_CORS_ORIGINS`, with GET and POST only.

## Running the frontend

```bash
cd frontend
npm install
npm run dev    # http://localhost:5173
npm test       # unit tests
```

With the backend running, the dev server forwards `/api` calls to it. Set `VITE_USE_MOCK=true` in `frontend/.env.local` to use mock data without a backend.
