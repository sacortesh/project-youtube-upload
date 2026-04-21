Feature: Unit tests — batch logic (Task 7.5)

  Verifies that scan_directory(), RateLimiter, and batch_upload() are
  thoroughly unit-tested, covering matched pairs, orphans, rate limiting,
  and mixed success/failure upload results.

  Scenario: scan_directory tests cover matching, orphans, and empty directory
    Given the test file "tests/test_batch.py" exists
    When I run "uv run pytest tests/test_batch.py::TestScanDirectory -v"
    Then all 7 tests pass
    And the tests cover:
      | case                                       |
      | matched pairs sorted by filename           |
      | exact stem match (video.mp4 ↔ video.md)    |
      | youtube suffix match (clip_youtube.md)      |
      | exact match preferred over youtube suffix   |
      | orphan .mp4 warns                           |
      | orphan .md warns                            |
      | empty directory returns no pairs            |

  Scenario: RateLimiter tests verify interval enforcement
    Given the test file "tests/test_batch.py" exists
    When I run "uv run pytest tests/test_batch.py::TestRateLimiter -v"
    Then all 4 tests pass
    And the tests cover:
      | case                                            |
      | first call does not sleep                       |
      | immediate second call sleeps full interval      |
      | partial elapsed time sleeps only the remainder  |
      | no sleep when full interval has already elapsed |

  Scenario: batch_upload tests cover success, failure, and output
    Given the test file "tests/test_batch.py" exists
    When I run "uv run pytest tests/test_batch.py::TestBatchUpload -v"
    Then all 8 tests pass
    And the tests cover:
      | case                                         |
      | all uploads succeed with correct IDs/URLs    |
      | mixed success and failure results             |
      | validation failure skips upload               |
      | parse error skips upload                      |
      | empty pairs list returns empty result         |
      | summary stderr includes URLs for successes    |
      | summary stderr includes error details         |
      | stdout contains video URLs (machine-parseable)|
