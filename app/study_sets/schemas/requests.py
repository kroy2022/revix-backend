from pydantic import BaseModel
from uuid import UUID 

"""
/study-set/
"""
class InitializeStudySetRequest(BaseModel):
    user_id: UUID 

"""

Webhook response
/webhooks/qstash/process-set
"""
class ProcessStudySetRequest(BaseModel):
    set_id: UUID