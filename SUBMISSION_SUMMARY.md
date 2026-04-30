# FastAPI Logistics Event Processor – AI Coding Session

**Candidate:** Nauman Ahmed  
**Role:** Full-Stack AI Engineer  
**Project:** AI-powered logistics event processor using FastAPI and LLM-style workflows  

---

# AI Coding Session (How I Built This)

## Goal
Build a FastAPI backend that processes logistics messages into structured JSON using AI-style workflows, with validation, fallback handling, and async processing.

---

## Prompt 1 – Initial Setup

### Actual Prompt Used
Create a FastAPI backend with one endpoint /process-event
that accepts a logistics message and returns structured JSON.


### Result
Codex generated:
- Basic FastAPI app
- `/process-event` endpoint
- Simple keyword-based extraction logic

### My Review
The initial version worked but had major limitations:
- No validation layer
- No structured schema enforcement
- No production-level reliability
- Extraction logic was purely deterministic

---

## Prompt 2 – Improve Validation

### Actual Prompt Used

Add Pydantic models, validation and error handling.


### Result
- Introduced `models.py`
- Added request and response schemas
- Implemented validation rules for fields
- Added structured error responses

### My Review
Validation significantly improved system robustness, but:
- Logic was still rule-based
- No AI-driven interpretation yet

---

## Prompt 3 – Add AI Workflow

### Actual Prompt Used
Add LLM-style extraction: Return strict JSON output, Validate it and Add fallback if invalid


### Result
- Introduced `llm_style_extract_json(...)`
- Added structured JSON extraction layer
- Implemented validation using Pydantic models
- Added fallback mechanism for invalid outputs

### Iteration Issue
Initial LLM-style output sometimes:
- Returned extra text around JSON
- Produced invalid or incomplete JSON

### Fix
- Enforced strict JSON schema in prompt design
- Added validation using:

LLMEventExtraction.model_validate_json(...)

- Implemented fallback to deterministic extraction with metadata:

extraction_source = "fallback"
fallback_reason = "Invalid JSON"


### My Review
This was a key improvement:
- System became AI-driven
- Reliability improved via validation + fallback
- Separation between AI interpretation and backend logic was established

---

## Prompt 4 – Add Async Processing

### Actual Prompt Used
Add async background processing with job tracking.


### Result
- Added `/process-event/async`
- Added `/process-event/jobs/{job_id}`
- Implemented background processing using FastAPI `BackgroundTasks`
- Created job lifecycle: queued → processing → completed → failed

### My Review
This added real-world system behavior:
- Supports scalable workflows
- Decouples request handling from processing
- Mimics production backend patterns

---

## Key Insight

I used AI iteratively:

- Start with a simple working system
- Add validation and structure
- Introduce AI-driven extraction
- Improve reliability with validation + fallback
- Extend system with production-oriented features

---

# System Overview

## Core Features

- FastAPI backend with clean API design
- Pydantic validation for all inputs and outputs
- LLM-style JSON extraction with strict schema enforcement
- Safe fallback for invalid AI outputs
- Async background processing with job tracking
- Structured error handling

---

## API Endpoints

### Health Check
GET /health


Response:
```json
{
  "status": "ok"
}

Synchronous Processing

POST /process-event

{
  "message": "Shipment TRK123 was delayed in Berlin. ETA 2026-05-02. Carrier DHL."
}

{
  "event_type": "delayed",
  "shipment_id": "TRK123",
  "carrier": "DHL",
  "location": "Berlin",
  "eta": "2026-05-02",
  "confidence": 0.85,
  "summary": "Shipment TRK123 is marked as delayed in Berlin.",
  "raw_message": "Shipment TRK123 was delayed in Berlin. ETA 2026-05-02. Carrier DHL.",
  "extracted": {
    "has_delay": true,
    "has_exception": false,
    "message_length": 67,
    "extraction_source": "llm",
    "fallback_reason": null
  }
}

Async Processing

Submit job:

POST /process-event/async

Response:
{
  "job_id": "example-id",
  "status": "queued",
  "status_url": "/process-event/jobs/example-id"
}

Check status:
GET /process-event/jobs/{job_id}

Validation Rules
- message: required, 5–2000 characters
- shipment_id: normalized uppercase, validated format
- carrier: validated structured string
- confidence: must be between 0 and 1
- Extra fields rejected via strict schema

Error Handling

All errors return structured JSON:

{
  "error": {
    "code": "validation_error",
    "message": "...",
    "details": [...]
  }
}

AI Workflow Design

Raw Message
    ↓
LLM-style Extraction
    ↓
JSON Validation (Pydantic)
    ↓
Fallback (if invalid)
    ↓
Deterministic Processing
    ↓
Final Response

Async Processing Flow

Client Request
    ↓
API (enqueue job)
    ↓
Background Task
    ↓
AI extraction + processing
    ↓
Store result
    ↓
Client polls status


Files Created
- main.py – FastAPI application and endpoints
- models.py – validation and schemas
- requirements.txt – dependencies
- README.md – usage instructions
- SUBMISSION_SUMMARY.md – this document

Reflection

This project demonstrates how I use AI coding tools in practice:

- I guide AI iteratively rather than relying blindly
- I validate and refine outputs at each step
- I combine AI capabilities with deterministic system design
- I add reliability layers (validation, fallback, error handling)

Key Pattern

LLM for interpretation
+
Pydantic for validation
+
Deterministic logic for decisions
+
Fallbacks for reliability

This approach enables building AI-powered backend systems that are both flexible and production-ready.

