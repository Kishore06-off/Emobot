"""
Enhanced Emotion Analysis Processor

This module provides a compatibility wrapper around the core NLP processor.
The previous implementation was incomplete and not wired into the runtime,
so this version keeps the public class importable without introducing a
separate divergent code path.
"""

from typing import Dict, Optional

from emobot.nlp.processor import NLPProcessor


class EnhancedNLPProcessor(NLPProcessor):
    """Compatibility wrapper for the enhanced NLP module."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    async def process(self, raw_text: str, user_id: Optional[str] = None) -> Dict[str, float]:
        return await super().process(raw_text)
