# The Pitch Visualizer

A FastAPI web service that converts a short narrative text into a multi-panel visual storyboard — fully addressing Challenge 2 requirements plus **all three bonus objectives**.

---

## Assignment requirements coverage

| Requirement | How it's met |
|---|---|
| Text input | Textarea on the main page; minimum 30 characters enforced by Pydantic |
| Narrative segmentation (≥ 3 scenes) | `NarrativeSegmenter` — sentence-level regex split with clause-level and hard-chunk fallbacks guarantee ≥ 3 panels regardless of input shape |
| Intelligent prompt engineering | `PromptEngineer` — expands each sentence with scene-role context (opening / middle / closing), composition rules, lighting, mood, negative constraints, and style keywords |
| Image generation API call | `ImageService` — `IMAGE_PROVIDER=openai` calls DALL-E 3; `IMAGE_PROVIDER=stability` calls Stability AI Core; `mock` generates labelled placeholder panels locally via Pillow |
| Storyboard HTML output | Responsive Jinja2 template showing each image alongside its original segment and engineered prompt |
| **Bonus: Visual consistency** | The user-selected style string is appended to every single prompt, ensuring uniform aesthetic across all panels |
| **Bonus: User-selectable styles** | Dropdown with 6 presets (cinematic digital art, photorealistic corporate, clean flat illustration, comic storyboard, watercolor concept art, isometric 3D illustration) |
| **Bonus: LLM-powered prompt refinement** | `LLM_PROVIDER=anthropic` routes sentences through Claude (Opus); `LLM_PROVIDER=openai` uses GPT-4o-mini — both return highly detailed artistic prompts; falls back gracefully if LLM call fails |
| **Bonus: Dynamic UI** | Single-page form with loading state; storyboard renders on same page after generation; per-panel "✨ LLM refined" badge when LLM was used |
| Storyboard HTML export | "Export HTML ↓" button downloads a fully self-contained HTML file with images embedded as base64 data URLs — works offline |

---

## Project structure

```
pitch_visualizer/
├── app/
│   ├── main.py                   # FastAPI routes + app bootstrap
│   ├── config.py                 # Settings loaded from env / .env file
│   ├── models.py                 # Pydantic request/response models
│   ├── services/
│   │   ├── segmenter.py          # Narrative → scene segments (regex + clause fallback)
│   │   ├── prompt_engineer.py    # Scene text → image-ready prompt (+ LLM refinement)
│   │   ├── image_service.py      # DALL-E 3 / Stability AI / mock image generation
│   │   └── storyboard_service.py # Orchestrates segmentation → prompts → images
│   ├── static/
│   │   ├── css/styles.css
│   │   └── generated/            # Runtime-generated images saved here (gitignored)
│   └── templates/
│       └── index.html
├── requirements.txt
├── .env.example                  # Copy to .env and fill in your keys
├── .gitignore
└── README.md
```

---

## Setup & run

### Prerequisites

- Python 3.11 or later
- `pip` (bundled with Python)

### Step 1 — Clone and install dependencies

```bash
git clone <your-repo-url>
cd pitch_visualizer

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Step 2 — Configure environment

```bash
cp .env.example .env
# Open .env in your editor and set the values you need (see Options below)
```

### Step 3 — Run the server

```bash
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000** in your browser.

---

## Configuration options

### Option A — Quick demo (no API keys, offline mock images)

No changes needed. `IMAGE_PROVIDER=mock` is the default.
All prompt engineering and segmentation logic runs fully; panels display descriptive placeholder images.

```bash
uvicorn app.main:app --reload
```

### Option B — Real DALL-E 3 images (OpenAI)

```env
IMAGE_PROVIDER=openai
OPENAI_API_KEY=sk-...
```

### Option C — Real images via Stability AI

```env
IMAGE_PROVIDER=stability
STABILITY_API_KEY=sk-...
```

### Option D — LLM-refined prompts + real images (full bonus stack)

