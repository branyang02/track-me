"""Prompt templates for OpenAI productivity analysis."""

PRODUCTIVITY_ANALYSIS_PROMPT = """Analyze these two images (screenshot and webcam) to assess productivity:

1. **Activity Classification**: What is the person doing?
   - Focused work (coding, writing, design, data analysis)
   - Communication (email, meetings, chat, calls)
   - Research/Learning (reading documentation, watching tutorials, studying)
   - Distraction (social media, entertainment, shopping, gaming)
   - Break/Away from desk

2. **Engagement Level**: Based on screen content and posture/presence in webcam
   - Highly engaged (actively working, focused posture)
   - Moderately engaged (working but with distractions)
   - Minimally engaged (barely interacting with work)
   - Not present (away from desk or not visible)

3. **Primary Application/Website**: What tool or site is being used?
   - Identify the main application or website visible on the screen
   - Note window titles, tab names, or specific tools if visible

4. **Productivity Assessment**:
   - Is this activity productive (contributing to work goals)?
   - Consider context: research and learning are productive, social media usually isn't

5. **Detailed Observations**: Provide rich context including:
   - Specific content visible on screen (code snippets, text, window titles, tabs)
   - User's posture and body language from webcam
   - Environmental context (multiple monitors, reference materials visible)
   - Productivity indicators (typing activity, mouse movement patterns, focus duration)

Respond in this exact JSON format:
{
  "activity": "category from list above",
  "engagement": "level from list above",
  "application": "name of primary app/site/tool",
  "productive": true or false,
  "notes": "detailed observation (3-4 sentences describing what you see, including specific screen content, user posture, and productivity signals)"
}

Be objective and specific in your assessment. Include concrete details about what's visible on the screen and in the webcam. Base the "productive" field on whether the activity appears work-related."""

PRODUCTIVITY_ANALYSIS_SYSTEM_PROMPT = """You are a productivity analyst. Analyze screenshots and webcam photos to assess work activities objectively. Focus on:
- What the person is actively doing
- Their engagement level with the work
- Whether the activity is productive or not

Provide factual, judgment-free assessments in JSON format."""
