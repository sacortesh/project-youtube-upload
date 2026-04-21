Feature: Batch upload orchestrator
  The batch_upload function iterates over file pairs, parses metadata,
  validates, uploads with rate limiting, and returns structured results.

  Scenario: All videos upload successfully
    Given a directory with 3 matched mp4/md pairs
    And a mocked YouTube client that succeeds
    When I run batch_upload on the pairs
    Then BatchResult contains 3 successes with video IDs
    And BatchResult contains 0 failures

  Scenario: Mixed success and failure in batch
    Given a directory with 3 matched mp4/md pairs
    And a mocked YouTube client that fails on the second upload
    When I run batch_upload on the pairs
    Then BatchResult contains 2 successes
    And BatchResult contains 1 failure with the error message

  Scenario: Metadata validation failure skips upload
    Given a pair where the md file has no title
    When I run batch_upload on the pairs
    Then BatchResult contains 0 successes
    And BatchResult contains 1 failure indicating validation error
