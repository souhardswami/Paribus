from fastapi import FastAPI
from app.routers.bulk import router as bulk_router

app = FastAPI(
    title="Paribus Hospital Bulk Processing API",
    version="1.0.0",
    docs_url="/swagger",
    redoc_url="/redoc"
)

app.include_router(bulk_router, prefix="/hospitals", tags=["Bulk Processing"])


@app.get("/")
def health_check():
    return {"message": "App is running..."}
