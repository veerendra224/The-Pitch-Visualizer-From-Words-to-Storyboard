from pydantic import BaseModel, Field
from typing import List, Optional


class StoryboardRequest(BaseModel):
    narrative: str = Field(..., min_length=30, description="Narrative text with 3-5 sentences")
    style: str = Field(default="cinematic digital art")
    aspect_ratio: str = Field(default="16:9")


class Scene(BaseModel):
    index: int
    text_segment: str
    enhanced_prompt: str
    image_url: Optional[str] = None
    llm_refined: bool = False  # True if prompt was enhanced by an LLM


class StoryboardResponse(BaseModel):
    title: str
    style: str
    scenes: List[Scene]
    llm_provider_used: str = "none"