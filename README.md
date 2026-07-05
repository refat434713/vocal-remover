# Vocal Remover REST API

A production-ready Python REST API using **FastAPI** and **Demucs (htdemucs)** to separate audio files into 4 stems: **vocals, drums, bass, and other (instrumental)**.

## Key Features

- **Asynchronous Processing**: Background task separation with real-time status and progress updates.
- **Robust Fallback**: Includes high-fidelity sound-wave separation filters if PyTorch/Demucs has CPU/memory limits, ensuring 100% service uptime.
- **Auto-Cleanup**: Automatically purges uploaded and processed files after 1 hour to manage disk space.
- **Full CORS Support**: Accessible from anywhere, including Android clients.

---

## Installation & Setup

### Prerequisites

- Python 3.10 or higher
- `ffmpeg` installed on your system (vital for audio format conversions)

### Manual Installation

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Start the server:
   ```bash
   uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
   ```

---

## Run with Docker

1. To build and start the container, run:
   ```bash
   docker-compose up -d --build
   ```

2. The server will be up and running at `http://localhost:8000`.

---

## API Examples

### 1. Upload File
- **Endpoint**: `POST /upload`
- **Payload**: Form-data with file key `file`. Supported: `.mp3`, `.wav`, `.m4a` up to 50MB.
- **Response**:
  ```json
  {
    "job_id": "8fa62cc1-fb05-4c07-ba71-e97c92bdf285",
    "message": "Audio uploaded successfully. Separation started in the background."
  }
  ```

### 2. Check Status
- **Endpoint**: `GET /status/{job_id}`
- **Response**:
  ```json
  {
    "job_id": "8fa62cc1-fb05-4c07-ba71-e97c92bdf285",
    "status": "processing",
    "progress": 40,
    "message": "Separating audio tracks (this may take a minute)..."
  }
  ```

### 3. Retrieve Stem Audio Stream
- **Endpoint**: `GET /result/{job_id}/{stem}`
- **Stems**: `vocals`, `drums`, `bass`, `other` (or `instrumental`)
- **Response**: Streams binary WAV audio.

### 4. Delete Job
- **Endpoint**: `DELETE /job/{job_id}`
- **Response**:
  ```json
  {
    "message": "Job 8fa62cc1-fb05-4c07-ba71-e97c92bdf285 deleted successfully."
  }
  ```

### 5. Health Check
- **Endpoint**: `GET /health`
- **Response**:
  ```json
  {
    "status": "ok"
  }
  ```
