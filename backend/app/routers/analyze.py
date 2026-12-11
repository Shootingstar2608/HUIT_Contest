from fastapi import APIRouter, HTTPException

from app.schemas import AnalyzeRequest, AnalyzeResponse, AnalyzeTraceResponse
from app.services.turnguard_adapter import ModelUnavailable, analyze_conversation, analyze_trace

router = APIRouter(prefix="/api/analyze", tags=["analyze"])


@router.post("", response_model=AnalyzeResponse)
def post_analyze(payload: AnalyzeRequest) -> AnalyzeResponse:
    try:
        return analyze_conversation(payload)
    except ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/trace", response_model=AnalyzeTraceResponse)
def post_analyze_trace(payload: AnalyzeRequest) -> AnalyzeTraceResponse:
    try:
        return analyze_trace(payload)
    except ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
