Feature: Batch progress and summary output
  After all uploads, the batch output shows per-video progress lines,
  a summary count, video URLs for successes, and error details for failures.

  Scenario: Summary includes video URLs for successes
    Given a batch with 2 successful uploads
    When the batch completes
    Then stderr contains a URL line for each success like "  https://youtu.be/<video_id>"

  Scenario: Summary includes error details for failures
    Given a batch with 1 failure due to a metadata error
    When the batch completes
    Then stderr contains an error detail line like "  FAILED: video.mp4 — <error>"

  Scenario: Stdout outputs video URLs one per line
    Given a batch with 2 successful uploads
    When the batch completes
    Then stdout contains exactly 2 lines each being a video URL
