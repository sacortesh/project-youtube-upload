Feature: Metadata parser
  Parse YAML front-matter from .md files into VideoMetadata for upload.

  Scenario: Parse a complete metadata file
    Given a markdown file with front-matter containing title, description, tags, category, and privacy
    When I parse the metadata file
    Then I get a VideoMetadata with all fields populated from the front-matter

  Scenario: Apply defaults for missing optional fields
    Given a markdown file with front-matter containing only a title
    When I parse the metadata file
    Then description defaults to empty string
    And tags defaults to an empty list
    And category defaults to "22"
    And privacy defaults to the config default_privacy

  Scenario: Raise error when title is missing
    Given a markdown file with front-matter that has no title
    When I parse the metadata file
    Then a ValueError is raised indicating title is required
