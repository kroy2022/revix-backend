from uuid import UUID
from clients import get_qstash_client
from app.study_sets.schemas.responses import ProcessStudySetResponse
import os

client = get_qstash_client()

def queue_study_set(set_id: UUID) -> ProcessStudySetResponse:
    res = client.message.publish_json(
        url=f"{os.getenv('BACKEND_URL')}/webhooks/qstash/process-set",
        body={
            "set_id": set_id
        },
        headers={
            "test-header": "test-value",
        },
    )
    print(res.message_id)

    return ProcessStudySetResponse(
        set_id=set_id, 
        message_id=res.message_id, 
        status="processing", 
        message="Your study set is being processed. You can safely close this window."
    )
