"""Tests for yt_upload.batch — directory scanner and rate limiter."""

import logging
import time
from pathlib import Path
from unittest.mock import patch

from yt_upload.batch import RateLimiter, scan_directory


def _touch(dir_path: Path, name: str) -> Path:
    p = dir_path / name
    p.write_bytes(b"")
    return p


class TestScanDirectory:
    def test_matched_pairs_sorted(self, tmp_path):
        _touch(tmp_path, "02 - Level.mp4")
        _touch(tmp_path, "02 - Level_youtube.md")
        _touch(tmp_path, "01 - Title.mp4")
        _touch(tmp_path, "01 - Title_youtube.md")

        pairs = scan_directory(tmp_path)
        assert len(pairs) == 2
        assert pairs[0][0].name == "01 - Title.mp4"
        assert pairs[0][1].name == "01 - Title_youtube.md"
        assert pairs[1][0].name == "02 - Level.mp4"
        assert pairs[1][1].name == "02 - Level_youtube.md"

    def test_exact_stem_match(self, tmp_path):
        _touch(tmp_path, "video.mp4")
        _touch(tmp_path, "video.md")

        pairs = scan_directory(tmp_path)
        assert len(pairs) == 1
        assert pairs[0][1].name == "video.md"

    def test_youtube_suffix_match(self, tmp_path):
        _touch(tmp_path, "clip.mp4")
        _touch(tmp_path, "clip_youtube.md")

        pairs = scan_directory(tmp_path)
        assert len(pairs) == 1
        assert pairs[0][1].name == "clip_youtube.md"

    def test_exact_match_preferred_over_youtube_suffix(self, tmp_path):
        _touch(tmp_path, "vid.mp4")
        _touch(tmp_path, "vid.md")
        _touch(tmp_path, "vid_youtube.md")

        pairs = scan_directory(tmp_path)
        assert len(pairs) == 1
        assert pairs[0][1].name == "vid.md"

    def test_orphan_mp4_warns(self, tmp_path, caplog):
        _touch(tmp_path, "orphan.mp4")

        with caplog.at_level(logging.WARNING):
            pairs = scan_directory(tmp_path)

        assert len(pairs) == 0
        assert "orphan.mp4" in caplog.text

    def test_orphan_md_warns(self, tmp_path, caplog):
        _touch(tmp_path, "notes_youtube.md")

        with caplog.at_level(logging.WARNING):
            pairs = scan_directory(tmp_path)

        assert len(pairs) == 0
        assert "notes_youtube.md" in caplog.text

    def test_empty_directory(self, tmp_path):
        pairs = scan_directory(tmp_path)
        assert pairs == []


class TestRateLimiter:
    def test_first_call_does_not_sleep(self):
        rl = RateLimiter(interval=60.0)
        with patch("yt_upload.batch.time.sleep") as mock_sleep:
            rl.wait()
        mock_sleep.assert_not_called()

    def test_immediate_second_call_sleeps_full_interval(self):
        rl = RateLimiter(interval=10.0)
        # Simulate: first call at t=100, second call at t=100 (no time elapsed)
        times = [100.0, 100.0, 100.0, 100.0]
        with patch("yt_upload.batch.time.monotonic", side_effect=times):
            with patch("yt_upload.batch.time.sleep") as mock_sleep:
                rl.wait()  # first call — sets _last_time=100
                rl.wait()  # second call — elapsed=0, sleeps 10
        mock_sleep.assert_called_once_with(10.0)

    def test_partial_elapsed_sleeps_remainder(self):
        rl = RateLimiter(interval=60.0)
        # wait1: now=0, _last_time=0; wait2: now=45, elapsed=45, sleep(15)
        times = [0.0, 0.0, 45.0, 60.0]
        with patch("yt_upload.batch.time.monotonic", side_effect=times):
            with patch("yt_upload.batch.time.sleep") as mock_sleep:
                rl.wait()
                rl.wait()
        mock_sleep.assert_called_once_with(15.0)

    def test_no_sleep_when_interval_elapsed(self):
        rl = RateLimiter(interval=60.0)
        # wait1: now=0, _last_time=0; wait2: now=61, elapsed=61, no sleep
        times = [0.0, 0.0, 61.0, 61.0]
        with patch("yt_upload.batch.time.monotonic", side_effect=times):
            with patch("yt_upload.batch.time.sleep") as mock_sleep:
                rl.wait()
                rl.wait()
        mock_sleep.assert_not_called()
