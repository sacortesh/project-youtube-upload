Feature: Upload error handling with retry
  The upload loop retries transient errors with exponential backoff
  and fails fast on permanent errors.

  Scenario: Retry on 5xx server error then succeed
    Given a video file and valid metadata
    And the YouTube API returns a 503 error on the first upload chunk
    And the YouTube API succeeds on the second attempt
    When I upload the video
    Then the upload succeeds and returns a video ID
    And the retry is logged

  Scenario: Retry on 403 rate-limit error then succeed
    Given a video file and valid metadata
    And the YouTube API returns a 403 error on the first upload chunk
    And the YouTube API succeeds on the second attempt
    When I upload the video
    Then the upload succeeds and returns a video ID

  Scenario: Fail immediately on 400 permanent error
    Given a video file and valid metadata
    And the YouTube API returns a 400 error on every upload chunk
    When I upload the video
    Then the upload raises an HttpError immediately
    And no retry is attempted
