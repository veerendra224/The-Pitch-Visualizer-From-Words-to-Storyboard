from typing import List


class PromptEngineer:
    """
    Transforms a plain narrative sentence into a rich, image-ready prompt.

    Design choices:
    - Adds scene role context (opening / middle / closing).
    - Wraps the sentence in business-story framing.
    - Appends visual composition hints and a negative constraint (no text overlay).
    - Appends the chosen style to every prompt for cross-panel consistency.
    - Optionally uses an LLM (Anthropic Claude or OpenAI) to further supercharge
      the prompt before returning it (LLM_PROVIDER env var).
    """

    def __init__(self, style: str):
        self.style = style

    def build_prompt(self, sentence: str, scene_index: int, total_scenes: int) -> str:
        scene_role = self._scene_role(scene_index, total_scenes)
        core = sentence.strip().rstrip(".")
        base_prompt = (
            f"Storyboard panel {scene_index + 1} of {total_scenes}. {scene_role}. "
            f"Visualize this business story moment: {core}. "
            f"Show a clear focal subject, realistic professional environment, expressive body language, "
            f"strong directional lighting, rich visual detail, cinematic wide-angle composition, "
            f"subtle environmental storytelling cues in the background, no text overlay, "
            f"style: {self.style}."
        )
        return base_prompt

    def build_prompts_with_llm(
        self, sentences: List[str]
    ) -> List[str]:
        """
        Optional LLM-powered prompt refinement (Bonus objective).
        Sends all sentences to Claude or OpenAI in one call and returns
        a list of highly detailed artistic prompts.
        Falls back to rule-based build_prompt() if no LLM is configured.
        """
        from app.config import settings

        if settings.llm_provider == "anthropic" and settings.anthropic_api_key:
            return self._refine_with_anthropic(sentences)
        if settings.llm_provider == "openai" and settings.openai_api_key:
            return self._refine_with_openai(sentences)
        # Fallback: rule-based
        return [self.build_prompt(s, i, len(sentences)) for i, s in enumerate(sentences)]

    def _refine_with_anthropic(self, sentences: List[str]) -> List[str]:
        """Use Claude to turn each sentence into a vivid image prompt."""
        try:
            import anthropic

            client = anthropic.Anthropic(api_key=__import__("app.config", fromlist=["settings"]).settings.anthropic_api_key)
            numbered = "\n".join(f"{i+1}. {s}" for i, s in enumerate(sentences))
            system = (
                "You are an expert storyboard art director. "
                "Given a list of business narrative sentences, return ONLY a JSON array of strings. "
                "Each string is a highly detailed, visually imaginative, cinematic image generation prompt "
                f"for the corresponding sentence, always ending with: style: {self.style}. "
                "Output ONLY the JSON array, no explanation, no markdown."
            )
            message = client.messages.create(
                model="claude-opus-4-5-20251101",
                max_tokens=1500,
                messages=[{"role": "user", "content": f"Sentences:\n{numbered}"}],
                system=system,
            )
            import json
            raw = message.content[0].text.strip()
            prompts = json.loads(raw)
            if isinstance(prompts, list) and len(prompts) == len(sentences):
                return prompts
        except Exception:
            pass
        return [self.build_prompt(s, i, len(sentences)) for i, s in enumerate(sentences)]

    def _refine_with_openai(self, sentences: List[str]) -> List[str]:
        """Use OpenAI Chat to turn each sentence into a vivid image prompt."""
        try:
            from openai import OpenAI
            from app.config import settings
            import json

            client = OpenAI(api_key=settings.openai_api_key)
            numbered = "\n".join(f"{i+1}. {s}" for i, s in enumerate(sentences))
            completion = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert storyboard art director. "
                            "Given a list of business narrative sentences, return ONLY a JSON array of strings. "
                            "Each string is a highly detailed, visually imaginative, cinematic image generation prompt "
                            f"for the corresponding sentence, always ending with: style: {self.style}. "
                            "Output ONLY the JSON array, no explanation, no markdown."
                        ),
                    },
                    {"role": "user", "content": f"Sentences:\n{numbered}"},
                ],
                max_tokens=1500,
            )
            raw = completion.choices[0].message.content.strip()
            prompts = json.loads(raw)
            if isinstance(prompts, list) and len(prompts) == len(sentences):
                return prompts
        except Exception:
            pass
        return [self.build_prompt(s, i, len(sentences)) for i, s in enumerate(sentences)]

    def _scene_role(self, idx: int, total: int) -> str:
        if idx == 0:
            return "Opening scene that establishes the customer context and initial challenge"
        if idx == total - 1:
            return "Closing scene that highlights the business outcome and emotional payoff"
        return "Middle scene that shows the turning point, product impact, or transformation"
