Feature: Unit tests — upload logic
  Verify that upload_video(), progress callback, and retry/backoff
  behaviour are covered by automated unit tests.

  Background:
    Given the project has unit tests in "tests/test_upload.py"

  Scenario: Successful upload returns video ID
    When I run the upload unit tests
    Then there is a test that mocks the YouTube client
    And it asserts upload_video() returns the video ID from the API response

  Scenario: Retry on transient errors (5xx and 403)
    When I run the upload unit tests
    Then there is a test that triggers a 503 HttpError then succeeds
    And there is a test that triggers a 403 HttpError then succeeds
    And both tests verify retry with exponential backoff

  Scenario: Permanent errors fail immediately
    When I run the upload unit tests
    Then there is a test that triggers a 400 HttpError
    And it asserts HttpError is raised without any retry
    And sleep is never called

  Scenario: Progress callback is invoked during multi-chunk upload
    When I run the upload unit tests
    Then there is a test with multiple next_chunk() responses
    And it asserts progress percentage is written to stderr
