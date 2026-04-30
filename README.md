# Logistics Event Processor

FastAPI backend with a single logistics processing endpoint.

The service uses an LLM-style extraction boundary: extraction is produced as
JSON, validated against a Pydantic schema, and then safely falls back to the
deterministic parser if the JSON is malformed or fails validation.

## Run

```bash
python -m pip install -r requirements.txt
uvicorn main:app --reload
```

## Synchronous endpoint

`POST /process-event`

Request body:

| Field | Type | Required | Validation |
| --- | --- | --- | --- |
| `message` | string | yes | 5-2000 characters, must include letters or numbers |
| `shipment_id` | string | no | 5-40 letters, numbers, or hyphens |
| `carrier` | string | no | 2-50 supported carrier-name characters |

Example request:

```json
{
  "message": "Shipment TRK123 was delayed in Berlin. ETA 2026-05-02. Carrier DHL."
}
```

## Async background endpoint

`POST /process-event/async`

Queues the same processing work in a FastAPI background task and returns
immediately with `202 Accepted`.

Example response:

```json
{
  "job_id": "04ecb250-01fb-4614-8892-b183fd0a8bf6",
  "status": "queued",
  "status_url": "/process-event/jobs/04ecb250-01fb-4614-8892-b183fd0a8bf6"
}
```

Check job status:

`GET /process-event/jobs/{job_id}`

Example completed response:

```json
{
  "job_id": "04ecb250-01fb-4614-8892-b183fd0a8bf6",
  "status": "completed",
  "result": {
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
  },
  "error": null
}
```

Validation errors return a structured error response:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Invalid logistics message payload.",
    "details": [
      {
        "field": "message",
        "message": "String should have at least 5 characters",
        "type": "string_too_short"
      }
    ]
  }
}
```

Example response:

```json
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
```

If LLM-style JSON validation fails, the endpoint still returns structured
output with fallback metadata:

```json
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
    "extraction_source": "fallback",
    "fallback_reason": "Invalid JSON: expected ident at line 1 column 2"
  }
}
```
