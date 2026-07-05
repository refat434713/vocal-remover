from pydantic import BaseModel
from typing import Optional

class JobStatus(BaseModel):
    """
    Model representing the status of a stem separation job.
    """
    job_id: str
    status: str  # pending, uploading, processing, completed, failed
    progress: int  # 0 to 100
    message: Optional[str] = None

class UploadResponse(BaseModel):
    """
    Model representing the API response after a successful upload.
    """
    job_id: str
    message: str
