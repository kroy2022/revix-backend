from enum import Enum

class DocumentStatus(Enum):
    PENDING = 1
    UPLOADING = 2
    UPLOADED = 3
    PROCESSING = 4
    COMPLETED = 5
    FAILED = 6

class StudySetStatus(Enum):
    UPLOADING = 1
    PROCESSING_DOCUMENTS = 2 # once here begin polling from document status 
    GENERATING_TOPICS = 3   
    GENERATING_FLASHCARDS = 4
    COMPLETED = 5
    FAILED = 6