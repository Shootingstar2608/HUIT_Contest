from fastapi import APIRouter, HTTPException

from app.schemas import ScenarioDetail, ScenarioSummary
from app.services.turnguard_adapter import get_scenario, list_scenarios

router = APIRouter(prefix="/api/scenarios", tags=["scenarios"])


@router.get("", response_model=list[ScenarioSummary])
def get_scenarios() -> list[ScenarioSummary]:
    return list_scenarios()


@router.get("/{scenario_id}", response_model=ScenarioDetail)
def get_scenario_detail(scenario_id: str) -> ScenarioDetail:
    scenario = get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(
            status_code=404,
            detail=f"Không tìm thấy tình huống '{scenario_id}'",
        )
    return scenario
