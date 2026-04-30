from __future__ import annotations

import json
import re
from threading import Lock
from typing import Any
from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from models import (
    AsyncJobAccepted,
    AsyncJobStatus,
    ErrorResponse,
    EventType,
    ExtractedMetadata,
    ExtractionSource,
    JobStatus,
    LLMEventExtraction,
    LogisticsMessage,
    ProcessedEvent,
)


app = FastAPI(title="Logistics Event Processor", version="1.0.0")

JOBS: dict[str, AsyncJobStatus] = {}
JOBS_LOCK = Lock()


SHIPMENT_PATTERNS = [
    re.compile(r"\b(?:shipment|tracking|order|load|awb|bol)\s*(?:id|number|#|no\.?)?\s*[:#-]?\s*([A-Z0-9][A-Z0-9-]{4,})\b", re.I),
    re.compile(r"\b([A-Z]{2,5}\d{4,}[A-Z0-9-]*)\b"),
]

ETA_PATTERN = re.compile(r"\b(?:eta|estimated arrival|estimated delivery)\s*[:#-]?\s*([A-Za-z]{3,9}\s+\d{1,2}(?:,\s*\d{4})?|\d{4}-\d{2}-\d{2})\b", re.I)
LOCATION_PATTERN = re.compile(r"\b(?:at|in|near|from|to)\s+([A-Z][A-Za-z .'-]+?)(?:[.,;]|$)", re.I)
CARRIER_PATTERN = re.compile(r"\b(?:carrier|via|with)\s*[:#-]?\s*([A-Z][A-Za-z0-9 &.-]{1,30})(?:[.,;]|$)", re.I)


EVENT_KEYWORDS: list[tuple[EventType, tuple[str, ...]]] = [
    (EventType.delivered, ("delivered", "delivery completed", "signed for")),
    (EventType.delayed, ("delayed", "late", "held up", "missed eta")),
    (EventType.exception, ("exception", "damaged", "lost", "failed", "customs hold", "blocked")),
    (EventType.pickup, ("picked up", "pickup", "collected", "loaded")),
    (EventType.in_transit, ("in transit", "departed", "arrived", "moving", "en route")),
]


def first_match(patterns: list[re.Pattern[str]], text: str) -> str | None:
    for pattern in patterns:
        match = pattern.search(text)
        if match:
            return clean_value(match.group(1))
    return None


def classify_event(message: str) -> tuple[EventType, float]:
    normalized = message.lower()
    for event_type, keywords in EVENT_KEYWORDS:
        if any(keyword in normalized for keyword in keywords):
            return event_type, 0.85
    return EventType.unknown, 0.35


def clean_value(value: str) -> str:
    return value.strip().rstrip(".,;:")


