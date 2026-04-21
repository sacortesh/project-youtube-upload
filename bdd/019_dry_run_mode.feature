Feature: Dry-run mode
  The --dry-run flag prints what would be uploaded in a formatted table without making API calls.

  Scenario: Single upload dry-run shows formatted table
    Given a video file "video.mp4"
    And a metadata file "video.md" with title "My Video", tags [gaming, music], and privacy "unlisted"
    When I run "yt-upload --dry-run video.mp4 video.md"
    Then the output contains a table with columns "File", "Title", "Privacy", "Category", "Tags"
    And the row shows "video.mp4", "My Video", "unlisted", "22", "gaming, music"
    And no YouTube API calls are made

  Scenario: Batch dry-run shows all pairs in a table
    Given a directory "vids/" with pairs video1.mp4/video1.md and video2.mp4/video2.md
    When I run "yt-upload --dry-run --dir vids/"
    Then the output contains a table with one row per video
    And no YouTube API calls are made

  Scenario: Dry-run with --privacy override reflects the override
    Given a video file "clip.mp4"
    And a metadata file "clip.md" with privacy "private"
    When I run "yt-upload --dry-run --privacy public clip.mp4 clip.md"
    Then the table shows privacy as "public"
