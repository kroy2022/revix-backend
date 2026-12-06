from fastapi import APIRouter, Request, status
from app.study_sets.schemas.requests import InitializeStudySetRequest, ProcessStudySetRequest
from app.study_sets.schemas.responses import InitializeStudySetResponse, ProcessStudySetResponse
from app.queues.study_set_queue import queue_study_set
from app.study_sets import service
from uuid import UUID

router = APIRouter(prefix="/study-set")

@router.post("/")
def initialize_study_set(request: InitializeStudySetRequest) -> InitializeStudySetResponse:
    return service.initialize_study_set(request.user_id)

@router.post(
    "/{set_id}/process",
    response_model=ProcessStudySetResponse,
    status_code=status.HTTP_202_ACCEPTED
)
def process_study_set(
    set_id: UUID
) -> ProcessStudySetResponse:

    return queue_study_set(set_id)