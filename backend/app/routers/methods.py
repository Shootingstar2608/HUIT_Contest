from fastapi import APIRouter

from app.schemas import AnalysisMethod
from app.services.turnguard_adapter import list_methods

router = APIRouter(prefix="/api/methods", tags=["methods"])


@router.get("", response_model=list[AnalysisMethod])
def get_methods() -> list[AnalysisMethod]:
    return list_methods()
