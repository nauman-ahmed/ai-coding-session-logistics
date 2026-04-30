from __future__ import annotations

import re
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


SHIPMENT_ID_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9-]{4,39}$", re.I)
CARRIER_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9 &.'-]{1,49}$", re.I)


class EventType(str, Enum):
    pickup = "pickup"
    in_transit = "in_transit"
    delayed = "delayed"
    delivered = "delivered"
    exception = "exception"
    unknown = "unknown"


class ExtractionSource(str, Enum):
    llm = "llm"
    fallback = "fallback"


class JobStatus(str, Enum):
    queued = "queued"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class LogisticsMessage(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    message: str = Field(
        ...,
        min_length=5,
        max_length=2000,
        examples=["Shipment TRK123 was delayed in Berlin. ETA 2026-05-02."],
    )
    shipment_id: str | None = Field(default=None, min_length=5, max_length=40, examples=["TRK123"])
    carrier: str | None = Field(default=None, min_length=2, max_length=50, examples=["DHL"])

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        if not any(character.isalnum() for character in value):
            raise ValueError("message must contain letters or numbers")
        if any(ord(character) < 32 and character not in "\n\r\t" for character in value):
            raise ValueError("message contains unsupported control characters")
        return value

    @field_validator("shipment_id")
    @classmethod
    def validate_shipment_id(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.upper()
        if not SHIPMENT_ID_PATTERN.fullmatch(normalized):
            raise ValueError("shipment_id must be 5-40 characters and contain only letters, numbers, or hyphens")
        return normalized

    @field_validator("carrier")
    @classmethod
    def validate_carrier(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not CARRIER_PATTERN.fullmatch(value):
            raise ValueError("carrier contains unsupported characters")
        return value


class ExtractedMetadata(BaseModel):
    has_delay: bool
    has_exception: bool
    message_length: int = Field(..., ge=0)
    extraction_source: ExtractionSource
    fallback_reason: str | None = None


class LLMEventExtraction(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    event_type: EventType
    shipment_id: str | None = None
    carrier: str | None = None
    location: str | None = Field(default=None, max_length=120)
    eta: str | None = Field(default=None, max_length=80)
    confidence: float = Field(..., ge=0, le=1)

    @field_validator("shipment_id")
    @classmethod
    def validate_extracted_shipment_id(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.upper()
        if not SHIPMENT_ID_PATTERN.fullmatch(normalized):
            raise ValueError("shipment_id must be 5-40 characters and contain only letters, numbers, or hyphens")
        return normalized

    @field_validator("carrier")
    @classmethod
    def validate_extracted_carrier(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not CARRIER_PATTERN.fullmatch(value):
            raise ValueError("carrier contains unsupported characters")
        return value


class ProcessedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_type: EventType
    shipment_id: str | None
    carrier: str | None
    location: str | None
    eta: str | None
    confidence: float = Field(..., ge=0, le=1)
    summary: str
    raw_message: str
    extracted: ExtractedMetadata


class AsyncJobAccepted(BaseModel):
    job_id: str
    status: JobStatus
    status_url: str


class AsyncJobStatus(BaseModel):
    job_id: str
    status: JobStatus
    result: ProcessedEvent | None = None
    error: str | None = None


class ErrorDetail(BaseModel):
    field: str
    message: str
    type: str


class ErrorResponse(BaseModel):
    error: dict[str, Any]
