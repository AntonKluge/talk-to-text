"""Tests for output mode registration and availability."""

import pytest

# Skip module if dependencies are missing
pytest.importorskip("talk_to_text.output", reason="Dependencies not installed")

from talk_to_text.output import OUTPUT_MODES


class TestOutputModeRegistry:
    """Tests for the OUTPUT_MODES registry."""

    def test_registry_is_not_empty(self) -> None:
        """Test that the output mode registry is populated."""
        assert len(OUTPUT_MODES) > 0

    def test_expected_output_modes_registered(self) -> None:
        """Test that expected output modes are registered."""
        expected_modes = ["html", "pdf", "md", "json"]
        for mode_name in expected_modes:
            assert mode_name in OUTPUT_MODES, f"Output mode '{mode_name}' not registered"

    def test_output_modes_have_output_method(self) -> None:
        """Test that all output modes have the required output method."""
        for name, instance in OUTPUT_MODES.items():
            assert hasattr(
                instance, "output"
            ), f"Output mode '{name}' missing output method"
            assert callable(instance.output)

    def test_output_modes_have_file_ending_method(self) -> None:
        """Test that all output modes have get_file_ending method."""
        for name, instance in OUTPUT_MODES.items():
            assert hasattr(
                instance, "get_file_ending"
            ), f"Output mode '{name}' missing get_file_ending method"
            assert callable(instance.get_file_ending)

    def test_file_endings_are_valid(self) -> None:
        """Test that file endings are valid non-empty strings."""
        expected_endings = {
            "html": "html",
            "pdf": "pdf",
            "md": "md",
            "json": "json",
        }
        for name, instance in OUTPUT_MODES.items():
            ending = instance.get_file_ending()
            assert isinstance(ending, str), f"Output mode '{name}' has non-string ending"
            assert len(ending) > 0, f"Output mode '{name}' has empty file ending"
            if name in expected_endings:
                assert (
                    ending == expected_endings[name]
                ), f"Output mode '{name}' has unexpected ending: {ending}"

    def test_output_mode_names_are_strings(self) -> None:
        """Test that all output mode names are strings."""
        for name in OUTPUT_MODES.keys():
            assert isinstance(name, str)
            assert len(name) > 0

    def test_output_modes_count(self) -> None:
        """Test that we have exactly 4 output modes."""
        assert len(OUTPUT_MODES) == 4, f"Expected 4 output modes, got {len(OUTPUT_MODES)}"
