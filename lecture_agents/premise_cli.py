"""CLI: slide_description.json → premise.json"""

from __future__ import annotations

import argparse
from pathlib import Path

from lecture_agents.premise_agent import build_premise_from_slide_descriptions, write_premise_json


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build premise.json from a slide_description.json using Gemini.",
    )
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="Path to slide_description.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Path for premise.json (default: same folder as --input / premise.json)",
    )
    args = parser.parse_args()

    slide_path = args.input.resolve()
    if not slide_path.is_file():
        raise SystemExit(f"Not found: {slide_path}")

    out_path = args.output.resolve() if args.output else slide_path.parent / "premise.json"

    print(f"Reading {slide_path}")
    data = build_premise_from_slide_descriptions(slide_path)
    write_premise_json(out_path, data)
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
