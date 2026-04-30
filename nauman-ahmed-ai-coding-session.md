# FastAPI Logistics Event Processor – AI Coding Session

**Candidate:** Nauman Ahmed  
**Role:** Full-Stack AI Engineer  
**Project:** AI-powered logistics event processor using FastAPI and LLM-style workflows  

---

# AI Coding Session (How I Built This)

This document summarizes my real AI-assisted coding session using Codex.

## Goal
Build a FastAPI backend that processes logistics messages into structured JSON using AI-style workflows, with validation, fallback handling, and async processing.

---

## Prompt 1 – Initial Setup

### Actual Prompt Used
```text
Create a FastAPI backend with one endpoint `/process-event` that accepts a logistics message and returns structured JSON.
````

### Result
- Generated FastAPI app
- Added `/process-event` endpoint
- Implemented simple keyword-based extraction

### My Review
The initial version worked but had major limitations:
- No validation
- No schema enforcement
- No production-level reliability
- Extraction logic was deterministic

---

## Prompt 2 – Improve Validation

### Actual Prompt Used
```text
Add Pydantic models, validation and error handling.
````

### Result
- Introduced models.py
- Added request/response schemas
- Implemented validation rules
- Added structured error handling

### My Review
Validation improved significantly, but:
- Logic remained rule-based
- No AI-driven interpretation yet

---

## Prompt 3 – Add AI Workflow

### Actual Prompt Used
```text
Add LLM-style extraction: return strict JSON output, validate it, and add fallback if invalid.
````

### Result
- Introduced llm_style_extract_json(...)
- Added structured extraction layer
- Implemented JSON validation via Pydantic
- Added fallback mechanism

### Iteration Issue
Initial outputs sometimes:
- Included extra text around JSON
- Returned invalid JSON

### Fix
- Enforced strict JSON schema
- Added validation layer
- Implemented fallback mechanism

### My Review
This was the key transition:
- System became AI-driven
- Reliability improved via validation + fallback
- Clear separation between AI and backend logic

---

## Prompt 4 – Add Async Processing

### Actual Prompt Used
```text
Add async background processing with job tracking.
````

### Result
- Added `/process-event/async`
- Added `/process-event/jobs/{job_id}`
- Implemented background processing
- Defined job lifecycle

### My Review
This improved system realism:
- Supports real-world workflows
- Decouples request and processing

---

## Key Insight

AI was used iteratively:
- Start simple
- Add validation
- Introduce AI logic
- Improve reliability
- Extend to production features

---

# System Overview

## Core Features
- FastAPI backend
- Pydantic validation
- LLM-style extraction
- Fallback handling
- Async processing
- Structured error handling

---

## API Endpoints

### Health Check
GET /health

### Synchronous Processing
POST /process-event

### Async Processing
POST /process-event/async  
GET /process-event/jobs/{job_id}

---

## Reflection

This project demonstrates:
- Iterative AI usage
- Validation-first approach
- Reliable AI system design

### Key Pattern

LLM for interpretation  
+  
Validation for safety  
+  
Deterministic logic  
+  
Fallback mechanisms  

---

**File prepared for submission.**
