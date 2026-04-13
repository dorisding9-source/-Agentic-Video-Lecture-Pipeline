"""CLI: premise.json + slide_description.json → arc.json"""

from __future__ import annotations

import argparse
from pathlib import Path

from lecture_agents.arc_agent import build_arc_from_premise_and_slides, write_arc_json


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build arc.json from premise.json and slide_description.json using Gemini.",
    )
    parser.add_argument(
        "--premise",
        type=Path,
        required=True,
        help="Path to premise.json",
    )
    parser.add_argument(
        "--slide-description",
        type=Path,
        required=True,
        help="Path to slide_description.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Path for arc.json (default: same folder as slide description / arc.json)",
    )
    args = parser.parse_args()

    premise_path = args.premise.resolve()
    slide_path = args.slide_description.resolve()
    if not premise_path.is_file():
        raise SystemExit(f"Not found: {premise_path}")
    if not slide_path.is_file():
        raise SystemExit(f"Not found: {slide_path}")

    out_path = args.output.resolve() if args.output else slide_path.parent / "arc.json"

    print(f"Premise: {premise_path}")
    print(f"Slides:  {slide_path}")
    data = build_arc_from_premise_and_slides(premise_path, slide_path)
    write_arc_json(out_path, data)
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
