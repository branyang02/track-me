"""OpenAI Vision API client for productivity analysis."""

import base64
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

from openai import OpenAI

from .prompts import PRODUCTIVITY_ANALYSIS_PROMPT, PRODUCTIVITY_ANALYSIS_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class ProductivityAnalyzer:
    """Analyzes screenshots and webcam photos using OpenAI Vision API."""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini", image_detail: str = "low"):
        """
        Initialize the analyzer.

        Args:
            api_key: OpenAI API key
            model: Model to use (default: gpt-4o-mini)
            image_detail: Image detail level - 'low' or 'high' (default: low)
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.image_detail = image_detail

    def encode_image(self, image_path: Path) -> str:
        """
        Convert image to base64 string.

        Args:
            image_path: Path to image file

        Returns:
            Base64 encoded string
        """
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def analyze_captures(self, screenshot_path: Path, webcam_path: Path) -> Dict[str, Any]:
        """
        Send both images to OpenAI for productivity analysis.

        Args:
            screenshot_path: Path to screenshot image
            webcam_path: Path to webcam photo

        Returns:
            Dictionary containing analysis results
        """
        try:
            # Encode images
            screenshot_b64 = self.encode_image(screenshot_path)
            webcam_b64 = self.encode_image(webcam_path)

            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": PRODUCTIVITY_ANALYSIS_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": PRODUCTIVITY_ANALYSIS_PROMPT},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{screenshot_b64}",
                                    "detail": self.image_detail,
                                },
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{webcam_b64}",
                                    "detail": self.image_detail,
                                },
                            },
                        ],
                    },
                ],
                max_tokens=800,  # Increased from 300 for richer descriptions
                temperature=0.3,
                response_format={"type": "json_object"},
            )

            # Parse response
            analysis_text = response.choices[0].message.content
            analysis_data = json.loads(analysis_text)

            # Add metadata
            result = {
                "timestamp": datetime.now().isoformat(),
                "analysis": analysis_data,
                "model": response.model,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                },
            }

            logger.info(f"Analysis completed: {analysis_data.get('activity', 'unknown')}")
            return result

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse OpenAI response as JSON: {e}")
            # Return fallback result
            return self._create_error_result("Invalid JSON response from API")

        except Exception as e:
            logger.error(f"Analysis error: {e}")
            return self._create_error_result(str(e))

    def _create_error_result(self, error_message: str) -> Dict[str, Any]:
        """
        Create a fallback result when analysis fails.

        Args:
            error_message: Error description

        Returns:
            Dictionary with error information
        """
        return {
            "timestamp": datetime.now().isoformat(),
            "analysis": {
                "activity": "Error",
                "engagement": "Unknown",
                "application": "Unknown",
                "productive": False,
                "notes": f"Analysis failed: {error_message}",
            },
            "model": self.model,
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            "error": True,
        }

    def generate_session_summary(self, analyses: list[Dict[str, Any]]) -> str:
        """
        Generate a high-level session summary from all analyses.

        Args:
            analyses: List of all analysis results from the session

        Returns:
            A formatted summary string with paragraph and bullet points
        """
        if not analyses:
            return "No session data available."

        try:
            # Extract key information from analyses
            session_data = []
            for i, analysis in enumerate(analyses, 1):
                timestamp = analysis.get("timestamp", "Unknown")
                analysis_data = analysis.get("analysis", {})

                # Format timestamp
                try:
                    dt = datetime.fromisoformat(timestamp)
                    time_str = dt.strftime("%H:%M")
                except (ValueError, AttributeError):
                    time_str = timestamp

                entry = {
                    "time": time_str,
                    "activity": analysis_data.get("activity", "Unknown"),
                    "engagement": analysis_data.get("engagement", "Unknown"),
                    "application": analysis_data.get("application", "Unknown"),
                    "productive": analysis_data.get("productive", False),
                    "notes": analysis_data.get("notes", ""),
                }
                session_data.append(entry)

            # Create prompt for summary generation
            prompt = f"""Analyze this productivity tracking session and generate a concise summary.

Session data ({len(session_data)} captures):
{json.dumps(session_data, indent=2)}

Generate a summary with:
1. A brief paragraph (2-3 sentences) describing the overall session and productivity pattern
2. Bullet points listing the main tasks/activities worked on

Format as:
[Brief paragraph here]

**Key Activities:**
- [Activity 1]
- [Activity 2]
- [Activity 3]
...

Be specific about what was worked on based on the applications and notes. Focus on productive work."""

            # Call OpenAI
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a productivity analyst summarizing work sessions. Be concise and specific.",
                    },
                    {"role": "user", "content": prompt},
                ],
                max_tokens=400,
                temperature=0.5,
            )

            summary = response.choices[0].message.content.strip()
            logger.info("Session summary generated successfully")
            return summary

        except Exception as e:
            logger.error(f"Failed to generate session summary: {e}")
            return "Session summary generation failed. Please check the detailed timeline below."
