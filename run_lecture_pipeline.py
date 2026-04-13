#!/usr/bin/env python3
"""
Entry point for the full agentic pipeline: PDF → slide descriptions → premise → arc →
narration → audio → final MP4.

Expects ``Lecture_17_AI_screenplays.pdf`` and ``style.json`` at the repository root
(see README). Outputs under ``projects/project_<timestamp>/`` by default.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from lecture_agents.arc_agent import build_arc_from_premise_and_slides, write_arc_json
from lecture_agents.audio_synthesis import synthesize_project_audio
from lecture_agents.narration_agent import run_narration_pipeline, write_slide_description_narration_json
from lecture_agents.premise_agent import build_premise_from_slide_descriptions, write_premise_json
from lecture_agents.repo_root import repo_root
from lecture_agents.slide_description_agent import (
    new_project_dir,
    run_slide_description_pipeline,
    write_slide_description_json,
)
from lecture_agents.video_assembly import assemble_project_video


def main() -> None:
    root = repo_root()
    parser = argparse.ArgumentParser(
        description="Run the full lecture video pipeline (see README).",
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        default=root / "Lecture_17_AI_screenplays.pdf",
        help="Slide deck PDF (default: ./Lecture_17_AI_screenplays.pdf at repo root)",
    )
    parser.add_argument(
        "--project-dir",
        type=Path,
        default=None,
        help="Existing or new project folder (default: create projects/project_<timestamp>/)",
    )
    parser.add_argument("--pdf-zoom", type=float, default=2.0, help="PDF rasterization scale")
    parser.add_argument(
        "--style",
        type=Path,
        default=root / "style.json",
        help="Instructor style JSON",
    )
    parser.add_argument(
        "--tts-provider",
        choices=("edge", "gemini", "elevenlabs"),
        default="edge",
        help="Text-to-speech backend for per-slide audio",
    )
    parser.add_argument("--edge-voice", default="en-US-GuyNeural", help="edge-tts voice name")
    args = parser.parse_args()

    pdf = args.pdf.resolve()
    if not pdf.is_file():
        print(
            f"PDF not found: {pdf}\n"
            "Place Lecture_17_AI_screenplays.pdf at the repository root (see README).",
            file=sys.stderr,
        )
        raise SystemExit(1)

    style_path = args.style.resolve()
    if not style_path.is_file():
        print(f"style.json not found: {style_path}", file=sys.stderr)
        raise SystemExit(1)

    proj = args.project_dir.resolve() if args.project_dir else new_project_dir()
    proj.mkdir(parents=True, exist_ok=True)

    print(f"Project directory: {proj}")
    print(f"PDF: {pdf}")

    print("\n[1/7] Slide descriptions (rasterize PDF + Gemini vision)…")
    _, slides = run_slide_description_pipeline(pdf, project_dir=proj, pdf_zoom=args.pdf_zoom)
    slide_desc_path = write_slide_description_json(proj, pdf, slides)
    print(f"       Wrote {slide_desc_path}")

    print("\n[2/7] Premise agent…")
    premise_data = build_premise_from_slide_descriptions(slide_desc_path)
    premise_path = proj / "premise.json"
    write_premise_json(premise_path, premise_data)
    print(f"       Wrote {premise_path}")

    print("\n[3/7] Arc agent…")
    arc_data = build_arc_from_premise_and_slides(premise_path, slide_desc_path)
    arc_path = proj / "arc.json"
    write_arc_json(arc_path, arc_data)
    print(f"       Wrote {arc_path}")

    print("\n[4/7] Narration agent (per-slide vision)…")
    narr_doc = run_narration_pipeline(
        project_dir=proj,
        style_path=style_path,
        premise_path=premise_path,
        arc_path=arc_path,
        slide_description_path=slide_desc_path,
    )
    narr_path = proj / "slide_description_narration.json"
    write_slide_description_narration_json(narr_path, narr_doc)
    print(f"       Wrote {narr_path}")

    print(f"\n[5/7] Audio synthesis ({args.tts_provider})…")
    synthesize_project_audio(
        proj,
        narr_path,
        provider=args.tts_provider,
        edge_voice=args.edge_voice,
    )
    print(f"       Wrote audio under {proj / 'audio'}")

    print("\n[6/7] Video assembly (ffmpeg)…")
    final_mp4 = assemble_project_video(proj, slide_desc_path, output_mp4=None)
    print(f"       Wrote {final_mp4}")

    print("\n[7/7] Pipeline complete.")


if __name__ == "__main__":
    main()
