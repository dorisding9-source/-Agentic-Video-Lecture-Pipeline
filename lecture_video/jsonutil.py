import json
import re


def parse_json_blob(text: str) -> dict | list:
    """Parse JSON from model output, including ```json fences."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    return json.loads(text)
