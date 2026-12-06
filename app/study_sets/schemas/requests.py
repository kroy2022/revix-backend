from pydantic import BaseModel
from uuid import UUID 

"""
/study-set/
"""
class InitializeStudySetRequest(BaseModel):
    user_id: UUID 

"""
/study-set/{set_id}/process
"""
class ProcessStudySetRequest(BaseModel):
    set_id: UUID