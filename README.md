# Lecture video agent pipeline

**GitHub repository:** [https://github.com/dorisding9-source/-Agentic-Video-Lecture-Pipeline](https://github.com/dorisding9-source/-Agentic-Video-Lecture-Pipeline)  

Clone: `git clone https://github.com/dorisding9-source/-Agentic-Video-Lecture-Pipeline.git`

This repo implements an agentic pipeline: rasterize a PDF slide deck, describe slides with Gemini, derive **premise** and **arc**, generate per-slide **narration** (with vision), synthesize **audio**, and **mux** still frames + audio into one lecture MP4.

## Repository layout

```
README.md
style.json
Lecture_17_AI_screenplays.pdf    # grader: place the deck PDF here (repo root)
requirements.txt
run_lecture_pipeline.py          # full pipeline entrypoint
lecture_agents/                  # Python package (agents + CLI modules)
projects/
  project_YYYYMMDD_HHMMSS/       # created per run (or use an existing folder)
    premise.json
    arc.json
    slide_description.json
    slide_description_narration.json
    slide_images/                # rasterized PNGs (see .gitignore)
    audio/                       # per-slide MP3s (see .gitignore)
```

Generated outputs are **not** committed: see `.gitignore` for `projects/**/slide_images/`, `projects/**/audio/`, `*.mp3`, and `*.mp4` (final video). They are recreated when you run the pipeline.

## Setup

1. Python 3.11+ recommended.
2. Create a virtualenv and install dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and set `GEMINI_API_KEY` (and optional `GEMINI_MODEL`). For TTS, install **ffmpeg** (e.g. `brew install ffmpeg`). If the IDE shell does not find `ffmpeg`, set `FFMPEG_PATH` to the full path of the binary.

## Run the full pipeline

From the repository root (with `Lecture_17_AI_screenplays.pdf` and `style.json` present):

```bash
python run_lecture_pipeline.py
```

Options:

```text
python run_lecture_pipeline.py --pdf Lecture_17_AI_screenplays.pdf
python run_lecture_pipeline.py --project-dir projects/project_2026-04-12_19-03-14
python run_lecture_pipeline.py --tts-provider edge --edge-voice en-US-GuyNeural
```

The final video is written next to the project folder, named from the PDF stem (e.g. `Lecture_17_AI_screenplays.mp4`).

## Individual stages (modules)

Each stage can also be run as `python -m lecture_agents.<module>` — see the `lecture_agents/` package for `*_cli.py` modules.

## License

Course / assignment use unless otherwise noted.
