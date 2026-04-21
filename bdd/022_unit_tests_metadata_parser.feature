Feature: Unit tests — metadata parser
  The metadata parser and validator must have passing unit tests covering
  parse_metadata() and validate_metadata() behaviours.

  Scenario: Valid front-matter is parsed correctly
    Given a markdown file with complete YAML front-matter (title, description, tags, category, privacy)
    When parse_metadata() is called
    Then the returned VideoMetadata has the expected values

  Scenario: Missing optional fields fall back to defaults
    Given a markdown file with only a title in the front-matter
    When parse_metadata() is called
    Then description is empty, tags is empty, category is "22", and privacy comes from config

  Scenario: Validation catches constraint violations
    Given VideoMetadata instances with missing title, oversized title, oversized description, long tags, and invalid privacy
    When validate_metadata() is called on each
    Then each returns a non-empty list of specific error strings
