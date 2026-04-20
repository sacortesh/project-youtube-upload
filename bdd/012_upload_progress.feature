Feature: Upload progress callback
  The upload process prints live progress to stderr showing percentage and bytes sent.

  Scenario: Progress is printed during multi-chunk upload
    Given a valid video file of 27.4 MB
    And valid metadata for the video
    When I upload the video
    Then stderr shows progress lines matching "Uploading: NN% (X MB / Y MB)"
    And progress percentages increase across lines

  Scenario: Single-chunk upload shows 100% completion
    Given a valid video file that fits in one chunk
    And valid metadata for the video
    When I upload the video
    Then stderr shows a final progress line with 100%

  Scenario: Progress uses carriage return for in-place updates
    Given a valid video file of 27.4 MB
    And valid metadata for the video
    When I upload the video
    Then progress lines are separated by carriage returns for in-place display
