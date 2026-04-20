Feature: Directory scanner for file pairs
  The scanner finds .mp4 files in a directory and matches each to a .md
  metadata file with the same stem (or stem + "_youtube"). Results are
  sorted by filename. Unmatched files produce warnings.

  Scenario: Matched pairs are returned sorted by filename
    Given a directory containing:
      | file                          |
      | 02 - Level One.mp4            |
      | 02 - Level One_youtube.md     |
      | 01 - Title Screen.mp4         |
      | 01 - Title Screen_youtube.md  |
    When I scan the directory
    Then I get 2 pairs sorted by mp4 filename
    And the first pair is "01 - Title Screen.mp4" with "01 - Title Screen_youtube.md"

  Scenario: Orphan mp4 without a matching md produces a warning
    Given a directory containing:
      | file              |
      | video.mp4         |
    When I scan the directory
    Then I get 0 pairs
    And a warning is logged for "video.mp4"

  Scenario: Orphan md without a matching mp4 produces a warning
    Given a directory containing:
      | file              |
      | notes_youtube.md  |
    When I scan the directory
    Then I get 0 pairs
    And a warning is logged for "notes_youtube.md"
