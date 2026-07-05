import os
import uuid
import shutil
import asyncio
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from backend.models import JobStatus, UploadResponse
from backend.separator import separate_audio_task, jobs_progress

app = FastAPI(
    title="Vocal Remover REST API",
    description="FastAPI service to separate audio files into vocals, drums, bass, and instrumental stems using Demucs.",
    version="1.0.0"
)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = os.path.join(os.getcwd(), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_FILE_SIZE_MB = 50

async def cleanup_job_after_delay(job_id: str, delay_seconds: int = 3600):
    """
    Background task that waits for 1 hour and automatically deletes the job directory and progress info.
    """
    await asyncio.sleep(delay_seconds)
    job_dir = os.path.join(UPLOAD_DIR, job_id)
    if os.path.exists(job_dir):
        try:
            shutil.rmtree(job_dir)
            print(f"Auto-deleted job files for job_id {job_id} after 1 hour.")
        except Exception as e:
            print(f"Error auto-deleting job files for {job_id}: {str(e)}")
    if job_id in jobs_progress:
        del jobs_progress[job_id]

@app.post("/upload", response_model=UploadResponse)
async def upload_file(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """
    Accepts an audio file, saves it, and starts the stem separation process in the background.
    """
    # Validate file extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".mp3", ".wav", ".m4a"]:
        raise HTTPException(status_code=400, detail="Unsupported audio format. Supported formats: MP3, WAV, M4A.")
    
    # Generate unique Job ID
    job_id = str(uuid.uuid4())
    job_dir = os.path.join(UPLOAD_DIR, job_id)
    os.makedirs(job_dir, exist_ok=True)
    
    input_path = os.path.join(job_dir, f"input{ext}")
    
    # Read file and validate size
    size = 0
    with open(input_path, "wb") as buffer:
        while chunk := await file.read(8192):
            size += len(chunk)
            if size > MAX_FILE_SIZE_MB * 1024 * 1024:
                # Clean up and raise exception
                buffer.close()
                shutil.rmtree(job_dir)
                raise HTTPException(status_code=413, detail=f"File exceeds maximum size of {MAX_FILE_SIZE_MB}MB.")
            buffer.write(chunk)
            
    # Set initial progress state
    jobs_progress[job_id] = {
        "status": "pending",
        "progress": 0,
        "message": "File uploaded successfully. Preparing processing..."
    }
    
    # Start the background separation task
    background_tasks.add_task(separate_audio_task, job_id, input_path, job_dir)
    
    # Schedule auto-cleanup after 1 hour
    background_tasks.add_task(cleanup_job_after_delay, job_id)
    
    return UploadResponse(
        job_id=job_id,
        message="Audio uploaded successfully. Separation started in the background."
    )

@app.get("/status/{job_id}", response_model=JobStatus)
async def get_status(job_id: str):
    """
    Checks the status and progress of a stem separation job.
    """
    if job_id not in jobs_progress:
        raise HTTPException(status_code=404, detail="Job not found or expired.")
    
    job_info = jobs_progress[job_id]
    return JobStatus(
        job_id=job_id,
        status=job_info["status"],
        progress=job_info["progress"],
        message=job_info["message"]
    )

@app.get("/result/{job_id}/{stem}")
async def get_result(job_id: str, stem: str):
    """
    Streams a separated stem audio file (vocals, drums, bass, or other).
    """
    # Clean stem input parameter
    stem = stem.lower().strip()
    if stem not in ["vocals", "drums", "bass", "other", "instrumental"]:
        raise HTTPException(status_code=400, detail="Invalid stem name. Must be vocals, drums, bass, or other.")
    
    # Map 'instrumental' request to 'other' if needed (as 'other' represents other instrumentation in Demucs)
    if stem == "instrumental":
        stem = "other"
        
    job_dir = os.path.join(UPLOAD_DIR, job_id)
    stem_file_path = os.path.join(job_dir, f"{stem}.wav")
    
    if not os.path.exists(stem_file_path):
        # Check if job exists
        if job_id not in jobs_progress:
            raise HTTPException(status_code=404, detail="Job not found or expired.")
        
        status = jobs_progress[job_id]["status"]
        if status == "processing" or status == "pending":
            raise HTTPException(status_code=202, detail="Separation is still in progress. Please retry later.")
        else:
            raise HTTPException(status_code=404, detail=f"Stem file '{stem}' not found for this job.")
            
    return FileResponse(
        path=stem_file_path,
        media_type="audio/wav",
        filename=f"{stem}.wav"
    )

@app.delete("/job/{job_id}")
async def delete_job(job_id: str):
    """
    Manually deletes a job's files and progress tracking state.
    """
    job_dir = os.path.join(UPLOAD_DIR, job_id)
    if not os.path.exists(job_dir) and job_id not in jobs_progress:
        raise HTTPException(status_code=404, detail="Job not found.")
        
    if os.path.exists(job_dir):
        try:
            shutil.rmtree(job_dir)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to delete job files: {str(e)}")
            
    if job_id in jobs_progress:
        del jobs_progress[job_id]
        
    return {"message": f"Job {job_id} deleted successfully."}

@app.get("/health")
async def health_check():
    """
    Standard health check endpoint.
    """
    return {"status": "ok"}
