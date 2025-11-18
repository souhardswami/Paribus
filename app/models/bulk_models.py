from pydantic import BaseModel
from typing import Optional, List

class RowResult(BaseModel):
    row: int
    hospital_id: Optional[int] = None
    name: Optional[str] = None
    status: str
    phone: Optional[str] = None
    error: Optional[str] = None
    started_at: Optional[float] = None
    finished_at: Optional[float] = None

class BulkResponse(BaseModel):
    batch_id: str
    total_hospitals: int
    processed_hospitals: int
    failed_hospitals: int
    processing_time_seconds: float
    batch_activated: bool
    hospitals: List[RowResult]
    progress_percent: Optional[float] = None
