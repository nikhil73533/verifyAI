"""
JSON Parser Utility
Robust JSON extraction from LLM responses with multiple fallback strategies.
"""

import json
import logging
import re
from typing import Any, Optional

logger = logging.getLogger(__name__)


def extract_json_from_text(text: str) -> str:
    """
    Extract JSON substring from text by finding the first '{' or '['
    and last '}' or ']'.
    """
    first_dict = text.find('{')
    first_list = text.find('[')
    if first_dict == -1 and first_list == -1:
        return text.strip()
    if first_dict == -1:
        start_idx = first_list
    elif first_list == -1:
        start_idx = first_dict
    else:
        start_idx = min(first_dict, first_list)

    last_dict = text.rfind('}')
    last_list = text.rfind(']')
    if last_dict == -1 and last_list == -1:
        return text.strip()
    if last_dict == -1:
        end_idx = last_list
    elif last_list == -1:
        end_idx = last_dict
    else:
        end_idx = max(last_dict, last_list)

    if end_idx < start_idx:
        return text.strip()
    return text[start_idx:end_idx + 1].strip()


def safe_json_parse(text: str, fallback: Any = None) -> Any:
    """
    Parse JSON from LLM response with multiple fallback strategies.

    Strategies tried in order:
    1. Direct JSON parse
    2. Extract JSON block from markdown code fences
    3. Extract JSON using bracket matching
    4. Return fallback value
    """
    if not text or not text.strip():
        return fallback

    raw = text.strip()

    # Strategy 1: Direct parse
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    # Strategy 2: Extract from markdown code fences
    code_block = re.search(r'```(?:json)?\s*\n?(.*?)\n?\s*```', raw, re.DOTALL)
    if code_block:
        try:
            return json.loads(code_block.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Strategy 3: Bracket matching
    try:
        clean = extract_json_from_text(raw)
        return json.loads(clean)
    except json.JSONDecodeError:
        pass

    logger.warning(f"All JSON parse strategies failed for text: {raw[:200]}...")
    return fallback
