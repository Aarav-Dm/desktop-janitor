"""Claude AI analyzer for Desktop Janitor."""

import json
import re
from typing import Optional
from dataclasses import dataclass

import anthropic

from config import (
    ANTHROPIC_API_KEY,
    MODEL,
    MAX_TOKENS,
    SYSTEM_PROMPT,
    USER_PROMPT_TEMPLATE
)
from file_handlers import prepare_file_content


@dataclass
class AnalysisResult:
    """Result of file analysis."""
    success: bool
    reasoning: str
    new_name: str
    category: str
    error: Optional[str] = None


def parse_json_response(response_text: str) -> dict:
    """Extract and parse JSON from Claude's response."""
    # Try direct JSON parse first
    try:
        return json.loads(response_text.strip())
    except json.JSONDecodeError:
        pass

    # Try to find JSON in markdown code blocks
    json_pattern = r"```(?:json)?\s*([\s\S]*?)\s*```"
    matches = re.findall(json_pattern, response_text)
    if matches:
        try:
            return json.loads(matches[0])
        except json.JSONDecodeError:
            pass

    # Try to find JSON object pattern
    json_obj_pattern = r"\{[\s\S]*\}"
    matches = re.findall(json_obj_pattern, response_text)
    if matches:
        for match in matches:
            try:
                return json.loads(match)
            except json.JSONDecodeError:
                continue

    raise ValueError(f"Could not parse JSON from response: {response_text[:200]}...")


def analyze_file(file_path: str, filename: str) -> AnalysisResult:
    """
    Analyze a file using Claude's vision/text capabilities.

    Args:
        file_path: Full path to the file
        filename: Original filename

    Returns:
        AnalysisResult with suggested name and category
    """
    if not ANTHROPIC_API_KEY:
        return AnalysisResult(
            success=False,
            reasoning="",
            new_name="",
            category="",
            error="ANTHROPIC_API_KEY environment variable not set"
        )

    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

        # Prepare file content
        content_type, content, media_type = prepare_file_content(file_path)

        if content_type == "unknown" or content is None:
            return AnalysisResult(
                success=False,
                reasoning="",
                new_name="",
                category="",
                error="Unsupported file type"
            )

        # Build the message content
        user_prompt = USER_PROMPT_TEMPLATE.format(filename=filename)

        if content_type == "image":
            message_content = [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": content
                    }
                },
                {
                    "type": "text",
                    "text": user_prompt
                }
            ]
        else:
            # Text or PDF content
            message_content = [
                {
                    "type": "text",
                    "text": f"{user_prompt}\n\nFile content:\n```\n{content}\n```"
                }
            ]

        # Call Claude
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": message_content
                }
            ]
        )

        # Parse response
        response_text = response.content[0].text
        parsed = parse_json_response(response_text)

        # Validate required fields
        required_fields = ["reasoning", "new_name", "category"]
        for field in required_fields:
            if field not in parsed:
                raise ValueError(f"Missing required field: {field}")

        return AnalysisResult(
            success=True,
            reasoning=parsed["reasoning"],
            new_name=parsed["new_name"],
            category=parsed["category"]
        )

    except anthropic.APIError as e:
        return AnalysisResult(
            success=False,
            reasoning="",
            new_name="",
            category="",
            error=f"API error: {str(e)}"
        )
    except Exception as e:
        return AnalysisResult(
            success=False,
            reasoning="",
            new_name="",
            category="",
            error=f"Analysis error: {str(e)}"
        )
