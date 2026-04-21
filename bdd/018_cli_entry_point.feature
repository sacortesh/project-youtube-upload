Feature: CLI entry point
  The yt-upload CLI dispatches single upload, batch upload, and credential check modes.

  Scenario: Show help with all options
    When I run "yt-upload --help"
    Then the output contains "video"
    And the output contains "--dir"
    And the output contains "--check"
    And the output contains "--privacy"
    And the output contains "--config"
    And the output contains "--dry-run"
    And the output contains "--verbose"

  Scenario: Single upload dispatches correctly
    Given a video file "test.mp4"
    And a metadata file "test.md" with title "My Video"
    When I run "yt-upload test.mp4 test.md"
    Then the single upload is invoked with "test.mp4" and "test.md"

  Scenario: Batch upload dispatches with --dir
    Given a directory "videos/" containing matched pairs
    When I run "yt-upload --dir videos/"
    Then the batch upload is invoked with directory "videos/"
