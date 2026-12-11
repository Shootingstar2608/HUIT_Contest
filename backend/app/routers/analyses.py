from fastapi import APIRouter

from app import db, repository as repo
from app.errors import ApiError
from app.jobs import queue
from app.schemas_workspace import AnalysisOut, AnalysisRequestIn, AnalysisSummary
from app.services import turnguard_adapter as adapter

router = APIRouter(prefix="/api", tags=["analyses"])


@router.post("/conversations/{cid}/analyses", response_model=AnalysisSummary, status_code=202)
def request_analysis(cid: str, body: AnalysisRequestIn):
    """Yêu cầu phân tích revision hiện tại. Trả mã tác vụ; theo dõi bằng GET /api/analyses/{id}."""
    try:
        adapter._check_method(body.method)
    except adapter.ModelUnavailable as exc:
        raise ApiError(503, "model_unavailable", str(exc), "method") from exc
    except ValueError as exc:
        raise ApiError(422, "invalid_method", str(exc), "method") from exc
    summary, created = repo.create_analysis(cid, body.method, adapter.model_version(body.method))
    if created:
        try:
            queue.submit(summary.id)
        except ApiError:
            with db.tx() as conn:
                conn.execute("UPDATE analyses SET status='failed', error=?, finished_at=? WHERE id=?",
                             ("Hàng đợi đầy.", db.now(), summary.id))
            raise
    return summary


@router.get("/conversations/{cid}/analyses", response_model=list[AnalysisSummary])
def list_analyses(cid: str):
    return repo.list_analyses(cid)


@router.get("/analyses/{aid}", response_model=AnalysisOut)
def get_analysis(aid: str):
    return repo.get_analysis(aid)[0]


@router.get("/analyses/{aid}/input")
def get_analysis_input(aid: str):
    """Ảnh chụp đầu vào đã dùng cho lần phân tích (để mở lại/đối chiếu)."""
    return repo.get_analysis(aid, with_snapshot=True)[1]
