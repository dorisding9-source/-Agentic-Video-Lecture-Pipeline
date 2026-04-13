"""CLI: PDF → projects/project_<timestamp>/slide_images/*.png + slide_description.json"""

from __future__ import annotations

import argparse
from pathlib import Path

from lecture_agents.slide_description_agent import (
    new_project_dir,
    run_slide_description_pipeline,
    write_slide_description_json,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Rasterize a PDF deck and generate cumulative slide descriptions via Gemini.",
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        required=True,
        help="Path to lecture PDF",
    )
    parser.add_argument(
        "--project-dir",
        type=Path,
        default=None,
        help="Output project folder (default: projects/project_<YYYY-MM-DD_HH-MM-SS>)",
    )
    parser.add_argument(
        "--pdf-zoom",
        type=float,
        default=2.0,
        help="Render scale for PNG rasterization",
    )
    args = parser.parse_args()

    pdf = args.pdf.resolve()
    proj = args.project_dir.resolve() if args.project_dir else new_project_dir()

    print(f"Project: {proj}")
    print(f"PDF: {pdf}")
    print("Rasterizing + describing slides (Gemini)…")

    _, slides = run_slide_description_pipeline(
        pdf,
        project_dir=proj,
        pdf_zoom=args.pdf_zoom,
    )
    out = write_slide_description_json(proj, pdf, slides)
    print(f"Wrote {out} ({len(slides)} slides)")


if __name__ == "__main__":
    main()
