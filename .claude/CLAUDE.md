# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Talk-to-Text is a Python CLI tool that converts lecture videos into text documents with synchronized slides. It extracts key frames, transcribes audio using Whisper, matches transcription to slides, and generates output in multiple formats (PDF, HTML, Markdown, JSON).

## Project Structure

This project uses the **src layout** pattern recommended by modern Python packaging:

```txt
talk-to-text/
├── src/
│   └── talk_to_text/       # Main package
│       ├── __init__.py
│       ├── __main__.py
│       ├── conversion.py
│       ├── frames/         # Frame extraction & filtering
│       ├── transcribe/     # Audio transcription
│       ├── output/         # Output format generators
│       ├── processing/     # Video processors
│       ├── improve/        # Text improvement utilities
│       ├── utils/          # Common utilities
│       └── templates/      # HTML templates
├── tests/                  # Test suite
├── typings/                # Custom type stubs
├── pyproject.toml          # Poetry 2.0+ configuration
└── config.yml              # Runtime configuration
```

## Development Commands

### Environment Setup

```bash
# Install all dependencies (including dev group)
poetry install --with dev

# Activate virtual environment
poetry shell
```

### Running the Application

```bash
# Basic usage
python -m talk_to_text --input /path/to/video.mp4 --user username

# With options
python -m talk_to_text --input /path/to/video.mp4 --user username \
  --output /path/to/output \
  --output-mode pdf \
  --transcriber whisper \
  --frame-filter slide_change_filter \
  --log-level DEBUG
```

### Testing

```bash
# Run all tests with coverage
pytest

# Run tests excluding slow tests
pytest -m "not slow"

# Run specific test file
pytest tests/test_logging.py

# Run with verbose output
pytest -v
```

### Code Quality

```bash
# Run pre-commit hooks manually on all files
pre-commit run --all-files

# Run individual tools
poetry run black src/talk_to_text/
poetry run isort src/talk_to_text/
poetry run ruff check src/talk_to_text/ --fix
poetry run pyright src/talk_to_text/
poetry run bandit -r src/talk_to_text/
```

**Pre-commit hooks include:**

- Black (formatting)
- isort (import sorting)
- Ruff (linting with auto-fix)
- Pyright (strict type checking)
- Bandit (security scanning)
- Xenon (complexity checking: max C absolute, C modules, B average)
- Conventional commits (commit message format)
- Pytest smoke tests (on push only, excluding "slow" marked tests)

## Architecture

### Plugin System

The codebase uses a plugin-based architecture with registries for extensibility. All plugins are registered in their respective `__init__.py` files:

**Frame Filters** (`src/talk_to_text/frames/filter/__init__.py`):

- Registry: `FRAME_FILTERS` - maps filter names to factory functions
- Available: `slide_change_filter`, `change_filter`
- Base class: `FrameFilter` with `setup()` and `keep_frame()` methods
- Determines which video frames to extract and save

**Transcribers** (`src/talk_to_text/transcribe/__init__.py`):

- Registry: `TRANSCRIBERS` - maps transcriber names to instances
- Available: `whisper`, `openai`
- Base class: `Transcriber` with `_transcribe()` method
- Must have `SLUG` class attribute for identification
- Returns `Transcript` type: `list[tuple[float, float, str]]` (start, end, text)

**Output Modes** (`src/talk_to_text/output/__init__.py`):

- Registry: `OUTPUT_MODES` - maps output format names to instances
- Available: `pdf`, `html`, `md`, `json`
- Base class: `Output` with `output()` method and `get_file_ending()`
- Generates final output documents from slides and transcription

**Processors** (`src/talk_to_text/processing/__init__.py`):

- Registry: `PROCESSORS` - maps processor names to instances
- Available: `crop_frame`
- Base class: `Processor` with `extract_context()` and `apply_context()` methods
- Optional preprocessing/postprocessing for video frames

### Core Pipeline (Conversion class)

The `Conversion` class in `src/talk_to_text/conversion.py` orchestrates the entire pipeline:

1. **Video caching**: Copies video to data directory (structure: `{data_path}/{user_id}/{video_hash}_{video_name}/`)
2. **Frame extraction**: Uses `extract_frames()` with selected filter and processors
3. **Audio transcription**: Extracts audio, performs transcription, caches result as JSON
4. **Slide matching**: Links transcription segments to extracted frames
5. **Output generation**: Produces final document in requested format

Each step is cached - the system checks if output already exists before regenerating.

### Data Organization

```txt
{data_path}/
└── {user_id}/
    └── {video_hash}_{normalized_video_name}/
        ├── video.mp4
        ├── unique_words.txt
        ├── frames/
        │   ├── frame_0000.png
        │   ├── frame_0001.png
        │   └── ...
        ├── transcription/
        │   ├── audio.wav
        │   └── {transcriber_slug}_transcript.json
        └── slides.{output_extension}
```

### Type System

The codebase uses strict type checking (Pyright in strict mode):

- Frame type: `NDArray[np.uint8] | NDArray[np.uint16] | NDArray[np.float32]`
- Mask type: `Optional[tuple[int, int, int, int]]`
- Transcript type: `list[tuple[float, float, str]]` (start_time, end_time, text)
- Custom type stubs in `typings/` directory

### Configuration

Configuration is loaded from `config.yml` via `src/talk_to_text/utils/config.py`:

- `data_path`: Where to store processed files
- `transcription.whisper_model`: Whisper model to use (default: "large-v3-turbo")
- `ai_summary`: OpenAI API settings
- `logging`: Comprehensive logging configuration (level, format, rotation)

### Logging System

Centralized logging through `src/talk_to_text/utils/logging_utils.py`:

- Use `get_logger(__name__)` in every module
- Configured via `config.yml` or CLI arguments
- Supports console and file logging with rotation
- CLI options override config file settings

## Adding New Components

**To add a new frame filter:**

1. Create class inheriting from `FrameFilter` in `src/talk_to_text/frames/filter/`
2. Implement `setup()` and `keep_frame(frame, next_frame)` methods
3. Register in `FRAME_FILTERS` dict in `__init__.py`

**To add a new transcriber:**

1. Create class inheriting from `Transcriber` in `src/talk_to_text/transcribe/`
2. Set `SLUG` class attribute
3. Implement `_transcribe(audio_path, unique_words, language)` method
4. Register instance in `TRANSCRIBERS` dict in `__init__.py`

**To add a new output mode:**

1. Create class inheriting from `Output` in `src/talk_to_text/output/`
2. Implement `output(conversion)` method
3. Pass file extension to `Output.__init__()`
4. Register instance in `OUTPUT_MODES` dict in `__init__.py`

**To add a new processor:**

1. Create class inheriting from `Processor` in `src/talk_to_text/processing/processors/`
2. Implement `extract_context(video_path)` and `apply_context(frame)` methods
3. Register instance in `PROCESSORS` dict in `__init__.py`

## Poetry 2.0+ Configuration

This project uses Poetry 2.0+ with the modern `[project]` table format (PEP 621):

- Standard metadata in `[project]` section
- Poetry-specific settings in `[tool.poetry]`
- Src layout configured via `packages = [{ include = "talk_to_text", from = "src" }]`
- Dev dependencies in `[tool.poetry.group.dev.dependencies]`
