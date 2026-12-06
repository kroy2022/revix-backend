from datetime import datetime
from uuid import UUID
from pydantic import BaseModel
from app.global_schemas.creation_states import StudySetStatus

class LastActivity(BaseModel):
    at: datetime
    kind: str

class StudySet(BaseModel):
    set_id: UUID
    owner_id: UUID
    title: str
    last_activity: LastActivity
    status: StudySetStatus