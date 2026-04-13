"""CLI: PDF + transcript → narrated MP4."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from lecture_agents.assemble import build_video
from lecture_agents.config import default_work_dir
from lecture_agents.extract import pdf_to_images
from lecture_agents.gemini_pipeline import (
    describe_slides,
    narrations_per_slide,
    premise_and_arc,
)
from lecture_agents.repo_root import repo_root
from lecture_agents.style_file import build_style_document, read_style_json, write_style_json
from lecture_agents.tts import synthesize_slides


def _write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Turn a PDF slide deck + lecture transcript into one narrated MP4.",
    )
    parser.add_argument("--pdf", required=True, type=Path, help="Path to slides.pdf")
    parser.add_argument(
        "--transcript",
        type=Path,
        default=None,
        help="Plain-text transcript (needed if style.json is missing; see --style-json)",
    )
    parser.add_argument(
        "--style-json",
        type=Path,
        default=None,
        help="Pre-built style.json (default: <repo>/style.json if that file exists)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("lecture_agents_out.mp4"),
        help="Output MP4 path",
    )
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=None,
        help="Scratch dir for images, JSON, audio, segments (default: ./work)",
    )
    parser.add_argument(
        "--voice",
        default="en-US-GuyNeural",
        help="edge-tts voice name (see edge-tts --list-voices)",
    )
    parser.add_argument(
        "--pdf-zoom",
        type=float,
        default=2.0,
        help="PyMuPDF render scale (higher = sharper, larger files)",
    )
    args = parser.parse_args()

    work = (args.work_dir or default_work_dir()).resolve()
    pdf = args.pdf.resolve()
    out_mp4 = args.output.resolve()
    root = repo_root()
    style_path = (args.style_json or root / "style.json").resolve()

    if not pdf.is_file():
        raise SystemExit(f"PDF not found: {pdf}")

    slides_dir = work / "slides"
    print("Rendering PDF to PNGs…")
    images = pdf_to_images(pdf, slides_dir, zoom=args.pdf_zoom)
    _write_json(work / "manifest.json", {"slides": [str(p) for p in images]})

    if style_path.is_file():
        print("Stage 1/4: loading style from style.json…")
        style = read_style_json(style_path)
    else:
        if not args.transcript:
            raise SystemExit(
                "No style.json found. Pass --transcript /path/to.txt "
                "or run: python -m lecture_agents.style_cli"
            )
        transcript_path = args.transcript.resolve()
        if not transcript_path.is_file():
            raise SystemExit(f"Transcript not found: {transcript_path}")
        transcript = transcript_path.read_text(encoding="utf-8", errors="replace")
        print("Stage 1/4: building style from transcript (Gemini)…")
        style = build_style_document(transcript)
        write_style_json(style_path, style)
    _write_json(work / "style_profile.json", style)

    print("Stage 2/4: slide descriptions (vision)…")
    descriptions = describe_slides(images)
    _write_json(
        work / "slide_descriptions.json",
        {"slides": descriptions},
    )

    print("Stage 3/4: premise + arc…")
    premise_arc = premise_and_arc(style, descriptions)
    _write_json(work / "premise_arc.json", premise_arc)

    print("Stage 4/4: per-slide narration…")
    narrations = narrations_per_slide(style, premise_arc, descriptions)
    _write_json(work / "narrations.json", {"narrations": narrations})

    print("Synthesizing speech…")
    audio_dir = work / "audio"
    audio_paths = synthesize_slides(narrations, audio_dir, voice=args.voice)

    print("Assembling video with ffmpeg…")
    build_video(images, audio_paths, out_mp4, work)

    print(f"Done: {out_mp4}")


if __name__ == "__main__":
    main()
