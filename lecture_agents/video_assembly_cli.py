"""CLI: project folder with slide_images + audio → one PDF-named MP4."""

from __future__ import annotations

import argparse
from pathlib import Path

from lecture_agents.video_assembly import assemble_project_video, default_output_mp4


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Mux each slide PNG with slide_XXX.mp3, then concatenate into one MP4.",
    )
    parser.add_argument(
        "--project-dir",
        type=Path,
        required=True,
        help="Project folder containing slide_images/ and audio/",
    )
    parser.add_argument(
        "--slide-json",
        type=Path,
        default=None,
        help="slide_description.json or slide_description_narration.json (default: slide_description.json)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output MP4 path (default: <project-dir>/<PDF basename>.mp4 from JSON source_pdf)",
    )
    args = parser.parse_args()

    proj = args.project_dir.resolve()
    if not proj.is_dir():
        raise SystemExit(f"Not a directory: {proj}")

    slide_json = (args.slide_json or proj / "slide_description.json").resolve()
    if not slide_json.is_file():
        raise SystemExit(f"Not found: {slide_json}")

    out = args.output.resolve() if args.output else default_output_mp4(proj, slide_json)

    print(f"Project:    {proj}")
    print(f"Manifest:   {slide_json}")
    print(f"Output:     {out}")
    print("Muxing segments (duration follows audio)…")

    path = assemble_project_video(proj, slide_json, output_mp4=out)
    print(f"Done: {path}")


if __name__ == "__main__":
    main()
