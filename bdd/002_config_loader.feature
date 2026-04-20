Feature: Config schema and loader

  Scenario: Load config from a valid YAML file
    Given a config.yaml file with content:
      """
      client_secrets_path: my_secret.json
      token_path: my_token.json
      default_privacy: unlisted
      rate_limit_seconds: 30
      """
    When I call load_config with that file
    Then the config has client_secrets_path "my_secret.json"
    And the config has token_path "my_token.json"
    And the config has default_privacy "unlisted"
    And the config has rate_limit_seconds 30

  Scenario: Load config with missing keys applies defaults
    Given a config.yaml file with content:
      """
      client_secrets_path: custom_secret.json
      """
    When I call load_config with that file
    Then the config has client_secrets_path "custom_secret.json"
    And the config has token_path "token.json"
    And the config has default_privacy "private"
    And the config has rate_limit_seconds 60

  Scenario: Load config when file is absent returns all defaults
    Given no config file exists
    When I call load_config with a nonexistent path
    Then the config has client_secrets_path "client_secret.json"
    And the config has token_path "token.json"
    And the config has default_privacy "private"
    And the config has rate_limit_seconds 60
