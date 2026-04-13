"""CLI: transcript file → `style.json` at repository root (or `--output`)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from lecture_agents.repo_root import repo_root
from lecture_agents.style_file import build_style_document, write_style_json


def main() -> None:
    root = repo_root()
    parser = argparse.ArgumentParser(
        description="Read a lecture transcript and write style.json (instructor speaking style).",
    )
    parser.add_argument(
        "--transcript",
        type=Path,
        default=root / "data" / "lecture_transcript.txt",
        help="Plain-text transcript file, or '-' to read stdin (default: <repo>/data/lecture_transcript.txt)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=root / "style.json",
        help="Where to write style JSON (default: <repo>/style.json)",
    )
    args = parser.parse_args()
    transcript_arg = args.transcript
    if str(transcript_arg) == "-":
        text = sys.stdin.read()
    else:
        transcript_path = transcript_arg.resolve()
        if not transcript_path.is_file():
            raise SystemExit(f"Transcript not found: {transcript_path}")
        text = transcript_path.read_text(encoding="utf-8", errors="replace")
    doc = build_style_document(text)
    out = args.output.resolve()
    write_style_json(out, doc)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
