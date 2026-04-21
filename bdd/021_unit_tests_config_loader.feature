Feature: Unit tests — config loader
  The config loader must have passing unit tests covering core behaviours.

  Scenario: Valid YAML is loaded correctly
    Given a YAML config file with all keys set to custom values
    When load_config() is called with that file
    Then the returned Config has the custom values

  Scenario: Missing keys fall back to defaults
    Given a YAML config file with only client_secrets_path set
    When load_config() is called with that file
    Then unset fields have their default values

  Scenario: Missing file returns all defaults
    Given a path to a nonexistent YAML file
    When load_config() is called with that path
    Then the returned Config equals the default Config()
