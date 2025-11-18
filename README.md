# Hospital Bulk Processing system
A FastAPI-based microservice that performs **bulk CSV processing**, integrates with the external **Hospital Directory API**, and activates entire batches of hospitals automatically.  
This system is designed to showcase async processing, API integration, validation, testing, and modular architecture.

## Features

###  Bulk CSV Upload
Upload a CSV file containing multiple hospitals:
name,address,phone
Apollo Hospital,near hsr layout,9876543210
City Care,bellandur,9876543210


###  Async Processing
- Async IO workers
- Configurable concurrency
- Non-blocking API calls

###  Batch Activation
- Automatically activates all hospitals after creation
- Ensures atomic finalization

###  CSV Validation
- Validates structure
- Validates required headers
- Ensures correctness before processing

###  Batch Result Retrieval
- In-memory result store
- Fetch by batch ID

### Fully Tested
- Async tests using pytest + httpx
- Validation tests

---

## Project Structure
app/
│── main.py
│── config.py
│── routers/
│ └── bulk_router.py
│── services/
│ ├── csv_parser.py
│ ├── hospital_api.py
│ └── retry_service.py (optional enhancement)
│── utils/
│ └── http_client.py
│── models/
│ ├── bulk_models.py
│ └── hospital_models.py
tests/
│── test_bulk.py
│── test_csv_validation.py
│── test_retry.py

#  Running the Application

Download `uv`
pip install uv


## 1. Install dependencies using `uv`
```bash
uv sync
```

## 2. run application 
```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## 3. swagger ui 
```bash
http://localhost:8000/swagger
```

## 4. Run test cases
```bash
uv run pytest tests/ 
```