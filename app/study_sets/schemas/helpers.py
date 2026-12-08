from typing import Annotated, Literal, Union
from pydantic import BaseModel, Field

class Citation(BaseModel):
    document_id: str
    page_number: int
    exact_text_quote: str

class ClozeItem(BaseModel):
    id: str                  # "c1", "c2" - must match {{c1}} in text
    answer: str
    hint: str | None         # nullable instead of optional

class SequentialStep(BaseModel):
    content: str             # list order IS the correct order; ids added in code

class QuestionAnswerCard(BaseModel):
    type: Literal["question_answer"]
    prompt: str
    answer: str
    explanation: str
    citations: list[Citation]

class ClozeDeletionCard(BaseModel):
    type: Literal["cloze_deletion"]
    prompt: str
    text: str
    clozes: list[ClozeItem]
    explanation: str
    citations: list[Citation]

class SequentialCard(BaseModel):
    type: Literal["sequential"]
    prompt: str
    steps: list[SequentialStep]
    explanation: str
    citations: list[Citation]

Flashcard = Union[QuestionAnswerCard, ClozeDeletionCard, SequentialCard]

class TopicResult(BaseModel):
    topic_title: str
    topic_description: str # havent tested with this -> is this too much??
    flashcards: list[Flashcard]