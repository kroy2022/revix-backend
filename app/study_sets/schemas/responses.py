from pydantic import BaseModel
from uuid import UUID

"""
/study-sets/
"""
class InitializeStudySetResponse(BaseModel):
    set_id: UUID

"""
/study-set/{set_id}/process
"""
class ProcessStudySetResponse(BaseModel):
    set_id: UUID
    message_id: str
    status: str
    message: str