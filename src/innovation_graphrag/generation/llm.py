from __future__ import annotations

import logging
import os
import google.generativeai as genai
from typing import Any

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if self.api_key:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
        else:
            self.model = None
            logger.warning("GOOGLE_API_KEY not set. LLM features will be disabled.")

    def generate_draft_content(self, idea: str, context: list[dict[str, Any]]) -> dict[str, str]:
        if not self.model:
            return {
                "abstract": "LLM generation disabled (missing API key).",
                "detailed_description": "Please set GOOGLE_API_KEY.",
                "claims": "1. System..."
            }

        context_str = "\n".join([
            f"- Paper: {c['title']} (Concepts: {', '.join(c['concepts'][:3])})" 
            for c in context
        ])

        prompt = f"""
        You are an expert patent attorney and innovation consultant.
        
        Idea: {idea}
        
        Relevant Prior Art & Context:
        {context_str}
        
        Task: Draft a provisional patent application for the Idea.
        Use the Prior Art to distinguish the invention (Background) and define the novelty (Summary).
        
        Output JSON with keys: title, abstract, background, summary, detailed_description, claims (list of strings).
        """
        
        try:
            response = self.model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
            import json
            return json.loads(response.text)
        except Exception as e:
            logger.error(f"LLM Generation failed: {e}")
            return {
                "title": f"System for {idea}",
                "abstract": f"A system for {idea}. (Generation Error: {e})",
                "background": "Background...",
                "summary": "Summary...",
                "detailed_description": "Description...",
                "claims": ["1. System..."]
            }
