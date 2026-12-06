from fastapi import APIRouter, Request, status
from app.queues.study_set_queue import queue_study_set
from app.study_sets import service as study_set_service
from app.study_sets.schemas.requests import ProcessStudySetRequest
from uuid import UUID

router = APIRouter(prefix="/webhooks")

@router.post("/qstash/process-set")
def process_set(request: ProcessStudySetRequest):
    return study_set_service.process_study_set(request.set_id)