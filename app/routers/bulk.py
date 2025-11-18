from fastapi import APIRouter, UploadFile, File, HTTPException
import uuid, time, asyncio, re
from typing import List
from app.models.bulk_models import BulkResponse, RowResult
from app.services.csv_parser import parse_csv
from app.services.hospital_api import create_hospital, activate_batch
from app.utils.http_client import async_client
from app.config import MAX_HOSPITALS, CONCURRENT_WORKERS
router = APIRouter()

batch_results_store = {}

# Basic phone validation, only indian number.
PHONE_RE = re.compile(r"^\+?\d{10,15}$") 

@router.post("/bulk/validate")
async def validate_csv(file: UploadFile = File(...)):
    contents = await file.read()
    try:
        rows = parse_csv(contents)
    except ValueError as e:
        raise HTTPException(400, str(e))

    total = len(rows)
    if total == 0:
        raise HTTPException(400, "CSV contains no rows.")
    if total > MAX_HOSPITALS:
        raise HTTPException(413, f"Max {MAX_HOSPITALS} hospitals allowed.")

    issues = []
    for i, r in enumerate(rows, start=1):
        if not r["name"]:
            issues.append({"row": i, "error": "Missing name"})
        if not r["address"]:
            issues.append({"row": i, "error": "Missing address"})
        phone = r.get("phone", "")
        if phone and not PHONE_RE.match(phone):
            issues.append({"row": i, "error": f"Invalid phone: {phone}"})

    return {"valid": len(issues) == 0, "total_rows": total, "issues": issues}


@router.post("/bulk", response_model=BulkResponse)
async def bulk_create(file: UploadFile = File(...)):
    contents = await file.read()
    try:
        rows = parse_csv(contents)
    except ValueError as e:
        raise HTTPException(400, str(e))

    total = len(rows)
    if total == 0:
        raise HTTPException(400, "CSV contains no rows.")
    if total > MAX_HOSPITALS:
        raise HTTPException(413, f"Max {MAX_HOSPITALS} hospitals allowed.")

    batch_id = str(uuid.uuid4())
    start = time.time()

    row_results: List[RowResult] = [
        RowResult(row=i+1, name=r["name"], status="pending", phone=(r.get("phone") or None))
        for i, r in enumerate(rows)
    ]

    batch_results_store[batch_id] = {
        "batch_id": batch_id,
        "total": total,
        "created_at": start,
        "processed": 0,
        "failed": 0,
        "activated": False,
        "hospitals": row_results,
    }

    semaphore = asyncio.Semaphore(CONCURRENT_WORKERS)

    async def worker(i: int, row: dict):
        async with semaphore:
            r = row_results[i]
            r.started_at = time.time()
            r.status = "in_progress"
            
            if not row["name"] or not row["address"]:
                r.status = "failed"
                r.error = "Missing required fields"
                r.finished_at = time.time()
                return r

            payload = {
                "name": row["name"],
                "address": row["address"],
                **({"phone": row["phone"]} if row.get("phone") else {}),
                "creation_batch_id": batch_id,
            }

            try:
                resp = await create_hospital(async_client, payload)
                r.hospital_id = resp.get("id")
                r.status = "created"
            except Exception as e:
                r.status = "failed"
                r.error = getattr(e, "args", [str(e)])[0]
            finally:
                r.finished_at = time.time()
                br = batch_results_store[batch_id]
                br["processed"] = sum(1 for x in br["hospitals"] if x.status != "pending" and x.status != "in_progress")
                br["failed"] = sum(1 for x in br["hospitals"] if x.status == "failed")

            return r

    await asyncio.gather(*[worker(i, rows[i]) for i in range(total)])

    activated = await activate_batch(async_client, batch_id)
    batch_results_store[batch_id]["activated"] = activated

    for r in row_results:
        if r.status == "created" and activated:
            r.status = "created_and_activated"

    processed = sum(1 for r in row_results if r.status != "pending" and r.status != "in_progress")
    failed = sum(1 for r in row_results if r.status == "failed")
    total_time = time.time() - start
    progress_percent = (processed / total) * 100.0 if total else 0.0

    result = {
        "batch_id": batch_id,
        "total_hospitals": total,
        "processed_hospitals": processed,
        "failed_hospitals": failed,
        "processing_time_seconds": round(total_time, 3),
        "batch_activated": activated,
        "progress_percent": round(progress_percent, 2),
        "hospitals": [r.model_dump(exclude_none=True) for r in row_results],
    }
    batch_results_store[batch_id]["result_at"] = time.time()
    batch_results_store[batch_id]["result"] = result
    return result

@router.get("/bulk/{batch_id}")
def get_result(batch_id: str):
    if batch_id not in batch_results_store:
        raise HTTPException(404, "Batch not found")
    br = batch_results_store[batch_id]

    hospitals: List[RowResult] = br["hospitals"]
    total = br["total"]
    processed = sum(1 for x in hospitals if x.status != "pending" and x.status != "in_progress")
    failed = sum(1 for x in hospitals if x.status == "failed")
    activated = br.get("activated", False)
    progress_percent = (processed / total) * 100.0 if total else 0.0

    resp = {
        "batch_id": batch_id,
        "total_hospitals": total,
        "processed_hospitals": processed,
        "failed_hospitals": failed,
        "processing_time_seconds": round((time.time() - br["created_at"]), 3),
        "batch_activated": activated,
        "progress_percent": round(progress_percent, 2),
        "hospitals": [h.model_dump(exclude_none=True) for h in hospitals],
    }
    return resp

@router.post("/bulk/{batch_id}/resume")
async def resume_batch(batch_id: str):

    if batch_id not in batch_results_store:
        raise HTTPException(404, "Batch not found")
    br = batch_results_store[batch_id]
    hospitals: List[RowResult] = br["hospitals"]
    failed_indices = [i for i, h in enumerate(hospitals) if h.status == "failed"]

    if not failed_indices:
        return {"resumed": False, "message": "No failed rows to resume", "failed_count": 0}

    semaphore = asyncio.Semaphore(CONCURRENT_WORKERS)

    async def resume_worker(i: int):
        async with semaphore:
            h = hospitals[i]

            payload = {
                "name": h.name,
                "address": getattr(h, "address", None) or "",
                **({"phone": h.phone} if getattr(h, "phone", None) else {}),
                "creation_batch_id": batch_id
            }
            h.started_at = time.time()
            h.status = "in_progress"
            try:
                resp = await create_hospital(async_client, payload)
                h.hospital_id = resp.get("id")
                h.status = "created"
            except Exception as e:
                h.status = "failed"
                h.error = getattr(e, "args", [str(e)])[0]
            finally:
                h.finished_at = time.time()

    await asyncio.gather(*[resume_worker(i) for i in failed_indices])

    activated = await activate_batch(async_client, batch_id)
    br["activated"] = activated
    
    for h in hospitals:
        if h.status == "created" and activated:
            h.status = "created_and_activated"
    br["processed"] = sum(1 for x in hospitals if x.status not in ("pending", "in_progress"))
    br["failed"] = sum(1 for x in hospitals if x.status == "failed")
    return {"resumed": True, "failed_count": br["failed"], "activated": activated}
