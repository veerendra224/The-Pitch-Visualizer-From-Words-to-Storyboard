import base64
import hashlib
import os
import urllib.request
from pathlib import Path
from app.config import settings


class ImageGenerationError(RuntimeError):
    pass


class ImageService:
    def __init__(self):
        self.output_dir = Path("app/static/generated")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate(self, prompt: str, style: str, aspect_ratio: str = "16:9") -> str:
        provider = settings.image_provider
        if provider == "openai":
            return self._generate_openai(prompt, aspect_ratio)
        if provider == "stability":
            return self._generate_stability(prompt, aspect_ratio)
        return self._generate_mock(prompt, style, aspect_ratio)

    # OpenAI DALL-E 3
    def _generate_openai(self, prompt: str, aspect_ratio: str = "16:9") -> str:
        if not settings.openai_api_key:
            raise ImageGenerationError(
                "OPENAI_API_KEY is missing. Set it in your .env file or use IMAGE_PROVIDER=mock."
            )
        try:
            from openai import OpenAI

            client = OpenAI(api_key=settings.openai_api_key)

            size = "1792x1024" if aspect_ratio == "16:9" else "1024x1024"
            model = settings.openai_image_model 

            result = client.images.generate(
                model=model,
                prompt=prompt,
                size=size,
                response_format="b64_json",
                n=1,
            )
            image_b64 = result.data[0].b64_json
            if not image_b64:
                url = result.data[0].url
                return self._download_and_save(url, prompt)

            raw = base64.b64decode(image_b64)
            file_name = f"panel_{hashlib.md5(prompt.encode()).hexdigest()[:12]}.png"
            path = self.output_dir / file_name
            path.write_bytes(raw)
            return f"/static/generated/{file_name}"
        except Exception as exc:
            raise ImageGenerationError(f"OpenAI image generation failed: {exc}") from exc

    # Stability AI (Stable Image Core)
    def _generate_stability(self, prompt: str, aspect_ratio: str = "16:9") -> str:
        if not settings.stability_api_key:
            raise ImageGenerationError(
                "STABILITY_API_KEY is missing. Set it in your .env file or use IMAGE_PROVIDER=mock."
            )
        try:
            import requests 

            aspect = "16:9" if aspect_ratio == "16:9" else "1:1"
            response = requests.post(
                "https://api.stability.ai/v2beta/stable-image/generate/core",
                headers={
                    "Authorization": f"Bearer {settings.stability_api_key}",
                    "Accept": "image/*",
                },
                files={"none": ""},
                data={
                    "prompt": prompt,
                    "aspect_ratio": aspect,
                    "output_format": "png",
                },
                timeout=60,
            )
            if response.status_code != 200:
                raise ImageGenerationError(
                    f"Stability AI returned {response.status_code}: {response.text[:200]}"
                )
            file_name = f"panel_{hashlib.md5(prompt.encode()).hexdigest()[:12]}.png"
            path = self.output_dir / file_name
            path.write_bytes(response.content)
            return f"/static/generated/{file_name}"
        except ImageGenerationError:
            raise
        except Exception as exc:
            raise ImageGenerationError(f"Stability AI image generation failed: {exc}") from exc

    def _download_and_save(self, url: str, prompt: str) -> str:
        """Save a URL-based image result to disk (used as DALL-E fallback)."""
        file_name = f"panel_{hashlib.md5(prompt.encode()).hexdigest()[:12]}.png"
        path = self.output_dir / file_name
        req = urllib.request.Request(url, headers={"User-Agent": "PitchVisualizer/2.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            path.write_bytes(resp.read())
        return f"/static/generated/{file_name}"

    # Mock provider  — offline-safe placeholder
    def _generate_mock(self, prompt: str, style: str, aspect_ratio: str) -> str:
        from PIL import Image, ImageDraw, ImageFont

        width, height = (1280, 720) if aspect_ratio == "16:9" else (1024, 1024)
        file_name = f"mock_{hashlib.md5((prompt + style).encode()).hexdigest()[:12]}.png"
        path = self.output_dir / file_name

        # Pastel background gradient via horizontal bands
        img = Image.new("RGB", (width, height), color=(235, 243, 255))
        draw = ImageDraw.Draw(img)

        # Subtle gradient bands
        for y in range(height):
            ratio = y / height
            r = int(235 + (220 - 235) * ratio)
            g = int(243 + (230 - 243) * ratio)
            b = int(255 + (245 - 255) * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        # Card background
        draw.rounded_rectangle(
            (32, 32, width - 32, height - 32),
            radius=24,
            outline=(52, 92, 148),
            width=3,
            fill=(255, 255, 255, 230),
        )

        # Try system fonts; fall back gracefully
        def _font(name: str, size: int):
            candidates = [
                name,
                f"/usr/share/fonts/truetype/dejavu/{name}",
                f"/usr/share/fonts/truetype/liberation/Liberation{name}",
            ]
            for c in candidates:
                try:
                    return ImageFont.truetype(c, size)
                except Exception:
                    pass
            return ImageFont.load_default()

        title_font = _font("DejaVuSans-Bold.ttf", 36)
        body_font = _font("DejaVuSans.ttf", 22)
        small_font = _font("DejaVuSans.ttf", 17)

        # Header
        draw.text((70, 60), "🎬  Mock Storyboard Panel", fill=(25, 43, 74), font=title_font)
        draw.text((70, 110), f"Style: {style}", fill=(70, 90, 110), font=body_font)
        draw.line([(70, 148), (width - 70, 148)], fill=(200, 215, 235), width=2)

        # Prompt text
        wrapped = _wrap(prompt, 82)
        y = 165
        for line in wrapped[:13]:
            draw.text((70, y), line, fill=(40, 40, 55), font=small_font)
            y += 30

        # Footer banner
        banner_y = height - 130
        draw.rounded_rectangle(
            (70, banner_y, width - 70, banner_y + 75),
            radius=14,
            outline=(160, 190, 220),
            width=2,
            fill=(240, 247, 255),
        )
        draw.text(
            (95, banner_y + 14),
            "Offline mock panel — set IMAGE_PROVIDER=openai or IMAGE_PROVIDER=stability for real AI images.",
            fill=(80, 100, 130),
            font=small_font,
        )
        draw.text(
            (95, banner_y + 40),
            "All prompt engineering, segmentation, and storyboard logic is fully functional.",
            fill=(80, 100, 130),
            font=small_font,
        )

        img.save(path)
        return f"/static/generated/{file_name}"


def _wrap(text: str, max_chars: int):
    words = text.split()
    lines, current = [], []
    for word in words:
        test = " ".join(current + [word])
        if len(test) <= max_chars:
            current.append(word)
        else:
            if current:
                lines.append(" ".join(current))
            current = [word]
    if current:
        lines.append(" ".join(current))
    return lines