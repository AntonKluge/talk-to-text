# Talk-to-Text

A CLI tool that converts lecture videos into text documents with synchronized slides. It extracts key frames, transcribes audio using Whisper, and generates output in PDF, HTML, Markdown, or JSON.

## Features

- **Smart frame extraction** - Detects slide changes using OCR or visual difference
- **Flexible transcription** - Local Whisper (GPU-accelerated) or OpenAI API
- **Multiple output formats** - PDF, HTML, Markdown, JSON
- **AI text improvement** - Optional cleanup via Ollama, OpenAI, or Google
- **Batch processing** - Process entire folders of videos
- **Intelligent caching** - Skip already-processed steps

## Prerequisites

| Requirement | Purpose | Installation |
|-------------|---------|--------------|
| Python 3.11+ | Runtime | [python.org](https://python.org) |
| FFmpeg | Audio/video processing | `apt install ffmpeg` / `brew install ffmpeg` |
| Tesseract | Slide number detection (optional) | `apt install tesseract-ocr` / `brew install tesseract` |
| CUDA 12.8+ | GPU acceleration (optional) | [NVIDIA CUDA Toolkit](https://developer.nvidia.com/cuda-toolkit) |
| Ollama | Local AI improvement (optional) | [ollama.com](https://ollama.com) |

## Installation

```bash
git clone <repository-url>
cd talk-to-text
poetry install --with dev
poetry shell
cp config.example.yml config.yml
cp .env.example .env  # Optional: for API keys
```

## Usage

```bash
# Basic usage
talk-to-text --input video.mp4 --user username

# Process a folder
talk-to-text --input /path/to/videos/ --user username

# Generate HTML output with OpenAI transcription
talk-to-text --input video.mp4 --user username --output-mode html --transcriber openai
```

### CLI Options

#### Required

| Flag | Description |
|------|-------------|
| `--input` | Path to video file or folder containing `.mp4` files |
| `--user` | User identifier (used for organizing output) |

#### Output

| Flag | Default | Description |
|------|---------|-------------|
| `--output` | - | Custom output path (file or folder) |
| `--output-mode` | `pdf` | Output format: `pdf`, `html`, `md`, `json` |

#### Transcription

| Flag | Default | Description |
|------|---------|-------------|
| `--transcriber` | `whisper` | Transcription engine: `whisper` (local), `openai` (API) |
| `--language` | auto-detect | Language code (e.g., `en`, `es`, `fr`, `de`) |
| `--whisper-model` | `large-v3` | Model: `tiny`, `base`, `small`, `medium`, `large`, `large-v3`, `large-v3-turbo` |

#### Frame Extraction

| Flag | Default | Description |
|------|---------|-------------|
| `--frame-filter` | `slide_change_filter` | Filter: `slide_change_filter` (OCR-based), `change_filter` (visual diff) |
| `--processors` | - | Optional preprocessors: `crop_frame` |

#### AI Enhancement

| Flag | Default | Description |
|------|---------|-------------|
| `--ai-provider` | from config | Provider: `ollama`, `openai`, `google` |
| `--ai-model` | from config | Model name for text improvement |
| `--ai-base-url` | from config | Custom API endpoint (for Ollama) |

#### Caching & Paths

| Flag | Default | Description |
|------|---------|-------------|
| `--ignore-cache` | `false` | Force reprocessing of all steps |
| `--data-path` | from config | Override data storage directory |

#### Logging

| Flag | Default | Description |
|------|---------|-------------|
| `--log-level` | `INFO` | Level: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `--log-file` | from config | Custom log file path |
| `--disable-console-log` | `false` | Suppress console output |
| `--disable-file-log` | `false` | Disable file logging |

### Examples

```bash
# Fast transcription with smaller model
talk-to-text --input lecture.mp4 --user john --whisper-model small

# Debug mode with verbose logging
talk-to-text --input lecture.mp4 --user john --log-level DEBUG

# Force reprocessing (ignore cache)
talk-to-text --input lecture.mp4 --user john --ignore-cache

# Use visual change detection instead of OCR
talk-to-text --input lecture.mp4 --user john --frame-filter change_filter

# Cloud transcription with JSON output
talk-to-text --input lecture.mp4 --user john --transcriber openai --output-mode json
```

## Configuration

Copy `config.example.yml` to `config.yml` and adjust as needed:

```yaml
data_path:
  path: "./data"

transcription:
  whisper_model: "large-v3"
  batch_size: 16

ai_summary:
  provider: "ollama"
  model: "llama3.1:8b"
  base_url: "http://localhost:11434"

logging:
  level: "INFO"
```

For cloud APIs, add keys to `.env`:

```bash
OPENAI_API_KEY=sk-...
GOOGLE_API_KEY=...
```

**Priority order:** CLI flags > config.yml > .env > environment variables > defaults

## Development

```bash
# Run tests
pytest

# Run tests (skip slow ones)
pytest -m "not slow"

# Code quality checks
pre-commit run --all-files
```

Pre-commit hooks enforce: Black, isort, Ruff, Pyright, Bandit, and conventional commits.

## Disclaimer

This tool is provided as-is for educational and personal use. Ensure you have the right to process any video content. Transcription accuracy depends on audio quality and the selected model.

## License

MIT License - see [LICENSE](LICENSE) for details.
