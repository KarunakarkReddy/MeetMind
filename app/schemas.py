from pydantic import BaseModel, Field, HttpUrl


class MeetingCreate(BaseModel):
    recording_url: HttpUrl
    title: str = Field(default="Untitled meeting", max_length=300)


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
