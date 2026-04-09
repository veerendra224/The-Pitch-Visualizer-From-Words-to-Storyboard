import os
from pathlib import Path
from pydantic import BaseModel

# Load .env if present
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass  # python-dotenv is optional


class Settings(BaseModel):
    image_provider: str = os.getenv("IMAGE_PROVIDER", "mock").lower()
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY") or None
    openai_image_model: str = os.getenv("OPENAI_IMAGE_MODEL", "dall-e-3")
    stability_api_key: str | None = os.getenv("STABILITY_API_KEY") or None
    default_style: str = os.getenv("DEFAULT_STYLE", "cinematic digital art")
    max_scenes: int = int(os.getenv("MAX_SCENES", "6"))
    llm_provider: str = os.getenv("LLM_PROVIDER", "none").lower()  # "anthropic", "openai", or "none"
    anthropic_api_key: str | None = os.getenv("ANTHROPIC_API_KEY") or None


settings = Settings()