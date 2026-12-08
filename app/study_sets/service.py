import uuid
from uuid import UUID
from datetime import datetime
from app.global_schemas.study_set import StudySet, LastActivity
from app.global_schemas.creation_states import StudySetStatus
from app.study_sets.schemas.responses import InitializeStudySetResponse
from app.study_sets.set_creation.create_set import create_set_controller
from app.clients import get_supabase_client
from app.study_sets.workflows.process_set import process_set_controller

supabase = get_supabase_client()

def update_study_set_status(set_id, new_status):
    supabase.table("study_sets").update({"status": new_status}).eq("set_id", set_id).execute()

def initialize_study_set(user_id: UUID) -> InitializeStudySetResponse:
    study_set = {
        "set_id": str(uuid.uuid4()),
        "owner_id": user_id,
        "title": f"Untitled - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "last_activity": {
            "at": datetime.now(),
            "kind": "created"
        },
        "status": StudySetStatus.UPLOADING.name
    }
    supabase.table("study_sets").insert(study_set).execute()

    return InitializeStudySetResponse(set_id=study_set["set_id"])


def process_study_set(set_id: UUID):
    return process_set_controller(set_id)
