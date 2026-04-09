from app.models import Scene, StoryboardResponse
from app.services.segmenter import NarrativeSegmenter
from app.services.prompt_engineer import PromptEngineer
from app.services.image_service import ImageService
from app.config import settings


class StoryboardService:
    def __init__(self):
        self.segmenter = NarrativeSegmenter()
        self.image_service = ImageService()

    def create_storyboard(
        self, narrative: str, style: str, aspect_ratio: str = "16:9"
    ) -> StoryboardResponse:
        # Step 1: Segment narrative into scenes
        segments = self.segmenter.segment(narrative, max_scenes=settings.max_scenes)

        # Step 2: Build image-ready prompts (with optional LLM refinement)
        engineer = PromptEngineer(style)
        using_llm = settings.llm_provider != "none"
        if using_llm:
            prompts = engineer.build_prompts_with_llm(segments)
            baseline = [engineer.build_prompt(s, i, len(segments)) for i, s in enumerate(segments)]
            llm_succeeded = prompts != baseline
        else:
            prompts = [engineer.build_prompt(s, i, len(segments)) for i, s in enumerate(segments)]
            llm_succeeded = False

        # Step 3: Generate one image per scene
        scenes = []
        for idx, (segment, prompt) in enumerate(zip(segments, prompts)):
            image_url = self.image_service.generate(
                prompt=prompt, style=style, aspect_ratio=aspect_ratio
            )
            scenes.append(
                Scene(
                    index=idx + 1,
                    text_segment=segment,
                    enhanced_prompt=prompt,
                    image_url=image_url,
                    llm_refined=llm_succeeded,
                )
            )

        title = self._derive_title(narrative)
        return StoryboardResponse(
            title=title,
            style=style,
            scenes=scenes,
            llm_provider_used=settings.llm_provider if llm_succeeded else "none",
        )

    @staticmethod
    def _derive_title(narrative: str) -> str:
        words = [w.strip(".,!?") for w in narrative.split()[:8]]
        return " ".join(words).title() or "Generated Storyboard"
