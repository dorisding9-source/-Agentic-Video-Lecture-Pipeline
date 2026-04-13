"""CLI: project folder + style/premise/arc/slide_description → slide_description_narration.json"""

from __future__ import annotations

import argparse
from pathlib import Path

from lecture_agents.narration_agent import (
    default_style_path,
    run_narration_pipeline,
    write_slide_description_narration_json,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate per-slide narrations (vision + style, premise, arc, prior context).",
    )
    parser.add_argument(
        "--project-dir",
        type=Path,
        required=True,
        help="Project folder containing slide_images/ and slide_description.json",
    )
    parser.add_argument(
        "--slide-description",
        type=Path,
        default=None,
        help="Path to slide_description.json (default: <project-dir>/slide_description.json)",
    )
    parser.add_argument(
        "--premise",
        type=Path,
        default=None,
        help="Path to premise.json (default: <project-dir>/premise.json)",
    )
    parser.add_argument(
        "--arc",
        type=Path,
        default=None,
        help="Path to arc.json (default: <project-dir>/arc.json)",
    )
    parser.add_argument(
        "--style",
        type=Path,
        default=None,
        help="Path to style.json (default: repo root style.json)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output path (default: <project-dir>/slide_description_narration.json)",
    )
    args = parser.parse_args()

    proj = args.project_dir.resolve()
    if not proj.is_dir():
        raise SystemExit(f"Not a directory: {proj}")

    slide_desc = (args.slide_description or proj / "slide_description.json").resolve()
    premise = (args.premise or proj / "premise.json").resolve()
    arc = (args.arc or proj / "arc.json").resolve()
    style = (args.style or default_style_path()).resolve()
    out = (args.output or proj / "slide_description_narration.json").resolve()

    for label, p in (
        ("slide_description.json", slide_desc),
        ("premise.json", premise),
        ("arc.json", arc),
        ("style.json", style),
    ):
        if not p.is_file():
            raise SystemExit(f"Not found ({label}): {p}")

    print(f"Project:  {proj}")
    print(f"Slides:   {slide_desc}")
    print(f"Premise:  {premise}")
    print(f"Arc:      {arc}")
    print(f"Style:    {style}")
    print("Generating narrations (one Gemini call per slide)…")

    data = run_narration_pipeline(
        project_dir=proj,
        style_path=style,
        premise_path=premise,
        arc_path=arc,
        slide_description_path=slide_desc,
    )
    write_slide_description_narration_json(out, data)
    print(f"Wrote {out} ({data['slide_count']} slides)")


if __name__ == "__main__":
    main()