def extract_with(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.search(text)
    return clean_value(match.group(1)) if match else None


def build_summary(event_type: EventType, shipment_id: str | None, location: str | None) -> str:
    subject = f"Shipment {shipment_id}" if shipment_id else "Shipment"
    if event_type is EventType.unknown:
        return f"{subject} received an unclassified logistics update."
    if location:
        return f"{subject} is marked as {event_type.value.replace('_', ' ')} in {location}."
    return f"{subject} is marked as {event_type.value.replace('_', ' ')}."


def deterministic_extract(payload: LogisticsMessage) -> LLMEventExtraction:
    message = payload.message.strip()
    event_type, confidence = classify_event(message)
    return LLMEventExtraction(
        event_type=event_type,
        shipment_id=payload.shipment_id or first_match(SHIPMENT_PATTERNS, message),
        carrier=payload.carrier or extract_with(CARRIER_PATTERN, message),
        location=extract_with(LOCATION_PATTERN, message),
        eta=extract_with(ETA_PATTERN, message),
        confidence=confidence,
    )


def llm_style_extract_json(payload: LogisticsMessage) -> str:
    """Provider-neutral stand-in for an LLM call that must return JSON only."""
    extraction = deterministic_extract(payload)
    return json.dumps(
        {
            "event_type": extraction.event_type.value,
            "shipment_id": extraction.shipment_id,
            "carrier": extraction.carrier,
            "location": extraction.location,
            "eta": extraction.eta,
            "confidence": extraction.confidence,
        }
    )


def validated_llm_extraction(payload: LogisticsMessage) -> tuple[LLMEventExtraction, ExtractionSource, str | None]:
    try:
        return LLMEventExtraction.model_validate_json(llm_style_extract_json(payload)), ExtractionSource.llm, None
    except ValidationError as exc:
        return deterministic_extract(payload), ExtractionSource.fallback, exc.errors()[0]["msg"]


def process_logistics_message(payload: LogisticsMessage) -> ProcessedEvent:
    message = payload.message.strip()
    extraction, source, fallback_reason = validated_llm_extraction(payload)

    return ProcessedEvent(
        event_type=extraction.event_type,
        shipment_id=extraction.shipment_id,
        carrier=extraction.carrier,
        location=extraction.location,
        eta=extraction.eta,
        confidence=extraction.confidence,
        summary=build_summary(extraction.event_type, extraction.shipment_id, extraction.location),
        raw_message=message,
        extracted=ExtractedMetadata(
            has_delay=extraction.event_type is EventType.delayed,
            has_exception=extraction.event_type is EventType.exception,
            message_length=len(message),
            extraction_source=source,
            fallback_reason=fallback_reason,
        ),
    )


def run_background_job(job_id: str, payload: LogisticsMessage) -> None:
    with JOBS_LOCK:
        JOBS[job_id] = AsyncJobStatus(job_id=job_id, status=JobStatus.processing)
    try:
        completed_job = AsyncJobStatus(
            job_id=job_id,
            status=JobStatus.completed,
            result=process_logistics_message(payload),
        )
        with JOBS_LOCK:
            JOBS[job_id] = completed_job
    except Exception as exc:
        with JOBS_LOCK:
            JOBS[job_id] = AsyncJobStatus(job_id=job_id, status=JobStatus.failed, error=str(exc))


def error_response(status_code: int, code: str, message: str, details: Any | None = None) -> JSONResponse:
    body: dict[str, Any] = {"error": {"code": code, "message": message}}
    if details is not None:
        body["error"]["details"] = details
    return JSONResponse(status_code=status_code, content=body)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    details = [
        {
            "field": ".".join(str(part) for part in error["loc"] if part != "body"),
            "message": error["msg"],
            "type": error["type"],
        }
        for error in exc.errors()
    ]
    return error_response(422, "validation_error", "Invalid logistics message payload.", details)


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
    return error_response(exc.status_code, "http_error", str(exc.detail))


@app.exception_handler(Exception)
async def unexpected_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    return error_response(500, "internal_error", "The event could not be processed.")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/process-event",
    response_model=ProcessedEvent,
    responses={422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
def process_event(payload: LogisticsMessage) -> ProcessedEvent:
    return process_logistics_message(payload)


@app.post(
    "/process-event/async",
    response_model=AsyncJobAccepted,
    status_code=202,
    responses={422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
def queue_process_event(payload: LogisticsMessage, background_tasks: BackgroundTasks) -> AsyncJobAccepted:
    job_id = str(uuid4())
    with JOBS_LOCK:
        JOBS[job_id] = AsyncJobStatus(job_id=job_id, status=JobStatus.queued)
    background_tasks.add_task(run_background_job, job_id, payload)
    return AsyncJobAccepted(job_id=job_id, status=JobStatus.queued, status_url=f"/process-event/jobs/{job_id}")


@app.get(
    "/process-event/jobs/{job_id}",
    response_model=AsyncJobStatus,
    responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
def get_process_event_job(job_id: str) -> AsyncJobStatus:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} was not found.")
    return job
