from pydantic import BaseModel
from typing import Optional


class ScamRequest(BaseModel):
    text: str


class ScamResponse(BaseModel):
    label: str
    score: float