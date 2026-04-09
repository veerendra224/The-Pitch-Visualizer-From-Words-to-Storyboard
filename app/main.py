from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app.models import StoryboardRequest
from app.services.storyboard_service import StoryboardService
from app.config import settings

app = FastAPI(title="The Pitch Visualizer", version="2.0.0")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")
service = StoryboardService()

STYLE_OPTIONS = [
    "cinematic digital art",
    "photorealistic corporate",
    "clean flat illustration",
    "comic storyboard",
    "watercolor concept art",
    "isometric 3D illustration",
]

ASPECT_OPTIONS = [
    ("16:9", "Widescreen 16:9"),
    ("1:1", "Square 1:1"),
]

SAMPLE_TEXT = (
    "A healthcare startup was drowning in patient-support tickets and delayed follow-ups. "
    "After adopting our AI workflow platform, agents automated triage, surfaced urgent cases faster, "
    "and cut response times dramatically. "
    "Within three months, patient satisfaction improved, staff burnout dropped, "
    "and leadership expanded the rollout across more clinics."
)


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "styles": STYLE_OPTIONS,
            "aspect_options": ASPECT_OPTIONS,
            "storyboard": None,
            "error": None,
            "sample_text": SAMPLE_TEXT,
            "selected_style": settings.default_style,
            "selected_aspect": "16:9",
            "image_provider": settings.image_provider,
            "llm_provider": settings.llm_provider,
        },
    )


@app.post("/generate", response_class=HTMLResponse)
def generate_storyboard(
    request: Request,
    narrative: str = Form(...),
    style: str = Form("cinematic digital art"),
    aspect_ratio: str = Form("16:9"),
):
    try:
        payload = StoryboardRequest(narrative=narrative, style=style, aspect_ratio=aspect_ratio)
        storyboard = service.create_storyboard(payload.narrative, payload.style, payload.aspect_ratio)
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "styles": STYLE_OPTIONS,
                "aspect_options": ASPECT_OPTIONS,
                "storyboard": storyboard,
                "selected_style": style,
                "selected_aspect": aspect_ratio,
                "error": None,
                "sample_text": narrative,
                "image_provider": settings.image_provider,
                "llm_provider": settings.llm_provider,
            },
        )
    except Exception as exc:
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "styles": STYLE_OPTIONS,
                "aspect_options": ASPECT_OPTIONS,
                "storyboard": None,
                "selected_style": style,
                "selected_aspect": aspect_ratio,
                "error": str(exc),
                "sample_text": narrative,
                "image_provider": settings.image_provider,
                "llm_provider": settings.llm_provider,
            },
        )


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "image_provider": settings.image_provider,
        "llm_provider": settings.llm_provider,
    }