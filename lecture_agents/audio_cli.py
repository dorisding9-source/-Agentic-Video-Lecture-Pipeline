"""CLI: slide_description_narration.json → project/audio/slide_XXX.mp3"""

from __future__ import annotations

import argparse
from pathlib import Path

from lecture_agents.audio_synthesis import synthesize_project_audio


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Synthesize per-slide MP3s from slide_description_narration.json.",
    )
    parser.add_argument(
        "--project-dir",
        type=Path,
        required=True,
        help="Project folder (writes audio/ here)",
    )
    parser.add_argument(
        "--narration-json",
        type=Path,
        default=None,
        help="Path to slide_description_narration.json (default: <project-dir>/slide_description_narration.json)",
    )
    parser.add_argument(
        "--provider",
        choices=("edge", "gemini", "elevenlabs"),
        default="edge",
        help="TTS backend: edge (edge-tts, default), gemini (GEMINI_API_KEY), elevenlabs (ELEVENLABS_API_KEY)",
    )
    parser.add_argument(
        "--edge-voice",
        default="en-US-GuyNeural",
        help="edge-tts voice (see: edge-tts --list-voices)",
    )
    parser.add_argument(
        "--gemini-voice",
        default=None,
        help="Gemini TTS prebuilt voice name (default: GEMINI_TTS_VOICE or Kore)",
    )
    parser.add_argument(
        "--gemini-tts-model",
        default=None,
        help="Override GEMINI_TTS_MODEL (default: gemini-2.5-flash-preview-tts)",
    )
    parser.add_argument(
        "--elevenlabs-voice",
        default=None,
        help="ElevenLabs voice_id (default: ELEVENLABS_VOICE_ID)",
    )
    args = parser.parse_args()

    proj = args.project_dir.resolve()
    if not proj.is_dir():
        raise SystemExit(f"Not a directory: {proj}")

    narration = (args.narration_json or proj / "slide_description_narration.json").resolve()
    if not narration.is_file():
        raise SystemExit(f"Not found: {narration}")

    print(f"Project:    {proj}")
    print(f"Narration:  {narration}")
    print(f"Provider:   {args.provider}")
    print("Synthesizing audio (chunked requests merged per slide)…")

    paths = synthesize_project_audio(
        proj,
        narration,
        provider=args.provider,
        edge_voice=args.edge_voice,
        gemini_voice=args.gemini_voice,
        gemini_tts_model_override=args.gemini_tts_model,
        elevenlabs_voice=args.elevenlabs_voice,
    )
    print(f"Wrote {len(paths)} file(s) under {proj / 'audio'}")
    for p in paths:
        print(f"  {p.name}")


if __name__ == "__main__":
    main()
