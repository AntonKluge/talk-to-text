"""Tests for transcriber registration and availability."""

import pytest

# Skip module if dependencies are missing
pytest.importorskip("talk_to_text.transcribe", reason="Dependencies not installed")

from talk_to_text.transcribe import TRANSCRIBERS


class TestTranscriberRegistry:
    """Tests for the TRANSCRIBERS registry."""

    def test_registry_is_not_empty(self) -> None:
        """Test that the transcriber registry is populated."""
        assert len(TRANSCRIBERS) > 0

    def test_expected_transcribers_registered(self) -> None:
        """Test that expected transcribers are registered."""
        expected_transcribers = ["whisper", "openai"]
        for transcriber_name in expected_transcribers:
            assert (
                transcriber_name in TRANSCRIBERS
            ), f"Transcriber '{transcriber_name}' not registered"

    def test_transcriber_instances_have_slug(self) -> None:
        """Test that all transcriber instances have a SLUG attribute."""
        for name, instance in TRANSCRIBERS.items():
            assert hasattr(
                instance, "SLUG"
            ), f"Transcriber '{name}' missing SLUG attribute"
            assert isinstance(instance.SLUG, str)

    def test_transcriber_slugs_are_valid(self) -> None:
        """Test that transcriber SLUGs are valid non-empty strings."""
        for name, instance in TRANSCRIBERS.items():
            assert len(instance.SLUG) > 0, f"Transcriber '{name}' has empty SLUG"
            # SLUG may include model name (e.g., "large-v3_whisperx" for whisper)
            assert isinstance(instance.SLUG, str)

    def test_transcribers_have_transcribe_method(self) -> None:
        """Test that all transcribers have the required _transcribe method."""
        for name, instance in TRANSCRIBERS.items():
            assert hasattr(
                instance, "_transcribe"
            ), f"Transcriber '{name}' missing _transcribe method"
            assert callable(getattr(instance, "_transcribe"))

    def test_transcriber_names_are_strings(self) -> None:
        """Test that all transcriber names are strings."""
        for name in TRANSCRIBERS.keys():
            assert isinstance(name, str)
            assert len(name) > 0
