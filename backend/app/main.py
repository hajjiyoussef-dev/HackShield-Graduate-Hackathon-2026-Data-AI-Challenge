"""HTTP entry point for VeriClaim's claims analysis service."""

import json
from pathlib import Path
from time import perf_counter
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .claim_decision import analyze_claim
from .claim_validation import validate_claim
from .estimate_parser import parse_estimate
from .llm import model_enabled
from .policy_rag import draft_policy_explanation
from .policy_repository import PolicyRepository


app = FastAPI(title="VeriClaim")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["POST"],
)
policies = PolicyRepository()


@app.post("/api/v1/claims/analyze")
def analyze_claim_request(
    claim: str = Form(...),
    files: Optional[list[UploadFile]] = File(None),
) -> dict:
    started = perf_counter()
    try:
        claim_input = validate_claim(json.loads(claim))
    except json.JSONDecodeError as error:
        raise HTTPException(status_code=422, detail="claim must contain valid JSON") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    estimate = None
    if files:
        if len(files) > 1:
            raise HTTPException(status_code=422, detail="Upload at most one repair estimate")
        upload = files[0]
        filename = (upload.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
        if Path(filename).suffix.lower() not in {".txt", ".pdf"}:
            raise HTTPException(status_code=415, detail="Upload a .txt or .pdf repair estimate")
        estimate = parse_estimate(filename, upload.file.read())

    policy = policies.find_by_id(claim_input.policy_id)
    result = analyze_claim(claim_input, policy, estimate)
    if model_enabled():
        draft = draft_policy_explanation(result)
        if draft is not None:
            result["generated_explanation"] = draft
    result["processing_time_ms"] = round((perf_counter() - started) * 1000, 2)
    return result
