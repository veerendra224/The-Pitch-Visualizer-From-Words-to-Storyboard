import re
from typing import List


class NarrativeSegmenter:
    """Simple, dependency-light segmenter.
    Baseline acceptable for assignment: sentence-level segmentation.
    """

    sentence_pattern = re.compile(r'(?<=[.!?])\s+')

    def segment(self, narrative: str, min_scenes: int = 3, max_scenes: int = 6) -> List[str]:
        cleaned = ' '.join(narrative.strip().split())
        raw_sentences = [s.strip() for s in self.sentence_pattern.split(cleaned) if s.strip()]

        if len(raw_sentences) >= min_scenes:
            return raw_sentences[:max_scenes]

        clauses = []
        for sentence in raw_sentences:
            pieces = re.split(r',| and | but | while ', sentence)
            clauses.extend([p.strip(' ,') for p in pieces if len(p.strip()) > 20])
        clauses = [c for c in clauses if c.strip()]
        clauses = [c if c.endswith(('.', '!', '?')) else c + '.' for c in clauses]

        result = clauses[:max_scenes] if len(clauses) >= min_scenes else raw_sentences
        if len(result) < min_scenes and cleaned:
            chunk_size = max(1, len(cleaned) // min_scenes)
            chunks = [cleaned[i:i+chunk_size].strip() for i in range(0, len(cleaned), chunk_size)]
            result = [c + ('' if c.endswith('.') else '...') for c in chunks[:min_scenes]]
        return result[:max_scenes]
