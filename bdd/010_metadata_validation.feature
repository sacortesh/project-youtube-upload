Feature: Metadata validation
  The validate_metadata function checks VideoMetadata fields against
  YouTube API constraints and returns a list of human-readable errors.

  Scenario: Valid metadata passes validation
    Given a VideoMetadata with title "My Video" and default fields
    When I validate the metadata
    Then validation returns no errors

  Scenario: Missing or oversized fields produce specific errors
    Given a VideoMetadata with an empty title
    And a description longer than 5000 characters
    And a tag longer than 30 characters
    And privacy set to "bogus"
    When I validate the metadata
    Then validation returns errors mentioning "title", "description", "tag", and "privacy"

  Scenario: Total tags string exceeding 500 characters is rejected
    Given a VideoMetadata with many tags totalling over 500 characters
    When I validate the metadata
    Then validation returns an error mentioning "tags"
