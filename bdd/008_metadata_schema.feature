Feature: Metadata schema documentation
  The project documents the expected .md metadata file format so users
  know how to prepare video metadata for upload.

  Scenario: SETUP.md contains metadata schema section
    Given the file SETUP.md exists in the project root
    Then it contains a section titled "Metadata File Format"
    And it documents the required field "title"
    And it documents optional fields "description", "tags", "category", "privacy"
    And it includes a complete example with YAML front-matter delimiters

  Scenario: Schema documents default values
    Given the metadata schema section in SETUP.md
    Then it states the default for description is empty
    And it states the default for tags is an empty list
    And it states the default for category is 22
    And it states the default for privacy comes from config
