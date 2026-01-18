"""Tests for frame filter registration and availability."""

import pytest

# Skip module if dependencies are missing
pytest.importorskip("talk_to_text.frames.filter", reason="Dependencies not installed")

from talk_to_text.frames.filter import FRAME_FILTERS


class TestFrameFilterRegistry:
    """Tests for the FRAME_FILTERS registry."""

    def test_registry_is_not_empty(self) -> None:
        """Test that the frame filter registry is populated."""
        assert len(FRAME_FILTERS) > 0

    def test_expected_filters_registered(self) -> None:
        """Test that expected frame filters are registered."""
        expected_filters = ["slide_change_filter", "change_filter"]
        for filter_name in expected_filters:
            assert filter_name in FRAME_FILTERS, f"Filter '{filter_name}' not registered"

    def test_filter_factories_are_callable(self) -> None:
        """Test that all registered filter factories are callable."""
        for name, factory in FRAME_FILTERS.items():
            assert callable(factory), f"Filter factory '{name}' is not callable"

    def test_slide_change_filter_creation(self) -> None:
        """Test that slide_change_filter factory creates a filter instance."""
        factory = FRAME_FILTERS["slide_change_filter"]
        # Pass a dummy path - the filter doesn't validate on creation
        filter_instance = factory("/dummy/path/video.mp4")
        assert filter_instance is not None
        # Check it has the expected methods
        assert hasattr(filter_instance, "setup")
        assert hasattr(filter_instance, "keep_frame")

    def test_change_filter_creation(self) -> None:
        """Test that change_filter factory creates a filter instance."""
        factory = FRAME_FILTERS["change_filter"]
        filter_instance = factory("/dummy/path/video.mp4")
        assert filter_instance is not None
        assert hasattr(filter_instance, "setup")
        assert hasattr(filter_instance, "keep_frame")

    def test_filter_names_are_strings(self) -> None:
        """Test that all filter names are strings."""
        for name in FRAME_FILTERS.keys():
            assert isinstance(name, str)
            assert len(name) > 0