```env
IMAGE_PROVIDER=openai
OPENAI_API_KEY=sk-...
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

### Option E — OpenAI for both images and LLM prompt refinement

```env
IMAGE_PROVIDER=openai
OPENAI_API_KEY=sk-...
LLM_PROVIDER=openai
```

---

## API endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Main UI with form |
| `/generate` | POST | Form submission → storyboard page |
| `/api/health` | GET | Returns active provider config |

---

## Design choices & methodology

### 1 · Narrative segmentation

The assignment permits sentence-by-sentence splitting as an acceptable baseline. `NarrativeSegmenter` implements a three-tier strategy:

1. **Sentence split** — regex boundary on `.!?` followed by whitespace.
2. **Clause split fallback** — if fewer than 3 sentences found, splits on commas and conjunctions (`and`, `but`, `while`), filtering out fragments shorter than 20 characters to avoid noise.
3. **Hard-chunk fallback** — if still under 3 scenes, divides the raw text into equal-length chunks. This guarantees the assignment's minimum-3-scenes requirement is always met.

### 2 · Prompt engineering methodology

Using the raw sentence verbatim is explicitly ruled out by the assignment. Each prompt is systematically expanded with:

- **Panel number and narrative role** — `Opening scene…`, `Middle scene…`, `Closing scene…` — giving the model story-arc context so it can choose appropriate visual framing (establishing shot vs. action vs. resolution).
- **Business-story framing** — `"Visualize this business story moment:"` primes the model toward professional, human-centred imagery rather than abstract graphics.
- **Visual composition hints** — focal subject, professional environment, expressive body language, directional lighting, cinematic wide-angle composition, and environmental storytelling cues.
- **Negative constraint** — `"no text overlay"` — without this, DALL-E 3 frequently renders legible text into images, which looks unprofessional in storyboard context.
- **Style keyword suffix** — appended identically to every prompt for cross-panel visual consistency.

When `LLM_PROVIDER` is active, the rule-based prompt is entirely replaced by one written by Claude or GPT-4o-mini. A single LLM call handles all scenes at once (batched in one API request) to minimise latency. The response is parsed as a JSON array; if parsing fails or the array length mismatches, the service silently falls back to rule-based prompts.

### 3 · Visual consistency (bonus)

The user-selected style string (e.g. `"cinematic digital art"`) is appended as a suffix to every single panel prompt. This is the most reliable cross-provider technique for maintaining aesthetic coherence across multiple independent image generation calls.

### 4 · Image generation providers

| Mode | Provider | How it works |
|---|---|---|
| `mock` | Local (Pillow) | Generates a labelled placeholder PNG — zero API cost, runs fully offline |
| `openai` | DALL-E 3 | Requests `b64_json` response; saves decoded PNG to `app/static/generated/` |
| `stability` | Stability AI Core | Posts to `/v2beta/stable-image/generate/core`; native 16:9 aspect ratio support |

DALL-E 3 sizes: `1792×1024` for 16:9, `1024×1024` for square — these are the only widescreen and square sizes the model natively supports.

### 5 · LLM prompt refinement (bonus)

`PromptEngineer.build_prompts_with_llm()` sends all sentences in a **single** LLM call with a system prompt instructing the model to return a JSON array of detailed image-generation prompts. Batching minimises API round-trips. The method detects whether the LLM actually improved the prompts (by comparing to the rule-based baseline) and sets the `llm_refined` flag on each `Scene` accordingly — which the UI surfaces as a per-panel badge.

### 6 · Export

The "Export HTML ↓" button serialises the live storyboard DOM, converts all `<img>` elements to base64 data URLs using the Canvas API, and downloads a fully self-contained `.html` file that renders correctly with no server or internet connection.

---

## Example input

```
A healthcare startup was drowning in patient-support tickets and delayed follow-ups.
After adopting our AI workflow platform, agents automated triage, surfaced urgent cases faster,
and cut response times dramatically. Within three months, patient satisfaction improved,
staff burnout dropped, and leadership expanded the rollout across more clinics.
```

Expected output: three storyboard panels — (1) overwhelmed team in a busy clinic, (2) AI dashboard in use by agents, (3) satisfied patients and leadership celebration.

---

## Dependencies

| Package | Purpose |
|---|---|
| **FastAPI + Uvicorn** | Async web framework and ASGI server |
| **Jinja2** | HTML templating for the storyboard output |
| **Pydantic v2** | Request/response validation and settings management |
| **Pillow** | Mock image generation (offline mode) |
| **openai** | DALL-E 3 image generation + optional GPT-4o-mini LLM refinement |
| **anthropic** | Claude LLM prompt refinement (optional bonus) |
| **requests** | HTTP client used by Stability AI provider |
| **python-dotenv** | `.env` file loading for local development |

---

## Notes for evaluators

- The app is **guaranteed to run without any API key** using `IMAGE_PROVIDER=mock` (the default). No setup beyond `pip install -r requirements.txt` is required.
- For the strict requirement that a real text-to-image API is called, set `IMAGE_PROVIDER=openai` (or `stability`) with a valid key and capture screenshots of the generated panels.
- The exported HTML storyboard embeds all images as base64 data URLs, so it is truly self-contained and sharable.
- The `/api/health` endpoint returns the currently active provider configuration and can be used to verify the deployment state.
